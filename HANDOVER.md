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

Public in the CeeSafe organization since 2026-12-22, as this repository is, each with its own README and CEESAFE_GAPS.md:

- **RedisClient** (package `redis`, bd78e58): RESP2/RESP3, TLS, pool, pipelines, transactions, pub/sub, scripts, clusters,
  Sentinel.
- **MySqlClient** (package `mysql`, e1f5e8d): text and binary protocol, native, caching_sha2, sha256 and clear-text
  logins, TLS, pool. Its own live tests ran against MariaDB 10.11 only; the port's ran on MySQL 8.4 too.
- **AwsClient** (package `aws`, 799ebad): SigV4 (AWS's test vectors match), SQS, S3 and SES v2. Tested against a
  fake AWS only. CeeSafeLibs now has a `sigv4` package too; the two should become one.

## Added last

Redis clusters and Sentinel, Inertia's server-side rendering, background work, and form requests' type checks (pull request 1).
`ceesafe.toml` pins RedisClient at bd78e58, which is on that repository's `main`. On 2026-12-22: library 800, skeleton 24,
gen 20, gen/fixture 15, all passing, with the live tests that lack a server counted as passed.

## Building and testing

- ceesafec **0.95.113** (`ceesafec = ">=0.95.113"` in every manifest).
- `ceesafec check`, `ceesafec fmt --check`, and
  `ceesafec test --jobs 4 --cc clang --cflag -O0` in the library, `skeleton/`, `gen/` and `gen/fixture/`.
- Counts on 2026-12-23: library 900, of which 17 need a server, skeleton 24, gen 20, gen/fixture 15.
- Builds are slow: with ceesafec 0.95.118 on a Mac a library check takes about 10 seconds, but a library test build 11 to
  13 minutes, with `--filter` too. A build reads the
  sources during its first minutes, so don't edit files while one starts.
- Run the library's tests with the `AWS_*` variables unset. Once, an SES test sent a request to the real AWS with keys
  from the environment (AWS refused them). The drivers now read keys only from the app's own `Env`, but unset them
  anyway.
- Redis tests start their own `redis-server`. MySQL and PostgreSQL tests are skipped unless
  `LARAVEL_TEST_MYSQL_URL` or `LARAVEL_TEST_POSTGRES_URL` is set. The MySQL database must be called `laravel_test`, and
  each package needs a PostgreSQL database of its own when their tests run at once, as the tests empty it.
- The schema dump tests need `sqlite3`, `pg_dump` and `psql` (as new as the server), and `mysqldump` and `mysql`;
  without them they are skipped.
- `differential/posts/compare.py` was last run on 2026-12-22: 44 of 45 answers match Laravel for Rust's, `405`, `OPTIONS`,
  `HEAD` and malformed JSON included, and one differs on purpose. Its docstring says what it leaves out.
- The Redis tests start their own `redis-server`: the installed one, or the one `REDIS_SERVER` names. Without it they
  are skipped, and count as passed. Job batches, and everything that waits for a commit, run on Redis too since
  2026-12-24 (`batchesRunOnRedis`, tests/queue_transactions.cee, and tests/worked_transactions.cee for email,
  notifications, queued listeners, broadcasts and workflows); on SQS they haven't been run.
- With `LARAVEL_TEST_POSTGRES_URL` or `LARAVEL_TEST_MYSQL_URL` set, the same work runs with that database, and with the
  jobs in it or in Redis: the tests whose names end in `OnPostgres` and `OnMySql`. Run on 2026-12-24 with PostgreSQL 18.7
  and 17, and MySQL 8.4.13. They empty the database, so tests that run at once each need their own.
  `LARAVEL_TEST_REDIS_CLUSTER_URL` names a node of a disposable cluster, and `LARAVEL_TEST_REDIS_SENTINEL_URL` a
  Sentinel that watches `mymaster`. All of them ran, none skipped, on 2026-12-22 with Redis 7.2.5. RedisClient's own
  tests start a real cluster and a Sentinel, with failovers.
- Inertia's server-side rendering was run by hand on 2026-12-22 with the skeleton's real renderer, `vp build --ssr` and
  `node bootstrap/ssr/app.js`, up, down and stopped, and with Vite's dev server. In Chrome,
  React kept the server's elements and a button's clicks counted, with nothing on the console. The tests use a fake one.
- On 2026-12-23 every PostgreSQL and MySQL test ran on f179616 with PostgreSQL 18 with pgvector and MySQL 8.4, in Docker,
  with `pg_dump` 18.6 and `mysqldump` 8.4.13. A built program also dumped its schema on MySQL and loaded it into an empty
  database.
- That day a built program's `queue:work` ran jobs that start background work: the jobs didn't wait for it, and the
  worker did before it exited, with `--stop-when-empty` and on `SIGTERM`.
- `queue:work --concurrency` came on 2026-12-24 (tests/worker_concurrency.cee): each job runs in an isolated task of one
  task set, and only the loop writes the output. That day a built program's workers were tried as processes: Ctrl+C with
  four jobs running waited for the four and took no more, two processes shared 40 jobs, and a job that panicked beside
  another stopped the worker once the other was done.
- Debounced jobs came on 2026-12-24 (`src/queue_debounce.cee`, tests/queue_debounce.cee). `storeJob` claims the debounce
  ID, after a transaction's commit and before a fake records the job, and `Worker.attempt` checks it. They haven't been
  run on SQS. Queued search syncs are debounced through them (`dispatchSync` in `src/search_sync.cee`,
  tests/search_queued.cee): their wait is a setting of the application, which a job's `options` can't read, so the
  dispatch carries it (`PendingDispatch.debouncedBy`).
- Job middleware came on 2026-12-24 (`src/queue_middleware.cee`, tests/queue_middleware.cee). `runThrough` is the one place
  that runs a job, for workers, `sync` and test runs. A debounced job ends its wait only when its own `handle` starts, so
  the attempt carries the debounce ID.
- Bulk dispatches and `maxErrors` came on 2026-12-24 (`src/queue_bulk.cee`, `src/queue_errors.cee`,
  tests/queue_bulk.cee). `JobStore.pushAll` is behind both bulk dispatches and batches, so a batch's jobs go to Redis and
  SQS in few requests too. SQS has only answered through the fake server of the tests.
- The debug page and error reporters came on 2026-12-24 (`src/app_error.cee`, `src/debug_page.cee`, `src/debug_page/`,
  tests/error_reports.cee). `RAISED` keeps the error a request failed with beside its `HandlerError`; `answerError` takes
  it, and is the one place that reports and renders a request's failure. A new error type with an `httpError()` should call
  `raised` there and be `@tracksCaller`; code that knows why a request fails returns `await failing(what, why)`, not
  `report` and then an error, which would report it twice.
- Queue sizes came on 2026-12-24 (`src/queue_sizes.cee`, tests/queue_sizes.cee), with Laravel for Rust's counts and
  Lua script. SQS's have only answered through the fake server of the tests. `queue:monitor` (`src/queue_monitor.cee`)
  is PHP Laravel's: Laravel for Rust 0.3.0 has no such command.
- Context values came on 2026-12-24 (`src/app_context.cee`, tests/context_values.cee). The `CONTEXT` task local holds
  them, and is bound with a scope where a request (`TracedRoute`), command, job, scheduled task or workflow advance
  begins; new kinds of work should bind one too. An inline job's scope calls the job through `ContextStep`, a `dyn`
  interface, as its task would otherwise contain itself (N0343).
- `AppContext.once` and `onceFor` came on 2026-12-24 (`src/context_once.cee`, tests/context_once.cee). `RunningContext`
  holds their results beside the values, each in an `AsyncMutex` that the task computing it holds. The key is a text, as
  the package's own `Hasher` hides the one that `@derive(HashKey)` needs.
- Ticks came on 2026-12-24 (`src/ticks.cee`, tests/ticks.cee). `runBackground` runs them beside the background work, so
  `serve` has them on its own thread, and a worker or a command on its `BackgroundThread`. They wait until
  `TickManager.start` gives the process's `Host`; a captured run, as in tests, never does. Each run is an isolated task, so
  a panic ends it alone.
- The head's metadata came on 2026-12-24 (`src/head.cee`, `src/head_schema.cee`, `src/head_testing.cee`, tests/head.cee).
  `RunningContext.head` holds the request's: `TracedRoute` starts it, and `AppErrorPages.render` for a `405` and the
  like, so anything else that answers with a page must call `beginHead`. Whatever declares a route takes
  `Router.takeHead()`, as `fallback` does, or the next route gets its metadata. The keys are Laravel for Rust's own, hashes
  included, and the tests hold its values.
- The HTTP client came on 2026-12-25 (`src/http_client*.cee`, tests/http_client.cee, tests/http_client_fakes.cee, with the
  server of tests/http_site.cee), over CeeSafe.Web's `web_client` rather than CeeSafe/httpclient, which the providers use.
  `ClientTransport` opens two of its clients: `single`, for requests that can't be sent twice, keeps idle connections a
  second. The state holds the client behind an interface, and hooks, retry rules and fakes' callbacks are kept behind
  interfaces too: named directly, their types bring N0266 in every route (CEESAFE_GAPS.md).
- Processes are there since 2026-12-25 (`src/process*.cee`). `src/process_child.cee` calls `posix_spawn` itself, as lib/std
  gives a child neither a process group nor a directory (CEESAFE_GAPS.md). The tests of tests/processes.cee
  also passed on Ubuntu 24.04 (arm64), from a test binary that `ceesafec test --target linux --cc <script>` built on
  macOS, where the script runs `zig cc -target aarch64-linux-gnu.2.38`. Do that after a change to an `extern "C"` block:
  ceesafec compiles as C11, under which glibc's headers hide names that macOS's show. The whole suite passed on
  Ubuntu 26.04 (x86-64, in WSL with 4 GB), and so did the skeleton's and the generator's, with PostgreSQL 18, a replica
  of it and MySQL 8.4.13. Skipped there: the schema dumps (no `sqlite3`, `pg_dump` or `mysqldump`), AWS, and Redis
  clusters and Sentinel. macOS ran the suite on 2026-12-25 with a34b935, without database servers. In WSL ceesafec and
  clang don't fit in memory together: `--cc` a script that keeps the generated C, and compile that once ceesafec has
  ended. `Timer.sleep(0)` returns at once and gives other tasks no turn, so a loop that always has work must sleep for
  at least 1 ms now and then (`ProcessDriver.giveWay`). A task waits for the pipes with
  `AsyncFd`, and looks every 50 ms at most whether the program has ended. A started process is driven by a thread of its
  own (`Thread.service`), as a task that outlives its caller has nowhere else to run.
- Event streams came the same day (`src/event_stream.cee`, tests/event_streams.cee), and so did `Streamed` and
  `JsonStream` (`src/streamed.cee`, tests/streamed.cee), which has what the three share. The response races only waits: the
  queue, the quiet time, the client's leaving and the server's drain. A write is never in a race, as cancelling one breaks the
  connection. The producer runs beside it, and is cancelled once the response ends. A test's client now waits for the whole
  answer (`MockTransport.withHang`), where its input used to end at once, which a stream takes for a client that left; and
  `TestResponse` joins the chunks of a chunked body.
- A background thread has a 512 KB stack on macOS, and an `-O0` build's frames are large. Setting up TLS on one
  overflowed it until ceetls boxed `ClientConfig`'s certificate; `schema:dump` then ran at `-O0` with `sslmode=prefer`
  (PostgreSQL 17, without TLS on the server) and with `sslmode=require` (on a server that takes only TLS).
- `tests/aws_live.cee` has a live test each for S3, SQS and SES. On 2026-12-23 the S3 one passed against CosmoStore
  0.13.0 (`cosmostore serve <dir> 9017 <credentials>`, plain HTTP, path-style addresses), which checks signatures. The
  SQS and SES ones have never passed: they need an AWS account, which `tests/aws-live.sh up` prepares; the script and
  `tests/aws-live.yaml` haven't been run either. With made-up keys all three reach the real AWS over HTTPS and report its
  403 (`InvalidAccessKeyId`, `UnrecognizedClientException`), and the `s3` disk refuses a server whose certificate the
  system doesn't trust. The clients take the system's roots only, so a private certificate can't be tried without them.
- Database connections are pooled since 2026-12-23 (`src/db_pool.cee`). That day the posts example served 61,137 requests
  in 20 seconds to 40 clients over 3 PostgreSQL 17 connections, without an error; `compare.py` still gave 44 of 45. Waiting tasks get a connection
  first come, first served since `pool` moved to CeeSafeLibs ff78040. The other CeeSafeLibs packages stay at 4cb2fed, as
  PostgresClient names `sha256` there and a package can have only one source.
- Reads go to `DB_READ_HOSTS` since 2026-12-23 (`src/db_routing.cee`): what a request, command or job wrote is in the
  task-local `DB_ROUTING`, so code that starts work of its own must bind a new one, as `runWaiting` does. Framework code
  whose read decides a write opens its connection with `useWriteConnection()`.
- A test program holds every test, whatever `--filter` says: `out/laravel-tests run <test>` runs one without building
  again.
- A skipped live test counts as passed, so a run without the servers says nothing about those drivers.
- The named time zone test needs the system's tz database (Debian's and Ubuntu's `tzdata`).
- The root `ceesafe.toml` has a `[patch]` so that one build has one ceetls, web_core, web_transport, json and
  encoding; the skeleton, the fixture and the posts example take it with `patches = true`. See CEESAFE_GAPS.md.

## What's left

REFERENCE.md's "Not yet, or different" section is the full list, and CEESAFE_GAPS.md lists the CeeSafe gaps behind most of it. No
larger item is listed here now.
