#!/bin/sh
# Sets up or removes what tests/aws_live.cee needs in the AWS account that the `aws` command uses:
#   tests/aws-live.sh up you@example.com [no]   ("no" when SES already has the address in this region)
#   tests/aws-live.sh down
# `up` writes the test user's settings to a file that only you can read, and prints its path, not what is in it.
set -eu
stack=${AWS_LIVE_STACK:-ceesafe-live}
file=${AWS_LIVE_ENV:-$HOME/.config/laravel-ceesafe/$stack.env}
here=$(dirname "$0")
output() {
    aws cloudformation describe-stacks --stack-name "$stack" \
        --query "Stacks[0].Outputs[?OutputKey=='$1'].OutputValue | [0]" --output text
}
region=${AWS_REGION:-${AWS_DEFAULT_REGION:-$(aws configure get region || true)}}
[ -n "$region" ] || { echo "Choose a region first: export AWS_REGION=eu-west-1" >&2; exit 1; }
export AWS_REGION="$region" AWS_DEFAULT_REGION="$region" AWS_PAGER=
case "${1:-}" in
up)
    sender=${2:?the address to send from}
    [ ! -e "$file" ] || { echo "$file exists already; run '$0 down' first" >&2; exit 1; }
    echo "Account $(aws sts get-caller-identity --query Account --output text), region $region, stack $stack"
    aws cloudformation deploy --stack-name "$stack" --template-file "$here/aws-live.yaml" \
        --capabilities CAPABILITY_IAM --parameter-overrides "Sender=$sender" "VerifySender=$([ "${3:-}" = no ] && echo no || echo yes)"
    user=$(output User)
    bucket=$(output Bucket)
    queue=$(output QueueUrl)
    umask 077
    mkdir -p "$(dirname "$file")"
    keys=$(aws iam create-access-key --user-name "$user" --query 'AccessKey.[AccessKeyId,SecretAccessKey]' --output text)
    {
        printf "export LARAVEL_TEST_AWS_ACCESS_KEY_ID='%s'\n" "$(printf %s "$keys" | cut -f1)"
        printf "export LARAVEL_TEST_AWS_SECRET_ACCESS_KEY='%s'\n" "$(printf %s "$keys" | cut -f2)"
        printf "export LARAVEL_TEST_AWS_REGION='%s'\n" "$region"
        printf "export LARAVEL_TEST_AWS_BUCKET='%s'\n" "$bucket"
        printf "export LARAVEL_TEST_AWS_QUEUE_URL='%s'\n" "$queue"
        printf "export LARAVEL_TEST_AWS_MAIL_FROM='%s'\n" "$sender"
    } > "$file"
    echo "Settings written to $file"
    [ "${3:-}" = no ] || echo "Now open the email that AWS sent to $sender and follow its link."
    echo "Run the tests with: . '$file' && ceesafec test --filter live --timeout 180"
    ;;
down)
    user=$(output User)
    bucket=$(output Bucket)
    for key in $(aws iam list-access-keys --user-name "$user" --query 'AccessKeyMetadata[].AccessKeyId' --output text); do
        aws iam delete-access-key --user-name "$user" --access-key-id "$key"
    done
    aws s3 rm "s3://$bucket/laravel-test/" --recursive --only-show-errors
    aws cloudformation delete-stack --stack-name "$stack"
    aws cloudformation wait stack-delete-complete --stack-name "$stack"
    rm -f "$file"
    echo "Removed the stack $stack and $file"
    ;;
*)
    sed -n '2,5p' "$0" | cut -c3- >&2
    exit 1
    ;;
esac
