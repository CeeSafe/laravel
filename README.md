# Laravel for CeeSafe

A port of [Laravel for Rust](https://github.com/laravel/rust) (`laravel-rust` 0.3.0) to CeeSafe. It keeps Laravel's
names and behaviour, and checks itself against what Laravel for Rust's own tests expect.

Milestones 1 and 2: an application with web routes, API routes under `/api`, Laravel's health route, `serve`,
Laravel's HTTP test helpers, and the skeleton's welcome page rendered through Inertia with assets from Vite. The plan
for the rest is in the porting plan doc.

## What's here

- `src/`: the `laravel` package.
  - `Application.configure().withRouting(...).create()`, as in Laravel for Rust.
  - `Router` (`get`, `post`, `put`, `patch`, `delete`) and `Routing` (`web`, `api`, `health`).
  - `Application.run()`: `serve [--port N]`, on 127.0.0.1:8000 by default.
  - `app.get(path)` and `TestResponse`, with `assertOk`, `assertStatus`, `assertNotFound`, `assertSee`,
    `assertHeader`, `assertJson` (Laravel's "contains" match) and `assertExactJson`; `app.getWith(path, headers)`;
    and Inertia's `assertInertia(component)` and `assertInertiaProps(props)`.
  - `Inertia.render(ctx, request, exchange, "Welcome", props)`, `route.inertia("/about", "About")` and
    `.withInertia(middleware)` for shared props: Inertia's protocol 3, the HTML document and the JSON page, and the
    409 that tells an outdated client to reload.
  - `Vite`: the tags for entry points from the build manifest (or from the dev server while `public/hot` exists),
    the React refresh preamble, and the manifest hash as Inertia's asset version. Laravel for Rust's
    `laravel-vite-rust`.
  - `Schedule`: `.withSchedule((schedule) => { schedule.command("inspire").hourly(); })`, Laravel for Rust's
    frequencies (`everyMinute` to `yearlyOn`, `weekdays`, `mondays`, `cron(...)`, the sub-minute `everySecond` to
    `everyThirtySeconds`), `between`, `unlessBetween`, `environments`, `when`, `skip`, `name`, `args`,
    `sendOutputTo`, and `schedule.call(f)` for a function; the `schedule:list [--json]`, `schedule:run` and
    `schedule:work` commands; `app.travelTo(timestamp("..."))` to test them at a given time.
  - `View`: the root view's template step (`{{ }}` holes, `~`, calls, comments), escaped as MiniJinja escapes.
  - Files under `public/` for any GET no route matches.
- `tests/`: the package's tests.
- `skeleton/`: laravel/rust's application skeleton, file for file where it can be: `src/app.cee`,
  `src/routes/web.cee`, `src/routes/api.cee`, `src/console/inspire.cee`, `src/console/mod.cee` (the schedule),
  `src/http/handlers/welcome.cee`, `src/http/middleware/handle_inertia_requests.cee`, and its tests, `tests/api.cee`,
  `tests/console.cee` and `tests/welcome.cee`. Its
  frontend (`resources/`, `public/`, `package.json`, `vite.config.ts`) is laravel/rust's, MIT licensed
  (`LICENSE.laravel-rust.md`), with the `cargo` scripts changed to `ceesafec`.
- `CEESAFE_GAPS.md`: what the CeeSafe repos are missing for the rest of the port.

## Use it

Needs ceesafec 0.95.100 or later.

```sh
ceesafec test                          # the package's tests
cd skeleton && ceesafec test           # the skeleton's tests, Laravel for Rust's included
ceesafec build && out/app serve        # then: curl http://127.0.0.1:8000/api/version
npm install && npm run build           # in skeleton/: the React welcome page, then reload http://127.0.0.1:8000
```

A route file:

```ceesafe
fn api(route: borrow mut Router) -> Result<void, RouteError> {
    route.get("/version", Version {})?;
    return Ok();
}
```

A test, from laravel/rust's `tests/api.rs`:

```ceesafe
@test
async fn theApiReportsLaravelsVersion() -> Result<void, TestFailure> {
    let app = application()?;
    let response = await app.get("/api/version")?;
    response.assertOk()?;
    response.assertJson(expected)?;   // {"laravel": VERSION}
    return Ok();
}
```

## Not yet

- Handlers are structs with an `impl Handler<AppState>`, not closures, and take httpserver's `(ctx, request,
  exchange)`, not extractors. See `CEESAFE_GAPS.md`.
- No `route.fallback`: an unknown path is a file under `public/` or httpserver's 404.
- The health route always reports the application up.
- Inertia: no error page, no session `status`, no partial reloads or deferred, merge and once props, no dot-key
  props, no `<head>` beyond the title, no server-side rendering. The version check runs in `render`, not as
  middleware, and the manifest is read on each request.
- The root view's template step has no `{% %}` statements or filters.
- The scheduler runs its tasks one after another in the program's process, and has no scheduled jobs, `exec` or
  `shell` tasks, hooks, events, `withoutOverlapping` or `onOneServer` (which need cache locks: a task that asks for
  them stops the application), `schedule:clear-cache` or `schedule:interrupt`. A task's clock is UTC, a fixed
  offset or the system's (`timezone(...)`); there is no time zone database.
