# Laravel for CeeSafe

A web framework for [CeeSafe](https://github.com/CeeSafe/CeeSafe), a memory-safe systems language that compiles to C.
It is a port of [Laravel for Rust](https://github.com/laravel/rust) 0.3.0: Laravel's names, configuration and
behaviour, in one native program that serves the site, runs the queue and the scheduler, and migrates the database.

> **Early and unofficial.** Not all of Laravel for Rust is here, and the API may still change. This project isn't made
> or endorsed by Laravel. See [Status](#status) before you build on it.

- [Quick start](#quick-start)
- [A short tour](#a-short-tour)
- [What's included](#whats-included)
- [Coming from Laravel](#coming-from-laravel)
- [Status](#status)
- [Working on the package](#working-on-the-package)

## Quick start

You need [`ceesafec`](https://github.com/CeeSafe/CeeSafe#install) 0.95.113 or later, a C compiler (clang or gcc), and
Node.js 22.18, 24.11 or 26 for the frontend. The easiest start is the application skeleton in this repository:

```sh
git clone https://github.com/CeeSafe/laravel.git
cd laravel/skeleton
cp .env.example .env
```

`.env.example` names a PostgreSQL database. To start with SQLite instead, set these two lines in `.env`:

```sh
DB_CONNECTION=sqlite
DATABASE_URL=sqlite://database/database.sqlite?mode=rwc
```

Then build it, make a key, create the database and serve:

```sh
ceesafec build                 # the first build takes several minutes
out/app key:generate           # writes APP_KEY to .env
out/app migrate --seed
npm install && npm run build   # the React welcome page
out/app serve                  # http://127.0.0.1:8000
```

`http://127.0.0.1:8000/api/version` answers `{"laravel":"0.3.0"}`, and `out/app list` shows every command.
`npm run dev` rebuilds and reloads as you edit.

## A short tour

These pieces come from a small posts application. The whole of it, with every handler, is in
[`differential/posts/ceesafe`](differential/posts/ceesafe).

**Routes** are declared in functions, and a handler is an `async fn`:

```ceesafe
fn web(route: borrow mut Router) -> Result<void, RouteError> {
    route.get("/posts", Route.of(index))?;
    route.post("/posts", Route.of(store))?;
    route.get("/posts/{post}", Route.of(show))?;
    return Ok();
}
```

**A migration** creates the table:

```ceesafe
struct CreatePostsTable {}

impl Migration for CreatePostsTable {
    @effects() fn name(borrow this) -> StringView => "2026_12_17_000000_create_posts_table";

    async fn up(borrow this, db: borrow mut Connection) -> Result<void, DbError> =>
        await Schema.create(db, "posts", (table) => {
            table.id();
            table.string("title");
            table.text("body");
        });

    async fn down(borrow this, db: borrow mut Connection) -> Result<void, DbError> =>
        await Schema.dropIfExists(db, "posts");
}
```

**A model** is a struct, and **a form request** is a struct with rules. `laravel-gen` reads both and writes the code
that Rust's derive macros would, in a `.gen.cee` file beside each one:

```ceesafe
public struct Post {
    public id: u64;
    public title: String;
    public body: String;
}

impl Model for Post {
    @effects() fn table() -> StringView => "posts";
}

public struct StorePost {
    public title: String;
    public body: String;
}

impl FormRequest for StorePost {
    @effects(alloc) fn rules() -> Rules =>
        Rules.create()
            .field("title", Rule.create().required().string().maxLength(255))
            .field("body", Rule.create().required().string());
}
```

**A handler** puts them together. `connect`, `failed` and `noMemory` are the application's own short helpers, which
open a connection and turn errors into a `500`:

```ceesafe
async fn store(
    ctx: borrow mut Context<AppState>,
    request: borrow Request,
    exchange: borrow mut Exchange,
) -> Result<void, HandlerError> {
    // Null: the input was invalid, and has been answered with a redirect back or a 422.
    let input = await Valid<StorePost>.load(ctx.state(), request, exchange)? ?? { return Ok(); };

    var db = await connect(ctx.state())?;
    let created = await Post.create(mut db, Post.row().title(input.title.view()).body(input.body.view()));
    let _ = await db.close();
    let post = created.mapErr(failed)?;

    let path = String.format($"/posts/{post.id}").mapErr(noMemory)?;
    return await Redirect.to(path.view()).withText("status", "Saved!").send(exchange);
}
```

**The application** names its parts, and `run` runs the command it was given:

```ceesafe
fn main() {
    let built = Application.configure()
        .withRouting((routing) => { routing.web(web); })
        .withMigrations(migrations)
        .withInertia(HandleInertiaRequests {})
        .withDotEnv()
        .create();
    let app = built.ok() ?? {
        Console.writeLine("the application could not be created");
        Process.exit(1);
    };
    Process.exit(app.run());
}
```

**Tests** send requests to the application without a server:

```ceesafe
@test
async fn aPostNeedsATitle() -> Result<void, TestFailure> {
    let app = application()?;
    let response = await app.callWith("POST", "/posts", "accept: application/json", "body=Hello".bytes())?;
    response.assertStatus(422)?;
    response.assertSee("The title field is required.")?;
    return Ok();
}
```

The [skeleton](skeleton) also has a job, an event with a listener, a scheduled task, a seeder and a broadcast channel.

## What's included

[REFERENCE.md](REFERENCE.md) describes each of these in detail.

| Area | What there is |
|---|---|
| **Routing** | Named routes, groups, middleware, fallbacks, model binding, signed URLs, throttling |
| **Requests** | Forms, JSON, uploads, body limits, validation with Laravel's messages, typed form requests |
| **Responses** | Inertia (partial, deferred, merged and live props, server-side rendering), Vite, views in Jinja's syntax, redirects, error pages, a debug page and error reporters |
| **Head** | Titles, descriptions, Open Graph and Twitter tags, icons and structured data, by default, per route and per page |
| **HTTP client** | JSON, forms, files, retries, timeouts, streams and server-sent events, hooks, and fakes with assertions |
| **Processes** | Running and starting programs, input and output as it arrives, timeouts, signals, and fakes with assertions |
| **Streamed responses** | Text or JSON lists sent as they are made, for the `@laravel/stream` hooks, without holding a large query in memory |
| **Event streams** | Server-sent events as a response, from a closure or a struct, for `EventSource` and the `@laravel/stream` hooks |
| **Context** | Values, such as the tenant, that log lines, error reports, queued jobs and workflow runs carry; results computed once in a request or job |
| **Security** | Encrypted cookies, sessions, CSRF protection, login, request guards, policies, email verification, password resets |
| **Database** | SQLite, PostgreSQL, MySQL and MariaDB; query builder, schema builder, migrations, schema dumps, transactions, pagination |
| **Models** | Relationships with eager loading, casts, hooks, events, factories, seeders |
| **Background** | Queues (database, Redis, SQS), events and queued listeners, the scheduler, ticks, durable workflows |
| **Cache** | Memory, database, Redis and failover stores, locks, stale-while-revalidate, rate limits |
| **Redis** | Pools, clusters, Sentinel, Pub/Sub |
| **Messages** | Mail (Resend, SES), notifications, Slack, SMS (Telnyx), broadcasting and a Reverb WebSocket server |
| **Files** | Local and S3 disks, temporary URLs |
| **Search** | The database, Meilisearch, Typesense, turbopuffer; semantic and hybrid search |
| **Operations** | Structured logs, request IDs, OpenTelemetry traces, feature flags |
| **Tests** | HTTP and Inertia assertions, time travel, fakes for queues, mail, events, storage, notifications and more |

Settings are read from the environment and `.env`, under Laravel's names. [`skeleton/.env.example`](skeleton/.env.example)
lists the common ones.

## Coming from Laravel

The names are Laravel's where CeeSafe allows it. What differs most:

- **No macros.** Models, form requests, jobs and listeners are structs with an `impl`, registered in the application's
  configuration. After changing a model or a form request, run `laravel-gen`.
- **Handlers take `(ctx, request, exchange)`**, with no injected arguments. Route model binding is a call,
  `RouteModel.find<Post>(ctx, "post")`.
- **Connections are explicit.** A query takes the connection it runs on. The connection comes from a pool and goes back
  when you close it or it goes out of scope, not after each statement.
- **Social login is [ceeauth](https://github.com/CeeSafe/ceeauth)'s.** Google, Microsoft and others with OpenID Connect, with
  accounts of its own; it hasn't been reviewed yet. [How to use it here](docs/ceeauth.md).
- **Conditions are methods**, as CeeSafe has no operator overloading: `col("votes").gt(100).and(..)`.
- **Your application names the packages it uses.** CeeSafe has no re-exports, so `httpserver`, `web_http` and `json` go
  in its `ceesafe.toml` too, as in the skeleton's.

[The full list of differences](REFERENCE.md#not-yet-or-different) is in the reference.

## Status

**Checked** with ceesafec 0.95.123, on 2026-12-25. No test failed; those skipped lacked a server or a program:

| | Tests | Passed on Ubuntu 26.04 (x86-64, in WSL) | Passed on macOS, without database servers |
|---|---|---|---|
| Package | 1130 | 1119 | 1091 |
| Skeleton | 24 | 24 | 21 |
| Generator | 35 | 35 | 31 |

[`differential/posts`](differential/posts) runs the same application on Laravel for Rust and on this package and compares
their answers: 44 of 45 match, and one differs on purpose.

**Run against real servers:** PostgreSQL 18 with pgvector, MySQL 8.4, MariaDB 10.11, and Redis
7.2.5 alone, as a cluster and behind Sentinel. The `s3` disk ran against
[CosmoStore](https://github.com/CeeSafe/cosmostore) 0.13.0 over plain HTTP.

**Not run against the real service:** AWS (SQS, S3 and SES), Resend, Telnyx, Slack and the hosted search engines. Their
tests use fakes. AWS has only been sent requests with made-up keys, over HTTPS, and its refusals are reported as they should be.

**Larger gaps:**

- A job, email, notification, broadcast, or workflow start or resume in a database transaction waits for the commit
  only when it is given the transaction (`sendIn(tx, app)`); a plain `send` goes at once.
- A panic ends its request without the debug page and isn't given to the error reporters, and errors can't have
  renderers of their own (`render`, `respond`).
- A job that panics stops its worker, as CeeSafe can't unwind.

## Working on the package

| Path | What it is |
|---|---|
| `src/`, `tests/` | The `laravel` package |
| `skeleton/` | The application skeleton, after laravel/rust's |
| `gen/` | `laravel-gen`, with `gen/fixture/`, a package that tests what it writes |
| `differential/posts/` | The same application on both frameworks, and `compare.py` |
| [`REFERENCE.md`](REFERENCE.md) | Every feature, and every known difference |
| [`CEESAFE_GAPS.md`](CEESAFE_GAPS.md) | What CeeSafe lacked for the port, and the workarounds |
| [`HANDOVER.md`](HANDOVER.md) | Where the work stands |

Before you send a change:

```sh
ceesafec check                                   # seconds
ceesafec fmt --check
ceesafec test --jobs 4 --cc clang --cflag -O0    # the library; the build takes 10 minutes or more
```

Run the same in `skeleton/`, `gen/` and `gen/fixture/`. If you changed a model, a form request or the generator, write
the generated files again:

```sh
(cd gen && ceesafec build)
gen/out/laravel_gen skeleton       # --check only says whether they are up to date
```

### Tests that need a server

These are skipped without one, **and a skipped test counts as passed**. Use databases that hold nothing you need: the
tests empty them. Unset any `AWS_*` variables first.

| Variable | What it names |
|---|---|
| `LARAVEL_TEST_POSTGRES_URL` | A PostgreSQL database, with pgvector for the vector tests |
| `LARAVEL_TEST_POSTGRES_REPLICA_URL` | A streaming replica of that database's server |
| `LARAVEL_TEST_MYSQL_URL` | A MySQL or MariaDB database called `laravel_test` |
| `REDIS_SERVER` | The `redis-server` program, when it isn't installed in the usual place |
| `LARAVEL_TEST_REDIS_CLUSTER_URL` | A node of a Redis cluster |
| `LARAVEL_TEST_REDIS_SENTINEL_URL` | A Sentinel that watches `mymaster` |
| `LARAVEL_TEST_AWS_*` | An AWS user, bucket, queue and sender, which `tests/aws-live.sh up you@example.com` makes and writes to a file to source; `down` removes them. Add `--timeout 180`, as the SQS test takes over a minute |
| `LARAVEL_TEST_AWS_S3_ENDPOINT` | Another server for the S3 test, such as [CosmoStore](https://github.com/CeeSafe/cosmostore), with its keys, region and bucket in the variables above |

The schema dump tests also need `sqlite3`, `pg_dump` and `psql`, and `mysqldump` and `mysql`. Give each package a
database of its own if you run their tests at the same time.

## License

Laravel for CeeSafe is licensed under the GNU General Public License, version 2 only ([COPYING](COPYING)).

It is a port of Laravel for Rust, which is copyright Laravel Holdings Inc. and under the MIT License, and so is the
skeleton's frontend: [the MIT notice](skeleton/LICENSE.laravel-rust.md). The debug page's files come from it too, with
the notices of what they contain, in [src/debug_page](src/debug_page/README.md).
