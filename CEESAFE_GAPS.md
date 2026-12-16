# Gaps found in the CeeSafe repos

Gaps met while porting Laravel for Rust (laravel/rust and laravel/rust-framework, `laravel-rust` 0.3.0) to CeeSafe,
to fix later. Each says where it is, what Laravel needs it for, and how it was worked around here, if it was.

Checked against: ceesafec 0.95.100 (CeeSafe/CeeSafe f709f87), httpserver c101425, CeeSafe.Web 63dbf26,
CeeSafeLibs json 01b4db6.

Kinds: **blocker** (a Laravel feature can't be ported until it's fixed), **workaround** (ported another way, worse
than it should be), **papercut** (small friction), **docs** (the repo says something that isn't so).

## Language and compiler (CeeSafe/CeeSafe)

| Gap | Kind | Laravel needs it for | Here |
|---|---|---|---|
| No macros or custom attributes (ADR 0087; attributes are closed, N0290). | workaround | `#[laravel::test]`, `#[derive(Model)]`, `json!`, `migrations!`, `schema!`, the 58 proc macros. | By design. The plan's answer is a generator, `laravel-gen`, that writes the code in the open. |
| No re-exports (`pub use`). A package can't hand on a dependency's types. | workaround | `laravel::prelude::*`: one import gives an app everything. | The skeleton lists httpserver, web_http and json itself, and imports `Handler`, `Context`, `Reply` from them. |
| No stored async closures (async closures are only arguments to spawn/race/all/shield; owning closures are `Box<dyn fn>`, sync). | workaround | `route.get("/version", async \|\| Json(...))`: most routes are closures. | Each route is a struct with an `impl Handler<AppState>`. Five lines become fifteen. |
| No blanket impls and no variadic generics. | blocker | axum-style extractors: a handler is any `async fn(A, B, ...) -> impl IntoResponse` whose arguments are pulled from the request. | Not ported. Handlers take `(ctx, request, exchange)`. The generator could write adapters. |
| No `TypeId` or `Any`. | blocker | The service container (`app.part::<T>()`, `app.make::<T>()`), keyed by type. | Not ported yet (Milestone 3). |
| No task-local storage. | blocker | Laravel's ambient context (the current request, auth user, DB transaction) reached without passing it. | Not ported yet. |
| `expr ?? { return ...; };` can't stand as a statement (N0225), and there's no `let ... else`. | papercut | Unwrapping a result whose error is dropped. | A `match`, or a helper fn that uses `?`. |
| The generated C gets `-Wmissing-braces` warnings from gcc (12 in this package's test build, more in httpserver's hello), though the README calls the C warning-clean. | docs | | None needed: the build succeeds. |

## httpserver (CeeSafe/httpserver)

| Gap | Kind | Laravel needs it for | Here |
|---|---|---|---|
| No fallback route. A `{*rest}` catch-all per method would answer 404 where 405 is right. | workaround | `route.fallback(...)` in the skeleton's web routes, and custom 404 pages. | An unknown path gets httpserver's own 404. `Router.fallback` isn't offered. |
| It names its types `Router` and `Health`, which are also Laravel's names. | papercut | | Selective imports (`import httpserver.App;`). |

## CeeSafe.Web (CeeSafe/CeeSafe.Web)

| Gap | Kind | Laravel needs it for | Here |
|---|---|---|---|
| The README says "M0 ... nothing is usable yet", but httpserver is built on these packages and serves HTTP/1.1 and HTTP/2. | docs | | |

## json (CeeSafe/CeeSafeLibs)

| Gap | Kind | Laravel needs it for | Here |
|---|---|---|---|
| No literal for a JSON value (`json!`). An object of one key is four lines and two error checks. | workaround | Every `assert_json(json!({...}))` in Laravel's tests, and many handlers. | Built by hand with `JsonValue.object()` and `insert`. The generator could turn a JSON literal into this code. |

## Libraries that don't exist yet

Each is a blocker for the Laravel feature named.

| Missing | Laravel feature |
|---|---|
| MySQL client | `db` with MySQL (PostgreSQL and SQLite clients exist) |
| Redis client | cache, queues, sessions, broadcasting on Redis |
| S3 client | `storage` on S3 |
| SQS client | queues on SQS |
| SES client | mail through SES |
| Template engine | views, mail templates |
| Inertia adapter and a Vite manifest helper | the skeleton's welcome page (Milestone 2) |
| Regex | validation rules (`regex`), routing constraints |
| Time zone database | `Carbon`-style dates in a zone, the scheduler's zones |
| Command-line parser | `artisan`-style commands (`serve`, `migrate`, `make:*`) |
| Validation | `validate!` and form requests |
| Fake data | model factories |
| Pluralizer | `Str::plural`, table names from model names |

## Environment

| Gap | Kind | Here |
|---|---|---|
| The installer at ceesafe.github.io couldn't be reached from the cloud environment this was built in. | papercut | ceesafec was taken from the GitHub release assets instead, and its SHA-256 checked against `SHA256SUMS`. |
