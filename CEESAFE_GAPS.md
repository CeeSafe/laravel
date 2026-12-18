# Gaps found in the CeeSafe repos

Gaps met while porting Laravel for Rust (laravel/rust and laravel/rust-framework, `laravel-rust` 0.3.0) to CeeSafe,
to fix later. Each says where it is, what Laravel needs it for, and how it was worked around here, if it was.

Checked against: ceesafec 0.95.100 (CeeSafe/CeeSafe f709f87), httpserver c101425, CeeSafe.Web 63dbf26,
CeeSafeLibs json 01b4db6.

Status 2026-12-16: the gaps marked **Fixed** are fixed in ceesafec 0.95.102 (CeeSafe main a5b3d2e) and regex is in
CeeSafeLibs main (b4bd46d). This package still builds with 0.95.100 until it moves to 0.95.102.

Status 2026-12-17: most of the remaining gaps have fixes on branches that aren't merged or released yet. None of
those fixes is used here yet, and this package still builds with 0.95.102. To be taken up after a release:

| Repo, branch | What it settles |
|---|---|
| CeeSafe/CeeSafe `claude/laravel-gaps-language-adrs` (ADRs 0377–0388) | a source list on a view result (`-> borrow(a, b) StringView`); `drop`, `using`, `own` and `where` as names; one-line raw literals; `Async.blocking(move () => …)` and `o.take()`; a block closure's result type; a scope for a package's tests; `<` on text; `i64.fromValue(v)`; a slice of a literal of constants is static; method bounds that name the struct's parameters, and generic wrappers around boxed handlers (N0343); assigning through a call's reference (`guard.data().bytes = x`). Refused by ADR 0381: the console and effect-less `dyn` methods stay blocking in async code; ADR 0386: no type aliases; ADR 0376: extractors stay a generator's job |
| CeeSafe/CeeSafe `claude/laravel-gaps-adr-0375` | stored and owning async closures (`async fn` values, `Box<dyn async fn>`) |
| CeeSafe/CeeSafe `claude/laravel-gaps-adr-0389` | caller locations and function names (`@tracksCaller`, `Location`, `functionName`) |
| CeeSafe/CeeSafe `claude/laravel-gaps-std-adrs` (ADRs 0390–0393) | civil dates, times, zones, RFC 3339 and formatting in lib/std; `toString` on integers, `f64.isFinite` and the other float classes, `String.appendAscii`; `patches = true`, so a dependency's `[patch]` is taken; `parse --dump-ast=json` with doc comments |
| CeeSafe/CeeSafe `claude/laravel-gaps-compiler-bugs` | the double free of a by-value `this` on `String`, `impl I for A?`'s C name, N0266's count of a cycle, `String.format` in a closure, `test --interp` (exit 70; a test that needs C is skipped), ADR 0372 (`void?`, so `TaskLocal.with` takes an `f` that returns nothing). Slow gcc builds only partly: gcc's stack protector still walks the async frames. Still open: `KEY.scope(v, f)` with an `f` that returns nothing (N0222) |
| CeeSafe/CeeSafe.Web `claude/laravel-gaps` (Web ADRs 0033, 0034) | a response head that grows to 16 KiB; `Exchange.restart` for error replies |
| CeeSafe/httpserver `claude/laravel-gaps` (its ADRs 0001–0005) | fallback routes, an error hook, cron unions and `L`/`W`/`#`, named zones, `ViteAssets` (needs a compiler with ADR 0390) |
| CeeSafe/sqlite `claude/laravel-gaps` | the pragma's schema argument, shared in-memory databases, an async layer, interrupts |
| CeeSafe/PostgresClient `claude/laravel-gaps` | git dependencies (no `[patch]` needed), `connectReporting` with the server's SQLSTATE |
| CeeSafe/CeeSafeLibs `claude/laravel-gaps` | bcrypt 0.2.0 (`$2y$`, strict verify), json 0.2.0 (`Json.literal`) |
| CeeSafe/CeeSafeLibs `claude/laravel-new-libs` | new packages: pool, inflect, jinja, mime, smtp, args, fake, sigv4, idna, url, validate, time, tzdata |

Not settled anywhere yet: macros (by design), blanket impls and variadic generics, operator overloading (by design),
type aliases (ADR 0386) and Inertia's server-side rendering.

Status 2026-12-18: the Redis and MySQL clients exist now, CeeSafe/RedisClient (864eace) and CeeSafe/MySqlClient
(e1f5e8d), and this package uses both. What they lack is in their sections below.

Status 2026-12-18, later: the AWS clients exist now too, CeeSafe/AwsClient (799ebad), with S3, SQS and SES v2 and
SigV4 signing, and this package uses it for file storage on S3, the `sqs` queue driver and the `ses` mailer. What it
lacks is in its section below.

