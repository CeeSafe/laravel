# Handover: where the port stands

Written 2026-12-21, when the port moved from a Claude Duet thread to a Claude Code session.

## Branches

Everything is on **`main`**, which was moved forward to `phase-8-inertia` (f592f2d) on 2026-12-21. The branches below
were each built on the one before, and were deleted from GitHub that day; their commits are all in `main`.

| Former branch | What it added |
|---|---|
| `phase-4-sessions` | The Mac session's Phases 3 and 4 |
| `phase-5-background` | Events, cache stores, rate limiting, the queue and its worker, mail, notifications, broadcasting |
| `phase-6-reverb` | The Reverb WebSocket server |
| `phase-6-features` | Feature flags |
| `phase-6-drivers` | Redis and MySQL drivers, the SQS queue, the SES mailer, file storage (local and S3) |
| `phase-6-workflow` | Durable workflows |
| `phase-6-search` | Search (database, Meilisearch, Typesense, turbopuffer) |
| `phase-6-telemetry` | Logging and OpenTelemetry tracing |
| `phase-7-relationships` | Model relationships, eager loading, scoped route binding |
| `phase-7-web` | Named routes, fallback routes, auth middleware, verification, password resets, policies, uploads |
| `phase-7-validation` | The remaining validation rules, typed form requests, request guards, `actingAs` |
| `phase-7-more` | Pagination, chunks, cursors, transactions, model hooks, events and casts, `make:migration` |
| `phase-7-merge` | `phase-7-more` merged with the Mac session's `phase-4-sessions` (fbda8bc), then moved to ceesafec 0.95.113 |
| `phase-8-rest` | The throttle middleware, cache `flexible`/`memo`/`rememberForever`/failover, queued and at-dispatch listeners, Slack and SMS channels |
| `phase-8-inertia` | Inertia's partial, deferred, merge, once and live props; views on CeeSafeLibs' `jinja`; the scheduler's jobs, exec, overlap and one-server locks |

## Client packages written for the port

All private in the CeeSafe organization, each with its own README and CEESAFE_GAPS.md:

- **RedisClient** (package `redis`, 864eace): RESP2/RESP3, TLS, pool, pipelines, transactions, pub/sub, scripts.
- **MySqlClient** (package `mysql`, e1f5e8d): text and binary protocol, native, caching_sha2, sha256 and clear-text
  logins, TLS, pool. Live tests ran against MariaDB 10.11; MySQL itself was never run.
- **AwsClient** (package `aws`, 799ebad): SigV4 (AWS's test vectors match), SQS, S3 and SES v2. Tested against a
  fake AWS only. CeeSafeLibs now has a `sigv4` package too; the two should become one.

## Building and testing

- ceesafec **0.95.113** (`ceesafec = ">=0.95.113"` in every manifest).
- `ceesafec check`, `ceesafec fmt --check`, and
  `ceesafec test --jobs 4 --cc clang --cflag -O0` in the library, `skeleton/`, `gen/` and `gen/fixture/`.
- Counts on `main`: library 768, skeleton 24, gen 20, gen/fixture 14, all passing.
- Builds are slow: a library check takes 5 to 7 minutes and a full library test build 20 to 25. A build reads the
  sources during its first minutes, so don't edit files while one starts.
- Run the library's tests with the `AWS_*` variables unset. Once, an SES test sent a request to the real AWS with keys
  from the environment (AWS refused them). The drivers now read keys only from the app's own `Env`, but unset them
  anyway.
- Redis tests start their own `redis-server`. MySQL and PostgreSQL tests are skipped unless
  `LARAVEL_TEST_MYSQL_URL` or `LARAVEL_TEST_POSTGRES_URL` is set. The MySQL database must be called `laravel_test`, and
  each package needs a PostgreSQL database of its own when their tests run at once, as the tests empty it.
- The schema dump tests need `sqlite3`, `pg_dump` and `psql` (as new as the server), and `mysqldump` and `mysql`;
  without them they are skipped.
- A skipped live test counts as passed, so a run without the servers says nothing about those drivers.
- The named time zone test needs the system's tz database (Debian's and Ubuntu's `tzdata`).
- The root `ceesafe.toml` has a `[patch]` so that one build has one ceetls, web_core, web_transport, json and
  encoding; the skeleton, the fixture and the posts example take it with `patches = true`. See CEESAFE_GAPS.md.

## What's left

README.md's "Not yet" section is the full list, and CEESAFE_GAPS.md lists the CeeSafe gaps behind most of it. The
larger items:

- The `database` search engine on the query builder's full-text search and vectors (ranking, semantic and hybrid
  search, embeddings stored in the table).
- Redis clusters and Sentinel in `laravel::redis`. (Laravel for Rust 0.3.0 has no Redis or Pusher broadcasting
  connections either: its connections are `reverb`, `log` and `discard`, all ported.)
- Inertia server-side rendering (needs a JavaScript runtime).
- Background tasks (`dispatch_background`, a background span exporter), which CeeSafe doesn't have.
- Using the stored async closures of 0.95.108 and later in the places CEESAFE_GAPS.md still lists as workarounds.
- `differential/`'s `compare.py` hasn't been run since the merge, so the 405 and OPTIONS answers aren't yet
  compared with Laravel for Rust's.
