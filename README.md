# Laravel for CeeSafe

A port of [Laravel for Rust](https://github.com/laravel/rust) (`laravel-rust` 0.3.0) to CeeSafe. It keeps Laravel's
names and behaviour, and checks itself against what Laravel for Rust's own tests expect.

This is Milestone 1: an application with web routes, API routes under `/api`, Laravel's health route, `serve`, and
Laravel's HTTP test helpers. The plan for the rest is in the porting plan doc.

## What's here

- `src/`: the `laravel` package.
  - `Application.configure().withRouting(...).create()`, as in Laravel for Rust.
  - `Router` (`get`, `post`, `put`, `patch`, `delete`) and `Routing` (`web`, `api`, `health`).
  - `Application.run()`: `serve [--port N]`, on 127.0.0.1:8000 by default.
  - `app.get(path)` and `TestResponse`, with `assertOk`, `assertStatus`, `assertNotFound`, `assertSee`,
    `assertHeader`, `assertJson` (Laravel's "contains" match) and `assertExactJson`.
- `tests/`: the package's tests.
- `skeleton/`: laravel/rust's application skeleton, file for file where it can be: `src/app.cee`,
  `src/routes/web.cee`, `src/routes/api.cee`, and its tests, `tests/api.cee` and `tests/welcome.cee`.
- `CEESAFE_GAPS.md`: what the CeeSafe repos are missing for the rest of the port.

## Use it

Needs ceesafec 0.95.100 or later.

```sh
ceesafec test                          # the package's tests
cd skeleton && ceesafec test           # the skeleton's tests, Laravel for Rust's included
ceesafec build && out/app serve        # then: curl http://127.0.0.1:8000/api/version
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
- No `route.fallback`: an unknown path gets httpserver's 404.
- The health route always reports the application up.
- The welcome page is plain HTML. Inertia and Vite come in Milestone 2.