Kinds: **blocker** (a Laravel feature can't be ported until it's fixed), **workaround** (ported another way, worse
than it should be), **papercut** (small friction), **docs** (the repo says something that isn't so).

## Language and compiler (CeeSafe/CeeSafe)

| Gap | Kind | Laravel needs it for | Here |
|---|---|---|---|
| No macros or custom attributes (ADR 0087; attributes are closed, N0290). | workaround | `#[laravel::test]`, `#[derive(Model)]`, `json!`, `migrations!`, `schema!`, the 58 proc macros. | By design. The plan's answer is a generator, `laravel-gen` (`gen/`), that writes the code in the open; it writes models so far. |
| **Fixed in 0.95.102** (ADR 0364, `public import`). No re-exports (`pub use`). A package can't hand on a dependency's types. | workaround | `laravel::prelude::*`: one import gives an app everything. | The skeleton lists httpserver, web_http and json itself, and imports `Handler`, `Context`, `Reply` from them. |
| No stored async closures (async closures are only arguments to spawn/race/all/shield; owning closures are `Box<dyn fn>`, sync). | workaround | `route.get("/version", async \|\| Json(...))`: most routes are closures. | Each route is a struct with an `impl Handler<AppState>`. Five lines become fifteen. |
| No blanket impls and no variadic generics. | blocker | axum-style extractors: a handler is any `async fn(A, B, ...) -> impl IntoResponse` whose arguments are pulled from the request. | Not ported. Handlers take `(ctx, request, exchange)`. The generator could write adapters. |
| **Fixed in 0.95.102** (ADR 0362, `typeId<T>()`, `Any`, `Downcast`). No `TypeId` or `Any`. | blocker | The service container (`app.part::<T>()`, `app.make::<T>()`), keyed by type. | Not ported yet (Milestone 3). |
| **Fixed in 0.95.102** (ADR 0366, `TaskLocal<T>`). No task-local storage. | blocker | Laravel's ambient context (the current request, auth user, DB transaction) reached without passing it. | Not ported yet. |
| **Fixed in 0.95.102** (ADR 0363). `expr ?? { return ...; };` can't stand as a statement (N0225), and there's no `let ... else`. | papercut | Unwrapping a result whose error is dropped. | A `match`, or a helper fn that uses `?`. |
| **Async file I/O fixed in 0.95.102** (ADR 0365, `AsyncFiles`). `borrow web_http.Request` isn't `Share`, so `Async.blocking` can't read it on a worker thread (N0334). An async fn can't do file I/O itself (N0295). | workaround | Every handler that reads a file: Inertia's root view, the Vite manifest. | `Inertia.render` copies what it needs from the request (the `X-Inertia` headers, the URL), then reads the files in `Async.blocking`. An async file API, or a `Share` view of a request, would remove the copying. |
| A function with two or more reference parameters can't return a `StringView` of one of them without a borrow list, and `borrow(x) StringView` is a reference to a reference. | papercut | Small text helpers ("the `file` of this chunk of this manifest"). | Helpers take one reference and return an index or a copy. |
| **Fixed in 0.95.102** (ADR 0370, they are contextual now). `import` and `internal` are reserved words, so they can't name a variable (`for (import in chunk.imports)`). | papercut | Vite's manifest has a field called `imports`. | Named `imported`. |
| **Not a bug:** the specification says so. A whitespace-only line in a raw `"""` literal comes out empty. | papercut | Expected HTML in tests, where a template line rendered to spaces. | The test builds that line by hand. |
| **By design:** a hole names a value or a field. 0.95.102 adds `AsyncConsole.writeErrorLine` (ADR 0365). No interpolation in `AsyncConsole.writeLine` holes for a computed value; `{e.message()}` must go into a local first. | papercut | Log lines. | A local. |
| **Fixed in 0.95.102** (ADR 0367). `Environment` can read one variable but can't list them, and can't set one. | workaround | Laravel's `Env` holds the whole process environment, and `Application::run` exports `.env` into it so libraries that read the environment directly see those variables. | `Env` asks the process for each name as it's read. `.env` stays inside `Env` (`env.dotEnv()` lists it); libraries that call `Environment.variable` themselves don't see it. |
| **Fixed in 0.95.102** (ADR 0367, `variable` is static). `Environment.variable(name)`'s result is tied to `name`'s region, though the text is static. | papercut | Returning a variable's value from a method that also takes `this`. | `Environment.variableOs(...)` (whose result is static), then `toUtf8()`. |
| **Fixed in 0.95.102** (ADR 0368, Unicode 17). No Unicode character classes (letters, digits, `is_alphanumeric`). | papercut | dotenvy ends a `$NAME` at the first character that isn't alphanumeric in Unicode's sense. | ASCII letters and digits count, and so does any character beyond ASCII that isn't whitespace. Whitespace has its own small table. |
| **Fixed in 0.95.102** (ADR 0365, and a note in the guide's testing page). An `async fn` test can't read a file (N0295); a plain `@test fn` can. | docs | `.env` tests. | Plain `@test fn`. |
| No standard date or time-of-day type: `UnixTime` and `Clock.localOffset` only, with no civil date (year, month, day, weekday), no RFC 3339 reading or writing, and no formatting. | workaround | The scheduler's next run (`2026-10-05 08:01:00`), `schedule:list --json`'s dates, `app.travel_to("2026-10-05T09:05:47Z".parse())`, and Carbon-style dates generally. | `schedule.cee` has Howard Hinnant's days-to-civil and civil-to-days, `timestamp(text)` for RFC 3339, and its own formatting. |
| A function can't name itself: no `type_name`, no caller location (`#[track_caller]`). | papercut | `schedule:list` shows a scheduled function by its path, or a closure as `Closure at: src/console/mod.rs:12`. | A scheduled function is `Closure` until `.name(...)` names it. |
| A scheduled function is a plain `fn(borrow Application, borrow mut Output) -> Result<void, TaskError>`: no stored async closures and no blanket impls (rows above), so it can't be async, take injected services, or capture state without a `Box<dyn fn>` and `move`. | workaround | `schedule.call(\|records: Inject<Records>\| async move { ... })`. | Named functions and closures that capture nothing; they reach the application through `app`. |
| **Fixed in 0.95.102.** The generated C gets `-Wmissing-braces` warnings from gcc (12 in this package's test build, more in httpserver's hello), though the README calls the C warning-clean. | docs | | None needed: the build succeeds. |
| `drop`, `using`, `own` and `where` are reserved words, so they can't name a method or a variable. | papercut | `Schema::drop("users")`, a changed column's `->using(...)`, and `where` clauses. | `Schema.dropTable`, `ColumnDefinition.convertUsing`; locals named otherwise. |
| `if (c) mut a else mut b` isn't an expression (N0102), so a condition can't choose which variable a `borrow mut` argument lends. | papercut | MySQL's `migrate:fresh` sorts each object into views or tables as it reads them. | An `if` with a call in each branch. |
| `Async.blocking` lends its closure's captures, so an owned value can't be moved into the blocking call; a `move` closure is refused there (N0209), and an optional has no `take()`. | workaround | Closing a SQLite connection (its `close` takes the connection) without blocking the task. | The connection is pushed into a one-element `Vector` that the closure `pop()`s. |
| A block closure given to `Async.blocking` can't infer its result type (N0236). | papercut | Each blocking SQLite call, which returns a result or an error. | Expression closures: `() => if (...) a else b`, `() => match (...) { ... }`. |
| An async fn may not write to the console (N0295), and `Command.handle` is sync, so a command that does async work writes from async code through `Async.blocking`. | workaround | `migrate` prints `Migrating `x`...` before each migration runs, as the migrator calls back. | The migrator's messages go through `await Async.blocking(() => out.message(...))`; the command runs the migrator with `Async.run`. |
| An interface method called from an async fn counts as blocking unless the interface declares it `@effects()` (N0295), and each implementation repeats the annotation. | papercut | `Migration.name()`, which the migrator reads between awaits. | `@effects() fn name(borrow this) -> StringView` in the interface and in every migration. |
| One namespace per package, tests included: a private `enum Command` in one file collides with the public `Command` interface in another, and a test file's helper (`failure`, `contains`, `Registered`) collides with a library's private one. `Scratch` is a built-in name. | papercut | Laravel's names (`Command`, a schema `Command`). | `BlueprintCommand`; test helpers named apart. |
| `StringView` has no `<` (N0207); `u32` has no `toString`; `String` has no `pushByte`; `f64` has no `isFinite`. | papercut | Sorting connection names, error codes in messages, escaping SQL text byte by byte, refusing an infinite default. | `a.compare(b) < 0`, `String.format($"{n}")`, appending one-byte slices, `x - x != 0.0`. |
| **Compiler bug**, in 0.95.102: an interface implemented for an optional, `impl IntoA for A?`, passes `check` and runs in the interpreter, but `build` and `test` emit C that doesn't compile: the method's C name keeps the `?` (`ceeM_2A?_intoA`). | workaround | `filter(None)`: an optional condition that adds nothing. | `Builder.filterSome(condition)` takes the optional, and `IntoCondition` isn't implemented for one. |
| No operator overloading (language-spec.md §6, by design). | workaround | `col("a").eq(1) & col("b").gt(2)`, `!condition`, `col("votes") + 1`. | `and`, `or`, `negate`, `plus`, `minus`, `times`, `dividedBy`, `remainder`. |
| `String.format` in a closure that is an expression, `.mapErr((e) => failed(String.format($"{path} isn't UTF-8")))`, is refused (N0250, N0240: `format_run__` is used after it was moved). Seen once, not reduced. | papercut | Error messages that name the file. | A `match`. |
| A static function of an interface can't be called on a built-in type by name: `i64.fromValue(v)` is N0200, though `T.fromValue(v)` with `T = i64` works. | papercut | Reading a column as an integer, which the other integer types build on. | A plain function beside the interface. |
| A function without reference parameters can't return a slice of a literal (N0245): the array must be a `static`. | papercut | `$hidden = ["password", "remember_token"]`. | `hidden()` returns the names in one text, separated by commas. |
| `ceesafec parse --dump-ast` leaves out doc comments, and its format isn't specified; there is no JSON form. | papercut | `laravel-gen` reads models from it. | Settings are functions in `impl Model`; an unknown form is an error, not a guess. |
| No type aliases. | papercut | `withDatabase(section)`, whose function type (`@effects(alloc) fn(borrow mut DatabaseConfig, borrow mut Env) -> Result<void, AllocError>`) is a field, a parameter and an optional. | Written out each time. |
| A `[patch]` applies only in the package being built, not in a package that depends on the one that has it. | workaround | The skeleton depends on `laravel`, which needs a patch for `postgres` (below). | The skeleton's `ceesafe.toml` repeats `laravel`'s `[patch]`. |
| **Compiler limit**, in 0.95.102: an instantiation is refused (N0266, "made of more than 1048576 types and members") for ordinary mutually recursive types, with no polymorphic recursion. `typeWeight` (`src/check/lazy_instances.cee`) counts a member each time it occurs, and doesn't keep a count that met a type inside itself (`weightCuts`), so types in a cycle are counted again along every path. The count also depends on which type is reached first, so an unrelated change, or an app that uses the package, can bring the error. Counting each distinct type once, or keeping one count for a whole cycle, would avoid it. | workaround | The query builder: a `Select` holds expressions and conditions, and both can hold a `Select`. Generic code over it, such as `ModelQuery<M>`, reached the limit. | A nested select is a `Box<dyn NestedSelect>` (`src/query.cee`), which ends the cycle; it costs a virtual call. |
| A value of a type parameter `R` that a stored `fn(borrow mut Faker) -> R` returns counts as borrowing the argument, so the next call with the same `borrow mut` is N0241. The bound `R: Send` ends that, but the message doesn't say so. | papercut | A factory's definition and states, called in turn with one `Faker`. | `Factory<M, R: ModelRowValues + Send>`. |
| Stored closures capture nothing (a capturing one is a `Box<dyn fn>`). | papercut | `.state(move \|user, _\| user.name(name))`. | A factory's states capture nothing; a value from outside goes in with `with(User.row()...)`. |
| A generic method's bound can't name its struct's own type parameter: `R: RowOf<M>` in `ModelQuery<M>` is N0204. | workaround | `User::query().update(...)` taking only a `User`'s columns, checked at compile time. | `ModelQuery.update` takes any `ModelRowValues`, and another model's row is an error when it runs. |
| A generic handler wrapped around a boxed handler is instantiated without end (N0343), when the box is itself made by the generic code. | workaround | Wrapping each web route in its session and cookies. | `WebRoute<H>` holds the handler unboxed, and `Router.add` makes it (`src/routing.cee`). |
| `TaskLocal<T>.with(f)` can't take an `f` that returns `void` (N0226), and a field can't be assigned through a call's result (`guard.data().bytes = x`, N0216). | papercut | Marking the current request (it sends the `XSRF-TOKEN` cookie) and keeping its body. | The request's methods return `true` for `with`; the guard's data goes into a local first. |
| A package's test program is one C file (660,000 lines here) that gcc compiles at `-O2` in over 10 minutes (one run went past 30 and was stopped). | papercut | Running the tests after each change. | `ceesafec test --cflag -O0`, about 3.5 minutes; `--cc clang --cflag -O0 --jobs 4` builds and runs the suite in about 80 seconds. |
| **Compiler bug**, in 0.95.102: a method of an interface that takes `this` by value, implemented for `String` (or `Vector<u8>`), doesn't move its receiver: the caller frees it again after the call, a double free (`interface I { fn into(this) -> String; } impl I for String { fn into(this) -> String => this; }`, then `let t = String.from("…")!; let u = t.into();` aborts; the C drops `v_text` after passing it). Generic callers (`fn take<V: I>(v: V) => v.into()`) do the same; a struct of the program's own is moved correctly, and a static `fn into(value: Self)` called as `V.into(value)` works. The interpreter faults on the same program ("access out of bounds of local"). | workaround | `session.put("name", text)` with a `String`, and so `regenerateToken`; `col("name").eq(text)`. | `SessionValue.intoJson` is static (`V.intoJson(value)`), and there is no `IntoExpr for String`: a `String` goes in as `text.view()`. |
| A raw `"""` literal can't be on one line: its opening `"""` must end its line (N0011). | papercut | Short JSON in tests, `"""{"email": "a@b.co"}"""`. | Three lines each, or an escaped string. |
| A string literal can't meet an interface bound (N0267): with `fn with<V: IntoJson>(key, value: V)`, `.with("k", "lit")` is refused, so a literal has to become a `String` or a `JsonValue` first. | papercut | `json!`-style objects built by chaining (`Json.object().with("name", "Taylor")`). | Found while writing json 0.2.0; that package takes literals through `Json.literal`. |
| Under `ceesafec test --interp` the web tests end with exit status 70 and no message. | papercut | Running a test without the C build. | Native builds only. |
| `dyn Any.typeId` isn't declared `@effects()`, so `Downcast.to`, which calls it, counts as blocking, and an async fn can't call it (N0295). | workaround | The event dispatcher, which keeps an event as `Box<dyn Any + Send + Share>` and hands each listener its own type from async code. | `EventPayload` (`src/event.cee`) keeps the `TypeId` beside the box and reads the value through a pointer cast in an `unsafe` block, after comparing the ids. Declaring `typeId` `@effects()` in `Any` would remove it. |
| A type can implement a generic interface for one type argument only: a second `impl EventListener<B> for T` is refused, as `T` already has the method (N0228). | papercut | A subscriber that listens for several events in one type. | One listener type for each event. |
| Tasks are structured: a child task ends before the scope that started it, so a handler can't start work that goes on after its response (no `tokio::spawn`). | workaround | `dispatch_background`, `flexible`'s refresh after a stale read, and the `database` cache store's hourly prune in a background task. | Not ported, but the prune: it runs during the write that finds it due, which waits for it. |
| Only `Async.spawn`, `race`, `all` and `shield` take an async closure, so a library function can't take an async callback (the stored async closures row above is the same gap). | workaround | `cache::remember(key, ttl, async \|\| query().await)` and a lock's `get(async \|\| ...)`, whose callbacks usually query the database. | `remember` and `get` take a callback that isn't async; a value that needs a query is read with `get`, then `put`. |
| A panic stops the whole program: there is no unwinding, and a task's panic can't be caught by the code that awaits it (tokio's `JoinError`). | workaround | `queue:work`, which keeps running after a job panics: Laravel for Rust's worker runs each job in a task and reports a panic as "a job couldn't be settled". | A job that panics (an index out of range, an `!` that fails) stops the worker. Its row stays held, and the next worker takes it again once the hold lapses (60 seconds), as an attempt. Running each job in a process of its own would isolate it, at the cost of a process per job. |
| `Result<T, void>` is refused (N0226), as `void?` was before ADR 0372. | papercut | Helpers that have already written their refusal to the console and only say that they did. | An empty `struct Refusal {}` as the error. |
| A parameter of a plain function type, `matches: borrow fn(borrow Pushed<J>) -> bool`, counts as blocking when called from async code (N0295), though the function given is pure; the message says so, but the fix (`borrow @effects() fn(...)`) isn't the first thing a library author writes. | papercut | `fake.assertPushedWhere(...)` and `fake.assertDispatchedWhere(...)` in an `async` test. | The queue fake's predicates are `@effects()`. The event fake's aren't yet, so they work only in plain tests. |
| A `StringView` field needs a region parameter (N0270), so a struct built from static text in one place and owned text in another holds `String`s. | papercut | `#[job(queue = "podcasts", tries = 3, backoff = [...])]`: a job's options, set once. | `JobOptions` holds `String`s, and a job fills them in `fn options(options: borrow mut JobOptions)`, called when it is registered and dispatched. |
| An interface implemented for `StringView` can't be used through a `borrow R` bound, as a scoped type can't be a generic argument there (N0274), and a `StringView` is already a borrow (N0246). | papercut | `Mail::to(...)`, `cc`, `bcc` and `reply_to`, which take `&str`, `String`, an `Address` or a list of them through one trait. | `Recipients` takes its value by value, so `Mail.to(address)` moves an `Address`; a caller that keeps it passes `.clone()`. |
| `StringView` doesn't implement `Display`, and an interpolation (`$"orders.{id}"`) given to a generic `D: Display` parameter loses what the checker knows about the closure it holds: inside `@effects(alloc)` code the call counts as blocking (N0295). So one method can't take both a literal and an interpolation. | papercut | `Channel::private(format!("orders.{}", id))` and `Channel::private("orders")` in an event's `broadcast_on`. | `BroadcastChannels.privateChannel("orders")` takes a `StringView`, and `channels.add(ChannelKind.Private, String.format($"orders.{id}"))` takes the formatted `Result<String, AllocError>`, so `broadcastOn` needs no `?`. |
| A method on a `dyn` interface counts as blocking from async code unless the interface declares its effects, and an implementation must then fit them (N0295). | papercut | An event's `broadcast_on`, `broadcast_as`, `broadcast_with` and `broadcast_when`, which the dispatcher calls through a type-erased registration from async code. | The erased `prepare` is `@effects(alloc)`, so a `Broadcast` implementation can allocate but not do I/O; Laravel for Rust's methods may do anything synchronous. |
| A tuple can't be the value of an `if` or `match` arm (N0100), and a function can't return `Result<borrow(this) T, E>` (N0246). | papercut | Splitting a channel's wire name into its kind and name in one expression, and returning the configured connection a lookup found or why it can't be used. | `requestedChannel` returns the kind and the caller slices the name after its prefix; `BroadcastingConfig.usable` returns a copy of the connection's settings. |
| A package's own item hides the lib/core item of the same name, with no qualified name to reach the hidden one. This package's broadcast `Channel` hides lib/core's `Channel<T>` everywhere in it. | workaround | The Reverb server's activity log (`reverb:start --debug`), which Laravel for Rust sends from the connections' tasks to the printing task over a channel. | `ReverbLog` keeps the lines in a `Mutex<Vector<..>>`, which the command's watcher takes every 100 ms, as `queue:work` polls for Ctrl+C. |
| An imported interface can't bound an interface's own type parameter: `interface RichFeature<S: HasFeatures, V: ToJson + FromJson>` is N0204 ("'ToJson' is not an interface"), though the same bound works on a function or an `impl` in the same file, and a bound on an interface of the package's own works there too. | papercut | A rich feature's value, which the store keeps as JSON. | `RichFeature<S, V>` has no bound on `V`; the functions and `impl`s that use it say `V: ToJson + FromJson`. |
| No associated types, so an interface's related types are type parameters (`Feature<S>`, `RichFeature<S, V>`), and a parameter isn't inferred through an argument that is lent into an optional: with `fn activeNamed<S>(name: StringView, scope: (borrow S)?)`, `activeNamed("new_api", borrow member)` is N0265. It is inferred when another argument names it (`active(NewApi {}, borrow member)` infers `S` from `NewApi`'s one `impl Flag<S>`). | papercut | `user.features().active(new_api)`, with `Feature::Scope` and `Feature::Value`; `AnyFlag` methods that take the user. | The flag goes in as a value (`NewApi {}`) beside the scope; methods by name and `all` take the scope's type, `activeNamed<Member>(..)`. |
| A list of type parameters can't span lines: `fn f<\n    A,\n    B,\n>(` and `impl<\n    ...\n> I for T` are N0100, and `ceesafec fmt` doesn't wrap one, so a header with three or four bounded parameters is one long line. | papercut | `fakeRichFeatureUsing<S, V, F>` and the `RequireFeature` handler's `impl`. | One line, past the width. |
| A route's handler that calls a handler it holds as `Box<dyn Handler<AppState>>` is refused (N0343: `WEB_REQUEST.scope` "calls itself with that closure"), as the boxed handler could be a `WebRoute` (above, for the same cause). | workaround | `RequireFeature::new(flag).otherwise(handler)`, which answers with another handler. | `FeatureRoute<S, F, H, O>` holds the other handler unboxed, as a type parameter that `otherwise` changes. |
| A value whose `drop` does file I/O can't go out of scope in an async fn (N0295), as the drop runs there like any blocking call. There is no async drop and no way to hand a drop to `Async.blocking`. | workaround | `Storage::fake("s3")`, whose temporary directory is removed when the fake drops, in an async test. | `FakeDisk` removes its directory in its drop, so a test that fakes a disk is a plain `@test fn` that runs its async part with `Async.run`. |
| `Async.timeout`, `race` and `all` take async closures written in place: an `@effectsOf` closure parameter can't be run under one (N0342 where the function is called with an async closure, N0295 inside: it "calls through a closure of type `borrow mut fn() -> ..`, which has no effect list"). | blocker | A workflow step's `timeout(span)`, which cancels the step's work once the time is up and counts it as a failed try. | Not ported: steps have no timeout. The lease renewal races the whole advance, an `async fn` of its own, rather than a step's work. |
| A task can't be left pending: an async fn returns or is cancelled with its caller. | workaround | A workflow's `run.sleep(..)` and `wait_for(..)` suspend the run by never completing; the advance drops `handle`'s future, and nothing after the operation runs. | Every operation returns an error of kind `Suspended` once the run suspends, which `handle` passes on with `?`; after one has returned, each later operation returns it too, so a workflow that matches it away runs no further step. A sleep or wait first waits for the operations beside it to finish. |
| A task's suspension can't be observed: there is no hook for when a task awaits something, and no way to poll a task by hand and see it pending. | blocker | Laravel for Rust's determinism check "awaited something outside a step", which polls `handle` itself and sees it pending while none of the run's operations is. | Not ported: a workflow that awaits outside an operation isn't caught. |
| No way to yield to the other tasks of a scope without a timer. | papercut | `try_join!` of a workflow's operations polls each before any suspends the run, so an overlap (an unnamed sleep beside another operation) is found whichever comes first. | A suspension sleeps 1 ms (`Timer.sleep(1)`) before it waits for the other operations, so the ones started beside it reach the run first. |
| An isolated task (`spawnIsolated`) ends alone when it traps, but it owns what it captures (N0349), so work that borrows the run and the application can't run in one. | workaround | A workflow step whose work panics counts as a failed try, and a panic in `handle` fails the run (`a_panic_between_steps_fails_the_run`). | A panic in a step or in `handle` stops the worker, as for a job (above); the run's lease lapses after 60 seconds, and the next advance runs it again. |
| `ceesafec test` writes its harness into the package's namespace, with a type `TestRun` (`begin`, `passed`, `failed`, `unknown`): a library with a public `TestRun` of its own can't build its tests (N0200 in `out/ceesafe-test/harness.cee`). | papercut | `laravel::testing::TestRun`, what `app.workflow(job)` returns. | Named `WorkflowTestRun`. |

## httpserver (CeeSafe/httpserver)

| Gap | Kind | Laravel needs it for | Here |
|---|---|---|---|
| No fallback route. A `{*rest}` catch-all per method would answer 404 where 405 is right. | workaround | `route.fallback(...)` in the skeleton's web routes, custom 404 pages, and serving `public/` for what no route matches. | `httpserver_static`'s `Files` is mounted at `GET /{*path}` on `public/`, behind a check that answers a path naming no file with the 404 error page; unmatched GETs are files or that page, other methods httpserver's answer. `Router.fallback` isn't offered. |
| No error hook: a handler's `HandlerError` becomes httpserver's own 500 page. | workaround | Error pages and Inertia's error page (`error_page() -> "Error"`). | `WebRoute` (every route of the `web` and `api` groups) renders the error page itself when its handler fails with `Status` or `Internal` before it sends the head. A `HandlerError` carries only a status, so the page and JSON show its reason, not a message: `ErrorPage.send` takes one. |
| `httpserver_vite` serves a single-page app and proxies Vite's dev server, but has no helper for Laravel's manifest tags (`@vite(...)`). | workaround | The root view's `vite(...)` call. | Ported Laravel for Rust's `laravel-vite-rust` crate as `Vite` in this package. |
| `Cron` takes the union of the day-of-month and day-of-week fields only when neither starts with `*`, so `0 12 */2 * MON` needs both; cron, cronexpr and Laravel for Rust take the union whenever neither field is exactly `*`. | workaround | `cron("0 12 */2 * MON")` runs on even days and on Mondays. | `schedule.cee` reads such an expression as two `Cron`s, one per day field, and takes the union. |
| `Cron` has no `L`, `W` or `#` (last day, nearest weekday, nth weekday). | workaround | `lastDayOfMonth("15:00")` (`0 15 L * *`), and `cron(...)` with `W` or `#`. | `L` alone in the day-of-month field is read as `28-31` and the last day checked here; `W` and `#` are refused. |
| `Cron.parse` takes `@hourly`, `@daily` and the other aliases, which Laravel for Rust refuses. | papercut | | `Task.cron` takes exactly five fields, and a field that starts with `@` is refused. |
| The civil-time helpers `Cron` uses (`civil`, `offsetAt`) are private, and `Cron` can't show its fields again. | papercut | `schedule:list`'s dates, and reading a task's time window on the task's clock. | Written again in `schedule.cee`; a task keeps its five fields as text. |
| `Zone` is UTC, the system's zone or a fixed offset: no named zones (`America/New_York`). | workaround | Laravel's `timezone('America/New_York')` (Laravel for Rust reads every task in UTC). | `Task.timezone(Zone.Fixed(10800))`; see the time zone database below. |
| An error reply (`exchange.respondError`) starts from empty headers, so what a handler or middleware set is lost. | workaround | Cookies, the session's included, on a failed request. | Settled for route handlers: their failures are answered with the error page, through `SaveWebRequest`, which adds the cookies. A failure in middleware still gets httpserver's reply. |
| A method that a path has no route for gets httpserver's own `405`, with an empty body and an `Allow` that lists `OPTIONS`; there is no hook to answer it otherwise. | workaround | Laravel for Rust renders the `405` as an error page, with `Allow: GET,HEAD,POST`. | Not settled: the one answer of `differential/posts/compare.py` that differs. |
| It names its types `Router` and `Health`, which are also Laravel's names. | papercut | | Selective imports (`import httpserver.App;`). |
| A request's body can be read from the `Exchange` once, and a middleware can't hand what it read on to the handler. | workaround | `PreventRequestForgery` reads `_token` from a form or JSON body, and the handler reads the same input. | `RequestInput.load(request, exchange)` reads the body once and keeps it in the request; a `web` handler reads its form or JSON body with it, not from the exchange. |
| Route groups have no per-route middleware exclusion. | workaround | `.without_middleware::<PreventRequestForgery>()` on one route. | Not offered; `PreventRequestForgery.create().except([...])` excludes paths. |
| `httpserver_ws`'s `Hub` groups can't leave one member out of a message, can't keep data for each member, and can't list a group's members. | workaround | Reverb's channels: an event published "to others" skips the sender's socket, a presence channel keeps each member's `user_info` and lists who is subscribed, and a client event goes to the other subscribers. | The Reverb server keeps its own channels and subscribers (`src/reverb_channel.cee`) and queues to each connection's `WebSocketSender`; the `Hub` holds only the open connections, to close them with `1001` on shutdown. |
| A connection whose queue is full can't be closed from outside its task: `trySend` refuses the `Close` as it refuses a message. | workaround | Laravel for Rust's Reverb closes a connection that falls a whole outbox behind, so one slow browser can't hold messages for the others. | A message for a full queue (1,024 messages) is dropped for that connection only, and the connection stays open; the keep-alive still closes one that stops answering. |

## CeeSafe.Web (CeeSafe/CeeSafe.Web)

| Gap | Kind | Laravel needs it for | Here |
|---|---|---|---|
| The README says "M0 ... nothing is usable yet", but httpserver is built on these packages and serves HTTP/1.1 and HTTP/2. | docs | | |
| A response's head has a fixed 4,096 bytes for its fields (`web_http1/src/serve.cee`). | workaround | `SESSION_DRIVER=cookie`, where one cookie may take 4,096 bytes by itself; several cookies in one reply. | A cookie that doesn't fit is reported and not sent; in debug and in tests, one that browsers would refuse is an error. A cookie session has a little less room than in Laravel for Rust. |
| `web_ws`'s `WebSocketOptions.allowedOrigins` matches an `Origin` exactly: no `*` for any origin and no patterns. | workaround | Reverb's `allowed_origins`, `["*"]` by default, with host patterns such as `*.example.com`, and its refusal as a Pusher error (`4009`) rather than a failed handshake. | The handler adds the request's own `Origin` to the options, so the upgrade goes through, and checks the application's patterns after it, answering with the Pusher error and a Close. |
| `RawLink.readSome` says it is cancel-safe, but not that a cancelled read has to come back as `HandlerError.Io(NetError.Cancelled)`: a link that reports it as another error ends the session when a receive under `Async.timeout` runs out. | docs | A test browser that waits a while for a message that shouldn't come, then reads the next one. | The tests' link passes the transport's `NetError` on as `HandlerError.Io(e)`. |
| `web_ws` has no client handshake: `open` starts a session over a link whose handshake is done. | papercut | The Reverb tests' browsers. | The tests write the upgrade request and read the `101` answer a byte at a time, so no frame after it is lost, then `open(link, Role.Client, ..)`. |

## json (CeeSafe/CeeSafeLibs)

| Gap | Kind | Laravel needs it for | Here |
|---|---|---|---|
| No literal for a JSON value (`json!`). An object of one key is four lines and two error checks. | workaround | Every `assert_json(json!({...}))` in Laravel's tests, and many handlers. | Built by hand with `JsonValue.object()` and `insert`. The generator could turn a JSON literal into this code. |
| `ToJson` and `FromJson` have no impls for `StringView`, `Vector<T>` or optionals, and another package can't add them (N0267, and no blanket impls). | papercut | `cache::put("name", "Taylor", ttl)`, `cache::put("users", vec![...], ttl)` and `cache::get::<Option<User>>`, which go through serde. | A text goes in as a `String`, a list as a type with impls of its own, and a null as `JsonValue.Null`. |
| No derive for `ToJson` and `FromJson` (no macros, above), so each type's JSON is written by hand: a struct of two fields takes about twenty lines. | workaround | `#[derive(Queueable)]`: every job's data goes into its payload through serde. | Each job implements both by hand, with `Decode.field` and `JsonWriter`. A generator could write them, as `laravel-gen` writes models. |

## bcrypt (CeeSafe/CeeSafeLibs)

Checked against b4bd46d, with Laravel for Rust's `bcrypt` crate 0.19.3: the same hashes for the same salts.

| Gap | Kind | Laravel needs it for | Here |
|---|---|---|---|
| `Bcrypt.hash` writes only `$2b$`, with no choice of version. | papercut | Laravel stores `$2y$`, and `needsRehash` is true for any other version. | `Hasher.make` replaces the prefix; the versions hash passwords of up to 72 bytes alike. |
| `Bcrypt.verify` ignores the unused low bits of the salt's and the digest's last characters, so 16 spellings of a salt and 4 of a digest match; the Rust crate refuses all but one. | papercut | Accepting the same hashes as Laravel for Rust. | `Hasher.check` refuses them first. |

## sqlite (CeeSafe/sqlite)

Checked against e13adbf.

| Gap | Kind | Laravel needs it for | Here |
|---|---|---|---|
| A pragma table-valued function takes one argument: `pragma_table_xinfo(?, ?)` is "too many arguments on pragma_table_xinfo", so there is no schema argument. | workaround | `Schema::columns`, `has_column` and SQLite's column drops, which pass the table and its schema. | One argument, the table, read in the main schema. A table in an attached schema isn't inspected right. |
| The API is blocking only: no async connection. | workaround | Every query from an async handler, migration or command. | Each call runs in `Async.blocking`. |
| `:memory:` is a private database for each connection, as in SQLite, and there is no pool to keep one connection open. | workaround | `sqlite::memory:` in tests, which Laravel for Rust's pool shares across queries. | Each `DatabaseManager.connection` opens a new connection, so a `:memory:` database lasts as long as one connection; the tests use a file in a temporary directory. |

## PostgresClient (CeeSafe/PostgresClient)

Checked against 20306f9.

| Gap | Kind | Laravel needs it for | Here |
|---|---|---|---|
| Its `ceesafe.toml` names `sha256` and `encoding` by paths beside its checkout (`../../CeeSafeLibs/...`), which a git dependency can't follow (N0322, ADR 0152). | workaround | Depending on it by git, as the brief asked. | `[patch]` entries take both from CeeSafeLibs at json's commit, in `laravel`'s and the skeleton's manifests. |
| A failed `PgConnection.connect` keeps only an error kind ("the server reported an error", "socket error"), not the server's message or SQLSTATE; `lastError()` needs a connection. | blocker | `migrate` creating a missing database: Laravel for Rust tells "database does not exist" (3D000) apart from other failures. Also every connection error message. | `migrate` doesn't create a missing database; the error says only the kind, the connection's name and the driver. |
| It takes ceetls at 9e2f618, and httpclient takes it at 972652b; a build has one ceetls (N0326). | workaround | Mail through Resend (httpclient) in an application that also uses PostgreSQL. | `[patch]` entries take `ceetls` and `ceetls_tls` at 972652b in `laravel`'s and the skeleton's manifests, and the tests pass with it. |

## RedisClient (CeeSafe/RedisClient)

Checked against 864eace.

| Gap | Kind | Laravel needs it for | Here |
|---|---|---|---|
| No Redis Cluster: `MOVED` and `ASK` come back as `Server(Redirect)` errors, not followed. No Sentinel. | blocker | `ConnectionConfig::cluster([...])`, a Redis connection to a cluster's nodes, which the cache, sessions and queue can use. | Each connection is one server's URL. The queue's keys keep Laravel for Rust's hash tags (`queues:{name}`), so they would sit on one node. |

## MySqlClient (CeeSafe/MySqlClient)

Checked against e1f5e8d.

| Gap | Kind | Laravel needs it for | Here |
|---|---|---|---|
| MariaDB's `client_ed25519` and `parsec` authentication plugins aren't supported (ceetls signs Ed25519 only from a 32-byte seed). | blocker | Connecting as a MariaDB account that uses them. | Not worked around: such a connection fails. Accounts need `mysql_native_password` or `caching_sha2_password`. |
| A column's binary flag is set for numbers, dates and aggregates as well as for binary strings (the server sends the `binary` character set for all of them), and the client hands it on as `isBinary`. | papercut | Reading `sum(...)` (a DECIMAL) as text and a `varbinary` as bytes. | `db.cee` reads a column as bytes only when its type is a string, BLOB or geometry type and the flag is set. |

## AwsClient (CeeSafe/AwsClient)

Checked against 799ebad.

| Gap | Kind | Laravel needs it for | Here |
|---|---|---|---|
| `AwsConfig.fromEnvironment` and `fromFiles` read the process's environment (`AWS_REGION`, `AWS_ENDPOINT_URL_*`, `AWS_PROFILE`) and the shared config and credentials files themselves, with no way to give them another source of settings. An application's `.env`, or a test's settings, can't take their place, and a test can't keep the machine's own keys out. | workaround | The `s3` disk, the `sqs` connection and the `ses` mailer, which Laravel for Rust configures from `.env` through the AWS SDK's loader. | `awsConfigFor` (`src/aws.cee`) builds each configuration with `AwsConfig.create` from the application's `Env`: the region (else `us-east-1`), `AWS_ENDPOINT_URL_SQS`, `AWS_ENDPOINT_URL_SESV2` or the disk's endpoint, and the keys in `AWS_ACCESS_KEY_ID`, `AWS_SECRET_ACCESS_KEY` and `AWS_SESSION_TOKEN`. Without keys a driver fails before it connects. Profiles aren't read. |
| No credentials from EC2's instance metadata, ECS's container endpoint, web identity tokens (EKS), SSO, `credential_process` or profiles that assume a role; the repo says so. | blocker | Running on AWS with a role instead of keys, as the AWS SDK's default chain allows. | Not worked around: the drivers need keys in the environment. |
| A client belongs to the thread that made it, and `TlsConfig` (ceetls_web) can't be copied, so a driver that serves every thread can't keep a client or its TLS settings. `connect` reads the system's trusted certificates again for each `https` client. | workaround | Every S3, SQS and SES operation, from any worker thread. | Each operation makes its client with `connect`, which reads the certificates off the task's thread. A client per thread, or a `TlsConfig` that can be shared, would remove it. |
| `getObject` returns the whole body (up to httpclient's 1 GiB), and `putObject` and `uploadPart` take one; there are no streamed bodies. | workaround | Laravel for Rust's `read_stream` and `write_stream`, and serving a large object without holding it. | Reads are limited to 8 MiB unless given a limit (`getWithLimit`), writes over 8 MiB go in 8 MiB parts, and a file response reads its range in one piece. |

## httpclient (CeeSafe/httpclient)

Checked against a2d76ff.

| Gap | Kind | Laravel needs it for | Here |
|---|---|---|---|
| `Client.withTls` takes ceetls_web's `TlsConfig`, which httpclient doesn't hand on with `public import`, so a user names ceetls_web itself, at the revision httpclient uses. | papercut | The `resend` mailer over HTTPS. | `laravel` depends on ceetls_web at 972652b, the revision httpclient already brings in. |

## Libraries that don't exist yet

Each is a blocker for the Laravel feature named.

| Missing | Laravel feature |
|---|---|
| **Done:** CeeSafe/MySqlClient (e1f5e8d). MySQL client | `db` with MySQL and MariaDB |
| Database connection pool | `DB_MAX_CONNECTIONS`, read hosts and sticky writes: each `DatabaseManager.connection` opens a connection of its own, and the settings are kept but unused. MySqlClient has a pool of its own (`MySqlPool`), unused here so that the three drivers keep one model until a pool serves them all. |
| **Done:** CeeSafe/RedisClient (864eace). Redis client | cache, queues and sessions on Redis (each Redis connection here is a `RedisPool`); broadcasting on Redis isn't ported. |
| **Done:** CeeSafe/AwsClient (799ebad). S3 client | `storage` on S3 |
| **Done:** CeeSafe/AwsClient (799ebad). SQS client | queues on SQS |
| **Done:** CeeSafe/AwsClient (799ebad). SES client (the AWS SDK, with SigV4 signing) | mail through SES |
| Template engine | views and mail templates, and the built-in mail layout and components (`laravel::mail.message`, `MAIL_LOGO_URL`), which need `{% extends %}`, `{% import %}` and `{% if %}`. This package has a small step for the root view (`{{ }}` holes, `~`, calls, comments); MiniJinja's statements (`{% if %}`, `{% for %}`), filters and inheritance aren't there. |
| Server-side rendering for Inertia | `INERTIA_SSR` (needs a Node process to render React) |
| **Done:** `regex` in CeeSafeLibs (ADR 0369). Regex | validation rules (`regex`), routing constraints |
| Time zone database | `Carbon`-style dates in a zone, the scheduler's zones |
| Command-line parser | `artisan`-style commands (`serve`, `migrate`, `make:*`) |
| Validation | `validate!` and form requests. This package has its own `Rules` (`src/validation.cee`), with Laravel's common rules and messages; a library would hold the rest (dates, files, IDNA for `email`, a WHATWG URL parser for `url`). |
| Fake data | model factories. `src/faker.cee` has its own generator and short lists of names, words and places, where Laravel for Rust uses the crate `fake`; a CeeSafeLibs package could hold them. |
| Pluralizer | `Str::plural`, table names from model names |
| IDNA (UTS 46) | email addresses with international domains: `Address` encodes a domain beyond ASCII with Punycode itself, folding only ASCII letters to lower case, without UTS 46's mapping and checks. |

## Environment

| Gap | Kind | Here |
|---|---|---|
| There is no MySQL server here, only MariaDB 10.11.14. | papercut | The live tests ran on MariaDB, started as the `mysql` user under `/tmp` on 127.0.0.1, with LARAVEL_TEST_MYSQL_URL (a `mysql://` URL is read as `mariadb://` when the server says it is MariaDB). MySQL's own statements (`as excluded` upserts, `drop check`, `for share`, `char(36)` UUIDs) are checked as compiled SQL against Laravel for Rust's tests, not run. |
| PostgreSQL won't run as root, and the environment runs as root. | papercut | The throwaway PostgreSQL 16 for the tests ran as the existing `postgres` user (`runuser -u postgres`), in a temporary directory on port 54329. |
| The installer at ceesafe.github.io couldn't be reached from the cloud environment this was built in. | papercut | ceesafec was taken from the GitHub release assets instead, and its SHA-256 checked against `SHA256SUMS`. |
