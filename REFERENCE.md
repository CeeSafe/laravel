# Reference

What the `laravel` package has, feature by feature, and where it differs from Laravel for Rust 0.3.0. The
[README](README.md) is the introduction, and [CEESAFE_GAPS.md](CEESAFE_GAPS.md) lists the CeeSafe gaps behind many of the
differences.

- [What's here](#whats-here)
- [Not yet, or different](#not-yet-or-different)

## What's here

- `Application.configure().withRouting(...).create()`, as in Laravel for Rust.
- `Router` (`get`, `post`, `put`, `patch`, `delete`) and `Routing` (`web`, `api`, `health`). A route's handler
  is a struct with an `impl Handler<AppState>`, or an async function: `Route.of(welcome)` for a named `async fn`
  or an `async (ctx, request, exchange) => …` literal, and `Route.owning(Box.create(async move (ctx, request,
  exchange) => …))?` for a closure that keeps what it captures (`RouteError.OutOfMemory` when it can't be boxed).
  Web routes of either kind have the session and encrypted cookies.
- `Application.run()`: `serve [--port N]`, on 127.0.0.1:8000 by default.
- `app.get(path)` and `TestResponse`, with `assertOk`, `assertStatus`, `assertNotFound`, `assertSee`,
  `assertHeader`, `assertJson` (Laravel's "contains" match) and `assertExactJson`; `app.getWith(path, headers)`;
  and Inertia's `assertInertia(component)` and `assertInertiaProps(props)`.
- `Inertia.render(ctx, request, exchange, "Welcome", props)`, `route.inertia("/about", "About")` and
  `.withInertia(middleware)` for shared props: Inertia's protocol 3, the HTML document and the JSON page, and the
  409 that tells an outdated client to reload.
- Inertia's props (the `inertia-laravel-rust` crate's `Props` and `Prop`): `Inertia.renderProps(ctx, request,
  exchange, "Users", props)` with a `PageProps` of values and `Prop`s, `Prop.lazy(f)` (a named `async fn` or a
  literal that gets the `AppState`) and `Prop.owning(Box.create(async move (app) => …))`, and the modifiers
  `optional`, `deferred` and `group`, `always`, `rescue` (`rescuedProps`), `merge`, `deepMerge`, `prepend`,
  `appendAt`, `prependAt` and `matchOn`, `once`, `onceAs`, `until` and `fresh`/`freshIf`, `live(channel, event)` and
  `throttle`; `Prop.scroll(page, ScrollMetadata.pages(..))` for infinite scroll; `Prop.nested(props)` and dot keys
  (`auth.user.name`); partial reloads by `X-Inertia-Partial-Component` with `X-Inertia-Partial-Data` or
  `-Except`, `X-Inertia-Reset`, `X-Inertia-Except-Once-Props` and the infinite scroll's merge intent; and the page's
  `mergeProps`, `prependProps`, `deepMergeProps`, `matchPropsOn`, `deferredProps`, `rescuedProps`, `scrollProps`,
  `onceProps` and `liveProps`. Sibling callbacks run at once, as tasks of the request. `InertiaMiddleware.shareProps` shares props that aren't plain values. A stale
  client is sent its `409` before any prop runs, and an error page leaves out a shared prop that fails.
- `Vite`: the tags for entry points from the build manifest (or from the dev server while `public/hot` exists),
  the React refresh preamble, and the manifest hash as Inertia's asset version. Laravel for Rust's
  `laravel-vite-rust`.
- `Schedule`: `.withSchedule((schedule) => { schedule.command("inspire").hourly(); })`, Laravel for Rust's
  frequencies (`everyMinute` to `yearlyOn`, `weekdays`, `mondays`, `cron(...)`, the sub-minute `everySecond` to
  `everyThirtySeconds`), `between`, `unlessBetween`, `environments`, `when`, `skip`, `name`, `args`,
  `sendOutputTo`, `schedule.call(f)` for a function, and for an async one `schedule.callAsync(f)` (a named
  `async fn` or a literal) or `schedule.callOwning(Box.create(async move (app, out) => …))` (a closure that keeps
  what it captures; one that can't be boxed fails `create` with `RouteError.OutOfMemory`), which write to a
  `TaskOutput`; `schedule.job(borrow job)` with `onQueue` and `onConnection` (a queued job, dispatched afresh from
  its JSON on each run), `schedule.exec(program)` with `args` and `schedule.shell(line)` (run in the base path, their
  output discarded unless `sendOutputTo` keeps it); `withoutOverlapping`, `withoutOverlappingFor(seconds)` and
  `onOneServer` through the cache store's locks (`schedule.useCache(store)` picks the store); `before`, `after`,
  `onSuccess` and `onFailure` hooks with a `TaskResult`; the `ScheduledTaskStarting`, `ScheduledTaskFinished`,
  `ScheduledTaskSkipped` and `ScheduledTaskFailed` events; the `schedule:list [--json]` (with the held overlap
  locks), `schedule:run`, `schedule:work`, `schedule:clear-cache` and `schedule:interrupt` commands;
  `app.travelTo(timestamp("..."))` to test them at a given time.
- The `database` section of the configuration (`DatabaseConfig`: `DB_CONNECTION`, `DATABASE_URL`,
  `DB_MAX_CONNECTIONS`, `DB_TIME_PRECISION`, `DB_READ_HOSTS`, `DB_WRITE_URL`, `DB_STICKY`), `.withDatabase(f)` for
  an application's own connections, and `app.database()`, a `DatabaseManager` that opens a `Connection` by name:
  SQLite through the `sqlite` package (`sqlite://database/database.sqlite?mode=rwc`, `sqlite::memory:`),
  PostgreSQL through `PostgresClient` (`postgres://...`), and MySQL and MariaDB through `MySqlClient` (`mysql://...`
  and `mariadb://...`, set to UTC). A connection runs `statement`, `select`, `scalar` and `unprepared` with `?`
  parameters, and transactions.
- Connections are pooled, a pool for each name: `DB_MAX_CONNECTIONS` at most (10), and `ConnectionConfig`'s
  `acquireTimeout` (30 seconds), `idleTimeout` (10 minutes) and `maxLifetime` (30 minutes). `close()`, or going out of
  scope, gives a connection back; one with a transaction left open is closed instead, which rolls it back. The
  configuration's `initialize` SQL runs once on each new connection. One that sat idle for a minute is checked before it
  is used again. A statement that PostgreSQL refuses because its table changed since the connection prepared it is sent
  once more, but not in a transaction. `DatabaseManager.disconnect(name)` closes a pool, as before its database is dropped.
- Reads can go to replicas. `DB_READ_HOSTS=replica-1,replica-2:5433` names them: an address takes the rest from
  `DATABASE_URL`, and a whole URL is used as it is. `DB_WRITE_URL` names the write server when it isn't `DATABASE_URL`'s.
  Each server has its own pool, and a connection opens to one only when a statement needs it.
  - In a request, a command or a job, reads go to one replica, chosen at random. When it can't be reached the next is
    tried, and never the write server. Elsewhere, reads use the write server.
  - Writes, transactions and locking reads use the write server. So do reads after a write in the same request, command or
    job, unless `DB_STICKY=false`. An update or delete by the query builder that changed no row isn't a write.
  - `useWriteConnection()` on a query or a model query reads from the write server, for a read that must be current;
    `db.useWriteConnection()` does it for a connection and `db.useWriteConnectionWhenReading(true)` for the rest of the
    request. `db.hasModifiedRecords()` and `db.setRecordModificationState(..)` read and set whether there was a write.
  - `db.select` with your own SQL looks at its words, and sends what doesn't plainly read to the write server. It can't see
    that a function writes (`select nextval('orders')`): use `db.useWriteConnection()` first.
  - The `PreventStaleDatabaseReads` route middleware does the same for a session's next requests, for 2 seconds after a
    write, or `PreventStaleDatabaseReads.within(Span.seconds(5))`.
  - Migrations, sessions, the queue, workflows and the `database` cache always use the write server. What they write on
    the application's own connection counts as a write of the request too.
- `Schema` (`create`, `alter`, `drop`, `dropIfExists`, `rename`, `hasTable`, `hasColumn`, `hasColumns`,
  `columnNames`) and `Blueprint`, with Laravel's column types, modifiers, indexes, foreign keys and checks,
  compiled to the SQL Laravel for Rust's SQLite, PostgreSQL and MySQL grammars write. On MySQL and MariaDB a column
  also takes `charset`, `after`, `first` and `invisible`, and a table `engine`, `charset` and `collation`; MariaDB
  has vector columns and indexes (11.7 or later). `SchemaChange.toSql(driver)` shows it without a database.
- Migrations: the `Migration` interface (`name`, `up`, `down`), `.withMigrations((migrations) => { ... })`, the
  `migrations` table and its batches, and the `migrate`, `migrate:status`, `migrate:fresh`, `migrate:rollback
  [--step=N]`, `migrate:reset` and `migrate:refresh` commands (`--database=`, and `--force` in production), and
  `make:migration create_posts_table` (`--create=`, `--table=`), which writes
  `src/database/migrations/<time>_create_posts_table.cee` with a `CreatePostsTable` struct that creates, changes or
  does nothing to the table its name or option gives, for the application's `migrations` to add. Each
  migration runs in a transaction that records it, on SQLite with foreign key checks off and checked before it
  commits.
- Schema dumps: `schema:dump` (`--database=`, `--path=`, `--without-migration-data`, and `--prune`, which deletes
  the migration files) writes `database/schema/<connection>-schema.sql` with the database's own client, which has
  to be installed: `sqlite3`, `pg_dump` or `mysqldump`. `migrate` and `migrate:fresh` load it into a database that
  no migration has run on, then run the pending migrations; `--schema-path=` names another dump and `--schema-only`
  stops after the load. `migrate:status` counts the migrations the dump squashed. `.withSchema((dumps) => {
  dumps.add("postgres", embedText("../database/schema/postgres-schema.sql")); })` compiles a dump into the program.
- The query builder: `DB.table("users").filter(col("votes").gt(100)).orderBy(col("created_at").desc()).limit(10)`,
  run with `get`, `first`, `find`, `sole`, `value`, `pluck`, `exists`, `count`, `min`, `max`, `sum`, `avg`, `insert`,
  `insertAll`, `insertGetId`, `insertOrIgnore`, `insertUsing`, `upsert`, `update`, `updateOrInsert`, `increment`,
  `decrement` and `delete`, each taking the connection. Joins, subqueries, unions, locks, JSON paths
  (`col("options->theme")`) and `raw("total * ").value(2)` compile to the SQL Laravel for Rust writes;
  `query.toSql(driver)` shows it. On MySQL and MariaDB, `upsert` is `on duplicate key update`, `insertOrIgnore` is
  `insert ignore`, `sharedLock` is `lock in share mode` (or `for share`), and `insertGetId` reads the insert's ID. CeeSafe has no operator overloading, so conditions combine with `and`, `or` and
  `negate`, and arithmetic is `plus`, `minus`, `times`, `dividedBy` and `remainder`. `truncate` empties a table
  and resets its counter (`truncate .. restart identity cascade` on PostgreSQL, `delete from` and `sqlite_sequence`
  on SQLite) and refuses a query that chooses rows.
- Full-text search and vectors in the query builder. `TextSearch.of(["title", "body"][..], "rust -java")` is a
  condition for `filter` and an ordering for `orderBy` (the most relevant first; `copied()` gives the second one),
  with `websearch()` and `phrase()` on PostgreSQL, `boolean()` and `expanded()` on MySQL, `language("simple")` for
  PostgreSQL's configuration, `relevance()` for the score and `condition()` to join it with others. It fails on
  SQLite. `Expr.vector(embedding)` is a value for a vector column, `col("embedding").cosineDistance(embedding)` the
  distance to filter, order (null vectors last) or select by, and `similarTo("embedding", embedding, 0.5)` keeps the
  similar rows, most similar first: on PostgreSQL with pgvector and MariaDB 11.7 or later. A vector read from a row
  is `value.embedding()`, a `Vector<f32>` or null.
- A query a page at a time: `chunk(100)` (by limit and offset, in the query's order), `chunkById(100, "id")` and
  `lazyById` (each page after the last key of the one before, so the loop may change the rows), and `cursor()`,
  each a value whose `await pages.next(mut db)` reads the next page or row, and the same on `User.query()` for
  models with their relations loaded (`chunkByIdDesc`, `lazyByIdDesc`). Pagination: `paginate`, `simplePaginate`
  and `cursorPaginate` take the number a page holds and `PageRequest.fromRequest(request)` (or `PageRequest.parsed`
  and `at`; `page`, `cursor` and `pageName` change what it asks for), and give a `Paginator`, `SimplePaginator` or
  `CursorPaginator` whose JSON is Laravel for Rust's, with `data`, the page numbers and URLs, and `links`
  (`onEachSide`, `withQueryString`, `appends`, `withPath`). Cursors are URL-safe base64 of the ordered columns'
  values, which may be select aliases. A query's items are `Row`s; a model query's, its models.
- Transactions: `await db.transaction<T>(async (tx) => { ...; return Ok(value); })` commits when the work returns
  `Ok` and rolls back on an error, and is a savepoint inside another (`transactionLevel()`);
  `transactionWithAttempts(3, ..)` runs it again when the database cancels it for a deadlock, a serialization
  failure or a lock (`isRetryable`: SQLite's busy, MySQL's 1020, 1205 and 1213, PostgreSQL's `40P01` and `40001`),
  once inside another transaction. `await db.afterCommit(SendReceipt { orderId: id })` runs a value's `impl
  AfterCommit` once the outermost transaction commits (or now outside one), as `await
  db.afterCommitOwning(Box.create(async move (db) => ..))` runs an owning async closure (Laravel for Rust's
  `db::after_commit(async move { .. })`); a rollback drops it, a released savepoint hands it up, and a failure after
  the commit is `isAfterCommitError`.
- Models' columns: a struct with `impl Model for User { @effects() fn table() -> StringView => "users"; }`, for
  which `laravel-gen` writes `User.columns()`, `User.fromRow(rows, row)`, `user.values()` and its JSON. A field is an
  `i32`, `i64`, `u64`, `f64`, `bool`, `String`, `UnixTime`, `PasswordHash` or `RememberToken`, or one of them with
  `?`; `emailVerifiedAt` holds `email_verified_at`. The two secret types are never in the JSON, nor are the columns
  that the model's `hidden()` names. `defaults()` names the columns that the database fills in. A field of another
  type is a cast: `JsonCast<Preferences>` keeps a value's JSON in the column (Laravel for Rust's `db::Json<T>`), and a
  type of the application's own with `impl ColumnValue` and `impl JsonColumn`, such as an enum stored as its name,
  is a custom cast (`#[derive(Enum)]`). A model whose JSON holds each column that isn't optional also gets `impl
  FromJson`, which reads that JSON back.
- Hooks and events: `impl ModelHooks for Post` in the model's file, with `creating` (which changes the draft's
  columns with `set`), `updating` (with the model and its `ModelChanges`) and `deleting`, each given the connection;
  an error stops the write. After a create, an update that changed something, or a delete, the connection's
  application dispatches `ModelCreated<Post>`, `ModelUpdated<Post>` (with `changes`: `has`, `old`, `new`, `all`) or
  `ModelDeleted<Post>`, inside a transaction once it commits and not after a rollback; `db.withoutEvents()` mutes
  them while the hooks still run. As in Laravel for Rust, `insert`, `upsert`, `updateValues` and writes through a
  query run neither.
- Finding and writing models, with the functions that `laravel-gen` writes on each: `User.find(mut db, 1)`,
  `findOrFail`, `findMany`, `firstWhere`, `all`, `create`, `insert`, `upsert`, `firstOrCreate`, `updateOrCreate` and
  `destroy`; `user.update(mut db, User.row().name("Taylor"))`, `updateValues`, `increment`, `decrement`, `delete`,
  `fresh`, `refresh`, `replicate` and `isSame`; and `User.query()`, the query builder's clauses with rows that are
  models. `User.row()` stands in for Laravel for Rust's `create!`, `row!` and `update!`: a function for each column.
  `User.draft(name, email, password)` starts one with each column a create must set, so that a create made from it
  can't lack one (`create!`'s check as it compiles; a model with hooks has none, as a hook may set them). An update
  writes only the columns that changed. Writes set `created_at` and `updated_at`. `destroy` deletes each model it
  finds, with its hook and event.
- Relationships (Laravel for Rust's `#[has_many]`, `#[has_one]`, `#[belongs_to]` and `#[belongs_to_many]`): a field
  `posts: HasMany<Post>`, `profile: HasOne<Profile>`, `author: BelongsTo<User>` or `roles: BelongsToMany<Role>`,
  with the options a `relations()` text gives (`"posts(foreign_key = author_id), roles(table = role_user, pivot =
  level, timestamps)"`; also `local_key`, `owner_key`, `foreign_join_key`, `related_join_key`, `through =
  environments.deployments` for a has-one or has-many through, and `morph`, `morphed_by` and `morph_name` for
  polymorphic ones). The keys default as Laravel's do. `laravel-gen` writes `User.postsRelation()`, the relation, and
  `user.postsQuery()`, a lazy `ModelQuery<Post>` of the user's posts. `User.query().with(User.postsRelation())`
  loads them into each user, a nested load is `User.postsRelation().with(Post.commentsRelation())`, and a relation
  takes `filter`, `orderBy`, `latest`, `limit` (applied to each parent) and `offset`; `withWhere`, `withRequired`
  (Laravel for Rust's required relations: parents without rows are left out) and `withRequiredWhere` too. A loaded
  field has `all()`, `at(i)`, `length()`, `get()` and `tryGet()` (one model), and a many-to-many's `joinRow(i)`
  reads the join table's columns (`read<String>("level")`). Reading a relation that isn't loaded panics, as
  Laravel for Rust's does. `has`, `hasWhere`, `doesntHave` and `doesntHaveWhere` filter parents by related rows,
  and `User.postsRelation().count()`, `countWhere(..)` and `exists()` are conditions and order keys of their own.
  `withCount`, `withCountWhere`, `withExists`, `withSum`, `withMax`, `withMin` and `withAvg` fill the field's
  `count()`, `exists()`, `sum()`, `max()`, `min()` and `avg()`, and the JSON has `posts_count` and the like beside
  the loaded rows. `user.load(db, relation)`, `loadMissing` and `loadCount`, and `ModelList.load`, `loadWhere`,
  `loadMissing`, `loadCount`, `loadExists` and `loadAggregate` load into models a program has. Writes go through
  the relation: `User.postsRelation().create(db, borrow user, Post.row()..)`, `createMany`, `save`,
  `Post.authorRelation().associate(db, mut post, borrow user)` and `dissociate`, and for a many-to-many
  `attach`, `attachWith` (join row values), `detach`, `detachAll`, `sync` (a `SyncChanges`), `attachMissing`,
  `toggle` and `updateJoinRow`. A query a program builds can be copied with `copied()`.
- Join rows of a type (Laravel for Rust's `#[join_row]` and `BelongsToMany<Role, Membership>`): a struct of the join
  table's columns with an `impl Pivot` that names the table, and a field `roles: BelongsToManyWith<Role,
  Membership>`. `user.roles.joinRow(0)?.level` reads one, `user.rolesJoined()` is a query that returns each role with
  its join row (`get`, `first`, `find`, `paginate` and `simplePaginate` of `Joined<Role, Membership>`), and
  `Membership.row().level("owner")` gives the values of `attachWith`, `syncWith`, `toggleWith` and `updateJoinRow`.
  `attachEach`, `syncEach` and `toggleEach` take `JoinLinks`, with values for each key. Attaching without a column
  that isn't optional is an error before anything is written, unless `defaults()` names it. A `created_at` or
  `updated_at` in the struct is set as the join rows are written.
- A relation's own condition (Laravel for Rust's `filter` option): `"publishedPosts(filter = Post.published)"`, where
  `Post.published()` is a function that returns a `Condition`. It holds wherever the relation is used: loading,
  counting, `has`, a route's nested binding, the row that `latest_of_many` picks, and each relation of a through one.
  Creating through the relation, or attaching, sets the columns that the condition says are equal to a value, and
  `detach`, `sync`, `toggle` and `updateJoinRow` leave the join rows it doesn't hold alone. In a program,
  `relation.scopedTo(condition)` does the same.
- One of many (Laravel for Rust's `latest_of_many`, `oldest_of_many` and `of_many`): a `HasOne` field, through
  another model or polymorphic too, that holds the row with the largest or smallest key, or value of a column:
  `"latestOrder(latest_of_many), firstOrder(oldest_of_many = placed_at), largestOrder(of_many = price max)"`. Ties go
  to the larger or smaller key, a row whose column is null is never picked, and a condition on the relation applies to
  the row it picked. `relation.latestOfMany("placed_at")` and `oldestOfMany(..)` do the same to a has-one relation in
  a program.
- A relation to one of several models (Laravel for Rust's `#[morph_to]` and `#[morph]`): an enum with a model in each
  case and `impl Morph for Commentable {}`, and a field `commentable: MorphTo<Commentable>` beside the columns
  `commentableType: String` and `commentableId: i64`, both optional or neither. `with(Comment.commentableRelation())`
  loads each type with one query, `.with(Post.userRelation())` on it loads one type's own relations, and
  `.query<Post>(..)` adds clauses to one type's rows; `comment.commentable.get()` is the enum, to `match` on. `has`
  and `doesntHave` take the relation or its part for one type, `of<Post>()`, which `hasWhere`, `existsWhere`, and a
  factory's `forModel` and `forFactory` take too, and `refersTo(borrow post)` is the condition for one model.
  `Comment.row().commentable(borrow post)`, `associate` and `dissociate` write both columns.
  `comment.commentableQuery().first(mut db)` reads the model, and `MorphQuery<Commentable>.to(name, key)` the one that
  a form names. The model's JSON has no tag for its type.
- Password hashing, with CeeSafeLibs' `bcrypt`: `User.row().password("secret")` hashes the password when the row is
  written, and `passwordHash(hash)` takes one that is hashed already. `app.hasher()` has `make`, `check` and
  `needsRehash`, with `BCRYPT_ROUNDS` rounds (12 by default). The hashes are Laravel's `$2y$`, and those of Laravel
  for Rust and PHP verify. The one difference from Laravel for Rust found: it accepts a cost written `+4`.
- Encryption: `app.encrypter()?` has `encryptString` and `decryptString`, with AES-256-CBC, or the cipher that
  `APP_CIPHER` names, and Laravel's payloads: PHP Laravel and Laravel for Rust read them with the same `APP_KEY`.
  Decrypting tries the keys of `APP_PREVIOUS_KEYS` too. `encryptCookie` and `decryptCookie` bind a value to its
  cookie's name, as Laravel's cookies are. `key:generate` sets `APP_KEY` in `.env`.
- Cookies: in a web route's handler, `CookieJar.current()` reads the request's cookies and sets the reply's
  (`jar.set(Cookie.create("theme", "dark").forever())`, `jar.forget("theme")`). They are encrypted, except those
  named in `withPlainCookies`. API routes send and read theirs as they are.
- Sessions: every web route has `Session.current()`, with `get`, `put`, `pull`, `forget`, `flash`, `old`, `regenerate`,
  `invalidate` and the rest of Laravel's. `SESSION_DRIVER` is `cookie`, `file`, `database`, `redis` or `memory`, or a store of the
  application's own (`withSessionStore`). Laravel for Rust reads the same cookies and `sessions` rows, and the other way
  round. Web routes need `APP_KEY`; without it they answer 500.
- CSRF protection on the web routes, Laravel for Rust's `PreventRequestForgery`: a `POST`, `PUT`, `PATCH` or `DELETE`
  passes when the browser sends `Sec-Fetch-Site: same-origin`, or carries the session's token in a `_token` field,
  an `X-CSRF-TOKEN` header or the `X-XSRF-TOKEN` header that Inertia and Axios send from the `XSRF-TOKEN` cookie,
  which every web response sets. Otherwise it gets a `403` with `X-CSRF-Error: token-mismatch`.
  `.withRequestForgery(PreventRequestForgery.create().except(["webhooks/*"]))` changes it, with `allowSameSite()`
  and `originOnly()` too. Views have `csrf_token()` and `csrf_field()`. The test client's requests send
  `Sec-Fetch-Site: same-origin` unless a test gives another.
- Logging in, Laravel for Rust's session guard: a model with `impl Authenticatable` (`authId`, `authPassword`,
  `authRememberToken`, and `loginField`, `email` by default) logs in through `Auth<User>.current(ctx.state())?`, with
  `attempt(email, password, remember)`, `validate`, `login(user, remember)`, `user()`, `id()`, `check()`,
  `logout()`, `checkPassword` and `updatePassword`. The session keeps the user's ID and a fingerprint of their
  password hash under `_auth.web`, and "remember me" is the `remember_web` cookie, as Laravel for Rust's, so the two
  read each other's. A changed password logs the user's other sessions and remember cookies out; logging out gives
  them a new remember token. A hash with too few rounds is replaced when they log in.
- Request guards, Laravel for Rust's `RequestGuard` and `Authenticate::via`: a struct with an `impl RequestGuard`
  (`name`, and `async authenticate(state, request)`, the ID of the user the request authenticates as, or null)
  protects a route as `route.middleware(Authenticate.via(ApiKeys {})).get(..)`. `.or(DeviceKeys {})` tries
  another guard when the ones before find nobody, `.orSession()` falls back to the session guard (a `500` on a
  route without a session), and `.optional()` lets a guest through, without reading the session. `Auth<User>` then
  gives the guard's user, on `api` routes too, while `login` and `logout` still need a session.
  `TokenGuard<User>.create()` is PHP Laravel's `token` guard: a bearer token, or `?api_token=`, that a user has in
  the `api_token` column (`inColumn(..)` names another); `bearerToken(request)` reads the header. In a test,
  `await app.actingAs(borrow user).get("/api/me")` makes a request as that user, which request guards leave in
  place (Laravel for Rust's `acting_as`).
- Route middleware, Laravel for Rust's `Middleware`: a struct with an `impl RouteMiddleware` (`name` and `async
  handle`, which answers `Flow.Continue` or `Flow.Responded`), on one route, `route.middleware(m).get(..)`, or a
  group, `RouteGroup.create().middleware(m)`, the groups' first, after the `web` group's session and CSRF
  protection. `route:list --json` lists them. `withAuth<User>()` registers the session guard the authentication
  middleware check (`.with_auth(|auth| auth.session::<Users<User>>())`). `Authenticate` sends a guest to the route
  named `login` (Laravel for Rust's `#[auth::page(login)]`), remembering a `GET`'s page, or answers `401`
  "Unauthenticated." to a client that expects JSON or without that route; `Redirect.intended(state, "home",
  params)` returns there after logging in. `RedirectIfAuthenticated` sends a logged-in user to the route named
  `home`, else `/`. `RequireVerifiedEmail` sends an unverified user to `verification.notice`, or answers `403`.
  `Url.signedRoute(state, name, params)` and `temporarySignedRoute(.., expires)` sign a route's URL with `APP_KEY`
  (Laravel for Rust's `signed_route`), `Url.hasValidSignature(state, request)` checks one against the request's
  scheme and host with the current and previous keys, and `ValidateSignature` lets only those through.
- Email verification and password resets, Laravel for Rust's `EmailVerification` and `Passwords`: a user type with
  `impl MustVerifyEmail` (`emailForVerification`, and `hasVerifiedEmail` from `Authenticatable`) gets
  `EmailVerification<User>.url(state, user)`, an hour's signed link to the route named `verification.verify`
  (`/verify-email/{id}/{hash}`, the SHA-1 of the address), `sendLink`, which queues `VerificationEmail`, and
  `verify(ctx, request)`, which checks the logged-in user's link, sets `email_verified_at` and dispatches
  `EmailVerified`. With `impl CanResetPassword`, `Passwords<User>.sendResetLink(state, email)` queues
  `ResetPasswordEmail`, a link to the route named `password.reset` (`/reset-password/{token}?email=..`) whose token
  is kept in the default cache store for an hour as a keyed hash; an unknown address, or a second request within a
  minute, sends nothing. `validate(state, email, token)` and `reset(state, email, token, password)` (once, then
  the other sessions are logged out, `PasswordReset`) check it, and `Passwords<User>.invalid()` is "This password
  reset token is invalid." on `email`.
- Gates and policies, Laravel for Rust's `Access` and `#[policy]`: `Access.allow()`, `deny(message)`,
  `denyWithStatus(code)`, `denyAsNotFound()` and `Access.of(bool)`; `await access.authorize(ctx, request,
  exchange)?` answers a denial with its error page. A policy is a struct with an `impl Policy<User>` (`before`,
  which may allow or deny every ability first) whose abilities are its methods: `Gate.check(borrow policy, borrow
  user, "update", (p, u) => p.update(u, borrow post))` denies a guest without running the ability, and
  `Gate.checkGuest(.., decide, guest)` has a second closure that decides for a guest. An ability that asks the
  database is async: `await Gate.checkAsync(borrow policy, borrow user, "update", async (p, u) => await p.update(u,
  borrow post, app))?`, and `checkGuestAsync`, which return the query's error.
- Validation, Laravel for Rust's `Rules` and `Rule`: `Rules.create().field("email", Rule.create().required().email()
  .maxLength(255)).label("email", "email address")`, then `rules.validate(input.all())`, or
  `rules.validateInput(borrow input)` to see the uploaded files. The rules are `required`, `nullable`, `sometimes`,
  `filled`, `present`, `missing`, `prohibited`, `bail`, `string`, `integer`, `numeric`, `boolean`, `accepted`,
  `declined`, `minLength`, `maxLength`, `minValue`, `maxValue`, `between`, `gt`/`gte`/`lt`/`lte` (another field's
  number), `decimal`/`decimalBetween`, `multipleOf("0.05")`, `email`, `url`/`urlWith(schemes)`,
  `confirmed`, `same`, `different`, `oneOf`, `notOneOf`, `startsWith`, `endsWith`, `doesntStartWith`,
  `doesntEndWith`, `alpha`, `alphaNum`, `alphaDash`, `ascii`, `lowercase`, `uppercase`, `digits`, `digitsBetween`,
  `minDigits`, `maxDigits`, `base64`, `uuid`/`uuidVersion(n)`, `ulid`, `ip`, `ipv4`, `ipv6`, `macAddress`, `hexColor`,
  `json`, `regex` and `notRegex` (through CeeSafeLibs' `regex`); the date rules `date` (`YYYY-MM-DD`), `datetime` (RFC 3339),
  `dateFormat(["%d/%m/%Y"][..])?` (`strftime`'s directives, matched exactly), `timezone` (the names of the tz database's release 2026f), `after`,
  `afterOrEqual`, `before`, `beforeOrEqual`, `dateEquals` (against another field) and `afterToday`,
  `todayOrAfter`, `beforeToday`, `todayOrBefore` (in UTC, on the clock `rules.at(now)` gives); the conditional
  rules `requiredIf`, `requiredUnless`, `prohibitedIf`, `prohibitedUnless`, `acceptedIf`, `declinedIf` (with a
  `RuleValue`: `text`, `integer`, `Boolean`, `Null`, `anyOf`), `requiredIfAccepted`, `requiredIfDeclined`,
  `prohibitedIfAccepted`, `prohibitedIfDeclined`, `requiredWith`, `requiredWithAll`, `requiredWithout`,
  `requiredWithoutAll`, `prohibits`, and `presentIf`, `presentUnless`, `presentWith`, `presentWithAll` and their
  `missing…` kin; the list rules `array`, `list`, `minItems`, `maxItems`, `distinct`,
  `contains`, `doesntContain`, `allowedKeys` and `requiredKeys`, and `rules.each("tags", rule)` for each item
  (`tags.*`, with `:index` and `:position`, and `itemLabel("tags", "tag")`); `nested<Address>("address")` and
  `eachNested<LineItem>("items")` check an object, or each in a list, with another form request's rules, which name
  fields of that object alone; `password(PasswordRule.min(12).letters().mixedCase().numbers()
  .symbols())`, with a message for each requirement missed; `currentPassword`, the logged-in
  user's; `custom(Slug {})`, a rule of the application's own, a struct with an `impl
  ValidationRule`, or `customAsync(OpenAccount {})` for an `impl AsyncValidationRule`, which may wait for a query and
  gets the `AppState`;
  the file rules `file`, `image`, `mimes`, `extensions`,
  `minKilobytes` and `maxKilobytes`, on the request's uploads (`photos[]` too); and the database rules `unique` and
  `exists`, or `database(DatabaseRule.unique("users", "email").ignore(Value.Integer(id)).filter(..))`, which
  `await rules.validateIn(mut db, borrow input)` runs through the query builder. `.message("Please enter your
  :attribute.")` after a rule replaces its message. Each has Laravel's messages and its handling of missing, blank
  and null values, checked against Laravel for Rust's fixtures; a field may be a dotted path into nested input,
  lists included (`items.0.name`). A failure is
  an `InvalidInput` (a handler makes one itself too, `InvalidInput.create().with("email", "…")?`), whose
  `respond(request, exchange, borrow input)` answers as Laravel for Rust does: `422` with `{"message", "errors"}` to
  a client that expects JSON; on a web route, a redirect back (the same-origin `Referer`, else the session's
  previous URL) with the messages flashed as `errors` and the input as old input, without passwords: the
  `password`, `password_confirmation` and `current_password` fields, those with a `password` rule and their
  confirmations, and the dotted paths `withDontFlash(["ssn", "card.cvc"])` names (Laravel for Rust's
  `errors.dont_flash`); on an `api` route, JSON. Views have `error("email")`, `error("email", "login")` for a form
  named with `forForm`, and `old("email")`; Inertia pages get the messages as the `errors` prop.
  `Auth<User>.failedLogin()` is the failed login's message on the login field.
- Typed form requests, Laravel for Rust's `#[derive(Validate)]` and `Valid<T>`: a struct in `src/requests/` with an
  `impl FormRequest` (its `rules()`, and `authorize`, which answers `403` when it says no), for which `laravel-gen`
  writes `impl FormInput` (`fromInput`), reading each field from the input member of its name in snake case. A field
  is a `String`, `i64`, `i32`, `u64`, `f64`, `bool`, `Date` (`YYYY-MM-DD`), `UnixTime` (RFC 3339) or `Uuid`, with `?` or in a `Vector`, or another form request of the file, the
  same ways. `let post = await
  Valid<StorePost>.load(ctx.state(), request, exchange)? ?? { return Ok(); };` checks the request's input and
  reads it, running the database rules on the default connection; invalid input is answered as `InvalidInput`
  answers, and the handler gets null. `let search = await Query<Search>.load(ctx.state(), request)?;` reads the query
  string alone: a filter that is blank or invalid is left out, and a required one that is missing or invalid is a
  `400`. `laravel-gen` also writes `types()`, with which `Valid` refuses a value of another type than its field's:
  "The rank field is invalid.", or the message of `Rule.create().invalid("Enter a whole :attribute.")`, on an `each`
  rule for the items.
- Redirects, Laravel for Rust's `Redirect`: `await Redirect.to("/users/2").withQuery("tab", "comments")
  .withFragment("reply").withText("status", "Saved!").send(exchange)`, with `back(request)` (the `Referer` only when
  it is this site's, else the session's previous URL, else `/`), `with(key, json)`, `withErrors`, `withInput`,
  `header`, `status(303)` and `permanent()`. Redirect routes fill in their destinations: `route.redirect("/docs/
  {*page}", "/manual/{*page}")` and `route.permanentRedirect(..)`, with `{name}`, a last `{name?}` and `{*rest}`, a
  destination's query and fragment, `{{` for a brace, and wildcard destinations kept on the site. A destination
  that names a parameter its route hasn't fails when the application is created.
- Named routes: `route.name("users.show").get("/users/{user}", ShowUser {})?` and groups,
  `route.group(RouteGroup.prefix("/admin").name("admin."), (admin) => { .. })?`, whose URI prefix and name prefix
  go before their routes'. `Url.route(ctx.state(), "users.show", RouteParams.of("1"))` is the route's absolute URL
  (the request's scheme and host, else `APP_URL`), Laravel for Rust's `url::route`: values by name or by place,
  each percent-encoded for its segment, `{*rest}` keeping its slashes, trailing `{name?}` left out, and the named
  values the route has no parameter for in the query string. A missing value, a value left over or an unknown name
  is a `UrlError`. `Url.routePath` gives the path alone and `Url.hasRoute` checks a name. `Redirect.route(state,
  name, params)` is Laravel for Rust's `Redirect::route`, a `500` when the URL can't be built, and a view's
  `route("users.show", "1")` its template function. Two routes with one name are refused when the application is
  created (`RouteError.Conflict`). `route:list` shows the names, and `--name` filters by them. Laravel for Rust
  finds a route by its handler's path; a handler here has no path, so a route has a name instead, as in PHP
  Laravel.
- Route model binding: `let post = await RouteModel.find<Post>(ctx, "post")?;` finds the model that `{post}` names
  by its route key (`id`, or what `impl Model`'s `routeKey()` says, Laravel for Rust's `route_key`), or by the column
  the route names, `/blog/{post:slug}`. No row, or a key that can't be one, is `BindingError.NotFound`, whose
  `httpError()` is a `404`; httpserver's own kinds (`{id:int}`) stay as they are. A nested parameter is scoped to
  its parent through a relation, as `/users/{user}/posts/{post:slug}` is in Laravel for Rust:
  `RouteModel.findIn(ctx, borrow user, User.postsRelation(), "post")` finds only the user's post, and
  `RouteModel.findOwned(ctx, borrow user, Post.userRelation(), "post")` uses a belongs-to relation instead.
- Fallback routes, Laravel for Rust's `route.fallback(handler)`: the `GET` and `HEAD` requests under the group's
  prefix (`/api` for the `api` routes) that no route or file under `public/` answers, the longest prefix first, a
  later fallback for the same prefix replacing an earlier one, in its group (a `web` fallback has the session).
  `Abort.status(404)` is a handler that answers with an error page, `laravel::abort(404)`. A path whose routes take
  other methods gets a `405` with their methods in `Allow` (alphabetical, JSON for an `api` route), and an
  `OPTIONS` request a `200` with that `Allow`. Another method on a path no route has is a `404`, without the
  fallback, so a form posted to a missing page isn't refused for its CSRF token. `route:list` lists the fallbacks.
- Error pages, as Laravel for Rust's error handler renders them: a route's handler that fails with
  `HandlerError.Status(..)` or `Internal`, and a path that no route or file under `public/` matches, gets
  `{"message": "Not Found"}` when the client wants JSON or the route is an `api` one, else a page: the Inertia
  middleware's `errorPage()` component (with an `error` prop holding `status` and `message`), else the view
  `resources/views/errors/404.html`, then `errors/4xx.html` or `5xx.html` (with `status` and `message`), else the
  built-in page. A page shows the status's reason, a `403` its message; a `5xx` says "Server Error". A handler
  answers with its own message through `ErrorPage.send(ctx, request, exchange, status, message, false)`.
- The head's metadata, Laravel for Rust's `laravel::head`: titles, descriptions, canonical links, robots, Open Graph
  and Twitter tags, icons, feeds, hints and JSON-LD. `.withHead((head, config) => {
  head.defaults(Head.create().canonical().ogSiteName(config.app.name.view())); })` sets every page's,
  `route.withHead(Head.create().title("Contact")).inertia("/contact", "Contact")?` and
  `RouteGroup.prefix("/admin").withHead(..)` a route's, and in a handler
  `Head.merge(Head.create().title("Hello").ogImage(OgImage.of("/images/hello.jpg").alt("Hello")))` the page's own,
  before the page is rendered. `impl HeadSource for Post` makes `Head.mergeFrom(borrow post)` work. A higher layer
  replaces the tags it sets too, and its images all of the defaults'. A title gets ` · ` and the application's name, or
  follows `titleTemplate("%s | News")`; `exactTitle` doesn't. The Open Graph tags take what they lack from the title and
  description, and the Twitter tags from those.
  - A view shows it with `{{ head() }}`, Inertia's root view with `{{ inertia_head }}`. An Inertia visit gets it as the
    prop `head`, which the client applies with `serverHead: true`; `head.inertiaProp("_head")` renames it, and a page or
    shared prop of that name fails the page. `Head.render(app)` is for HTML that isn't a view.
  - `canonical()` is the page's URL without its query, `canonicalWithQuery(["page"][..])` keeps some of it, and
    `Head.create().paginated(borrow posts)?` adds the previous and next pages.
  - `head.errors(..)` and `head.error(404, ..)` give the error pages theirs, over the route's and the request's.
  - `schema(borrow ProductSchema.create().name("Shoes"))` adds structured data; there are `ArticleSchema`,
    `BlogPostingSchema`, `ProductSchema`, `OfferSchema`, `BrandSchema`, `OrganizationSchema`, `PersonSchema`,
    `WebPageSchema`, `WebSiteSchema`, `BreadcrumbsSchema` and `FaqSchema`, `Thing.of("Recipe")` for any other type, and
    the interface `HeadSchema` for the application's own. An empty value in one fails the page in debug mode; otherwise
    the schema is left out with a warning.
  - In tests, `let head = page.assertHead()?;` then `head.title(..)`, `meta(name, content)`, `link(rel, href)`,
    `schema("Product")`, `has(key)` and `missing(key)`.
- What the Inertia middleware does to every `web` response, as Laravel for Rust's does: `Vary: X-Inertia`, and
  `303 See Other` in place of a `302` after Inertia's client sends a `PUT`, `PATCH` or `DELETE`. An Inertia error
  page's title is the status's reason before the name, "Not Found · Laravel". `Inertia.prop(borrow post)` and
  `Inertia.propList(posts.view())` make props of models, as `props! { post }` does.
- `Url.to(request, "/posts/1")`, Laravel for Rust's `url::to`, with the request's scheme and host: redirect to it
  for `redirect!(posts::show, &post)`. `ctx.state().database()` gives a handler the database connections, Laravel
  for Rust's `db::default_connection()`.
- `RequestInput.load(request, exchange)`: the request's form, JSON or multipart body, read once and kept, with
  `get`, `text`, `has`, `all` and `bytes`. A form's names with brackets are lists and objects, as in PHP and Laravel
  for Rust: `tags[]=a&tags[]=b` is `{"tags": ["a", "b"]}` and `address[city]=Paris` `{"address": {"city":
  "Paris"}}`. `RequestInput.of(values)` and `withFile(file)` make one in a test. CSRF protection may read a form or JSON body first, so a web route's handler
  reads it this way, not from the exchange.
- Uploads, Laravel for Rust's `UploadedFile`: a multipart form's files are `input.file("avatar")` (`hasFile`,
  `files()`), with `clientName` (after the last `/` or `\`), `clientExtension`, `clientContentType`, `contentType`
  and `extension` detected from the first bytes (PNG, JPEG, GIF, WebP, AVIF, ICO, PDF, ZIP, gzip, MP3, WAV, MP4,
  WebM), `size`, `path` and `await file.bytes()`. Each file is written to a temporary file as it arrives, never held
  in memory whole, and removed at the end of the request (`clone()` keeps one longer). `await file.store(borrow disk, "avatars")` and `disk.putFile("avatars", borrow file)`
  store it under 40 random letters and digits with the detected extension, `storeAs` and `putFileAs` under a name
  of the caller's; each gives the path. `UploadedFile.fake(field, name, bytes)` makes one for a test. An S3
  disk gets a large upload in 8 MiB parts, one in memory at a time. A form may hold `SERVER_MAX_FILE_UPLOADS` (20)
  files and `SERVER_MAX_INPUT_VARS` (1000) fields; more is a `413`. A form that isn't well formed is a `400`. A file
  input left empty sends no file.
- Body limits, Laravel for Rust's `LimitUploads` and `LimitBody`: a multipart form may hold 16 MB and any other body,
  or a form's text fields together, 2 MB. `route.middleware(LimitUploads.megabytes(500)).post("/videos", ..)` and
  `LimitBody.megabytes(10)` set a route's, on a `RouteGroup` a group's, and `.withUploadLimit(..)` and
  `.withBodyLimit(..)` every route's; the closest to the route holds. A larger body is a `413` before CSRF protection,
  middleware and the handler when its `Content-Length` says so, else once it is read past the limit. `none()` is for a
  route that reads its body from the exchange itself: CSRF protection then takes the token from the headers only.
  It reads a form's `_token` before the first file, so a refused request writes no file.
- Factories: a model's file with `impl UserFactory { public fn definition(fake: borrow mut Faker) -> UserRow … }` gets
  `User.factory()` from `laravel-gen`, with `state`, `with(User.row().name("Taylor"))` for Laravel for Rust's
  `create!(User::factory() { .. })`, `count(3)`, `sequence`, `create` and `insert`. `Post.factory().forModel(
  Post.authorRelation(), borrow user)` and `forFactory(Post.authorRelation(), User.factory())` give the rows a
  parent (Laravel for Rust's `for_`), and `User.factory().has(User.postsRelation(), Post.factory().count(3))` makes
  children (`has`), in one transaction. The application's own states,
  such as the skeleton's `unverified`, are functions beside the definition. `Faker` has names, addresses, words,
  numbers, times and more, `fake.unique()` gives values that don't repeat, and `db.seedFaker(42)` makes them the same
  every time. Users that factories make with the same password share its hash. The generator belongs to the connection.
- Seeders: a struct with `impl Seeder`, registered with `.withSeeders((seeders) => { seeders.addDefault(DatabaseSeeder
  {}); })`. `db:seed`, `db:seed <name>`, and `--seed` and `--seeder=` on `migrate`, `migrate:fresh` and
  `migrate:refresh` run one in a transaction; `await Seeders.call(db, AdminsSeeder {})` runs another from it, once a run.
- `View`: views in Jinja's syntax through CeeSafeLibs' `jinja`, as Laravel for Rust renders them with MiniJinja:
  `{{ }}` with filters and tests, `{% if %}`, `{% for %}`, `{% set %}`, macros and `call`, `{% extends %}` and
  blocks, `include` and `import`, with HTML escaping, printing undefined data an error (`SemiStrict`). Views find each
  other by name (`layouts.app` is `resources/views/layouts/app.html`), and `laravel::mail.message`,
  `laravel::mail.layout`, `laravel::mail.components`, `laravel::auth.verify-email` and
  `laravel::auth.reset-password` are the framework's own, which a copy under `resources/views/vendor/laravel`
  replaces. `View.renderView(base, name, data, functions, out, escape)` renders a view by name; the root view and
  the error views have the helpers `vite(..)`, `vite_react_refresh()`, `url(path)`, `route(name, ..)`,
  `csrf_token()`, `csrf_field()`, `session(key)`, `error(field, form=..)` and `old(field, default)`, and the globals
  `app_name` and `app_url`. An application's own functions and filters are a `ViewFunctions` that adds them to the
  environment (`env.addFunction("shout", Box.create(Shout {})?)`), as `ViewConfig::minijinja` adds them.
- Inertia's server-side rendering: with `INERTIA_SSR=true` a first visit's page is posted to the renderer, a Node.js
  server that runs beside the application, and its head and body go into the root view. The renderer is Vite's dev
  server while its hot file exists, else `INERTIA_SSR_URL` (`http://127.0.0.1:13714`) once `bootstrap/ssr/app.js` is
  built. When it doesn't answer within five seconds, or fails, the browser renders the page and the failure is logged.
- Files under `public/` for any GET no route matches.
- Events: an event is any struct, and a listener a struct with `impl EventListener<OrderPlaced>`, registered with
  `.withEvents((events) => { events.listen<OrderPlaced, SendReceipt>(SendReceipt {}); })`. `await
  ctx.state().dispatch(OrderPlaced { id: 7 })` runs its listeners in the order they were registered, each reading
  the one event, and stops at the first that fails, whose error is the dispatch's (`e.httpError()` for a handler).
  A listener dispatches others through `app`, a command with `Async.run(app.dispatch(...))`. `app.fakeEvents()`
  records events instead while it lives, with `only<E>()`, `except<E>()`, `dispatched<E, T>(read)` and Laravel for
  Rust's assertions and messages (`assertDispatched`, `assertDispatchedWhere`, `assertDispatchedTimes`,
  `assertNotDispatched`, `assertNotDispatchedWhere`, `assertNothingDispatched`); fakes nest. `event:list
  [--event=] [--json]` lists the listeners, with whether each runs at dispatch and is queued.
  `await ctx.state().dispatchIn(tx, OrderShipped { id: 7 })` inside `db.transaction(async (tx) => ..)` dispatches
  within the transaction, as Laravel for Rust's `dispatch` does inside one: listeners registered with
  `events.listenAtDispatch<E, L>(..)` (`#[listener(at_dispatch)]`), and every listener of an event marked
  `events.atDispatch<E>()` (`#[event(at_dispatch)]`), run at once, inside it; the broadcast and the other listeners
  wait until the outermost transaction commits (a released savepoint hands them up), a rollback drops them, and an
  event fake records the event at the commit. An `atDispatch` event is broadcast during the dispatch too, but the jobs
  of its queued broadcast and queued listeners wait. Models' events do the same. Queued listeners, Laravel for Rust's
  `#[listener(queued)]`: a type with `impl QueuedListener<OrderPlaced>` (`name`, `options`, `connection`, `delay`,
  `shouldQueue`, `handle`, `failed`, functions of the type), registered with
  `events.listenQueued<OrderPlaced, SendReceipt>()`, which also registers its job, `Queued<OrderPlaced,
  SendReceipt>`, holding the event as JSON (the event needs `ToJson` and `FromJson`); on the `sync` connection it
  runs during the dispatch and its error fails the dispatch, inside a transaction (`dispatchIn`) the job waits for
  the commit, even when the event is marked `atDispatch`, and
  a queue fake records it.
- Background work: `await ctx.state().dispatchBackground(OrderPlaced { id: 7 })?`, Laravel for Rust's
  `dispatch_background`, answers without waiting for the event's broadcast and listeners, and `dispatchBackgroundIn(tx,
  event)` starts them once the transaction commits. `serve` runs the work beside the requests, 16 at a time, each in an
  isolated task, so one that panics ends alone; failures are logged. On Ctrl+C or `SIGTERM` the server stops taking
  connections, lets requests finish for `SERVER_SHUTDOWN_TIMEOUT`, then gives the background work as long again before
  it cancels it. `Mail.to(user).sendBackground(mailable, app)` sends in the same way, and the server exports due spans
  every 100 ms. A command or a worker has the work run on a second thread, and once it ends the program waits for the
  work, for `SERVER_SHUTDOWN_TIMEOUT` at most. In a test, or a program that doesn't call `Application.run`, the work
  runs before the call returns.
- Ticks, Laravel for Rust's `with_ticks`: `.withTicks((ticks) => { ticks.every(Span.seconds(10),
  flushViewCounts).name("flush-view-counts").jitter(Span.seconds(2)).runOnShutdown().when((host, app) =>
  host.isServer()); })` repeats an `async fn(borrow AppState) -> Result<void, AppError>` in each `serve` and
  `queue:work` process; `everyOwning` takes a closure that owns what it captures. The interval counts from the end of the
  last run, so runs of one tick never overlap. `immediately()` runs it at the start too, `jitter` varies each wait, and
  `when` is asked before each run. Each run has a context and a `tick` span of its own; an error or a panic is reported,
  and the next run goes on as usual. A process that stops waits for the runs in progress and the background work, then
  runs the `runOnShutdown` ticks together, all within `SERVER_SHUTDOWN_TIMEOUT`. `ctx.state().host()` is the `Host`:
  `Server`, `Worker` with its connection and queues, or `Command` for a command whose `withTicks()` is true. The
  scheduler and other commands run no ticks. In a test `await app.tick("flush-view-counts")` runs one once, without asking
  its `when`, and returns its error. An empty or repeated name, an interval of zero or a jitter not below the interval
  stops the application from running.
- Redis: the `redis` section of the configuration (`REDIS_URL`, else PHP Laravel's `REDIS_HOST`, `REDIS_PORT`,
  `REDIS_USERNAME` and `REDIS_PASSWORD`; `REDIS_DB` for the `default` connection and `REDIS_CACHE_DB` for `cache`),
  and `ctx.state().redis()`, Laravel for Rust's `RedisManager`: each named connection is a pool of the `redis`
  package's (CeeSafe/RedisClient) connections to one server or cluster, opened when a command first needs one
  (`var lease = await app.redis().acquire("default")?;`). Failures read as Laravel for Rust's ("Redis connection
  `cache` failed: ...").
- Redis clusters: `config.redis.addConnection("cache", RedisConnectionConfig.cluster(["redis://10.0.0.1:6379"][..])?)?`
  connects to a cluster through any of its nodes, as Laravel for Rust's `ConnectionConfig::cluster` does, for the
  cache, sessions, the queue and the application's own commands. It has only database 0 and no subscriptions. A
  queue's keys share a node, so a worker of several queues with `blockFor` can't wait on them all: Redis answers
  `CROSSSLOT`. `RedisConnectionConfig.sentinel("mymaster", urls)` asks Sentinels for the server instead, which
  Laravel for Rust can't. Both are tested against real servers of Redis 7.2.5.
- Redis Pub / Sub: `await app.redis().publish("default", "orders", borrow shipped)?` publishes a `String` or a
  number as it is and any other `ToJson` value as JSON, `publishText` a text, and each gives how many subscribers
  received it. `subscribe(name, channels)` and `psubscribe(name, patterns)` open a connection of their own and give
  a `RedisSubscription`: `await messages.next()` is the next `PublishedMessage` (`channel()`, `pattern()`, `body()`,
  `text()`, `json<T>()`), and dropping it closes the connection. A subscription that loses its connection
  reconnects and subscribes again for up to 30 seconds, and then ends (`next` gives null, and `ended()` is true);
  messages published meanwhile are lost, as Redis keeps none. A `next` under an `Async.timeout` that runs out gives
  null too, and the subscription stays open. It is a value with `next`, not Laravel for Rust's `Stream`, and the
  connection's loss is noticed in `next`, not between calls.
- The cache: the `cache` section of the configuration (`CACHE_STORE`, `CACHE_PREFIX`, else the app's name and
  `_cache_`, and the `database` store's `DB_CACHE_CONNECTION`, `DB_CACHE_TABLE`, `DB_CACHE_LOCK_CONNECTION` and
  `DB_CACHE_LOCK_TABLE`), with Laravel for Rust's stores: `memory` (the default), `database`, `discard`, `redis` and
  `failover`. `ctx.state().cache()` is the default store's `Repository`, `cacheStore(name)` another's; values are
  kept as JSON (`ToJson`, `FromJson`) with `get`, `has`, `many`, `pull`, `put`, `putMany`, `add`, `increment`,
  `decrement`, `incrementOrAdd`, `forget`, `touch`, `remember`, `flush` and `prune`, and lifetimes are `Span`s
  (`Span.minutes(10)`) on the application's clock, so `travelTo` moves them. Locks: `cache.lock(name, ttl)` with
  `acquire`, `get(callback)`, `block(wait)` (a timeout answers `423`), `blockGet`, `release`, `forceRelease`,
  `refresh`, `isLocked`, `isOwned` and `restoreLock(name, owner)`. The `database` store uses the skeleton's `cache`
  and `cache_locks` tables, rounds expirations up to the connection's precision and prunes expired rows once an
  hour between the servers sharing them. The `redis` store keeps values on the `cache` connection
  (`REDIS_CACHE_CONNECTION`) and locks on `default` (`REDIS_CACHE_LOCK_CONNECTION`), each expiring by Redis's clock,
  with Laravel for Rust's Lua scripts for counters, compare-and-swap and lock releases. `.withCacheStore(name, store)` adds a store of the application's own (an
  `impl CacheStore` needs `get`, `put`, `add`, `increment`, `forget` and `flush`; the rest have defaults).
  `cache:clear [store]` and `cache:prune [store]`. `remember` and a lock's `get` take callbacks that may be async and
  capture what they use (`async () => Ok(await countUsers(mut db)?)`), as they run before the call returns;
  `rememberForever` and `forever` keep a value for ten years, as Laravel's database store does; `flexible(key,
  fresh, stale, compute)` serves a stale value while it refreshes it (stale-while-revalidate), and
  `flexibleOwning(app, key, fresh, stale, Box.create(async move (app) => ..))` leaves the refresh to a background
  task, so that no request waits for it; `cache.memo()`
  remembers what it reads, misses too, for the rest of the request, and a write through any repository, or a flush,
  forgets it. The `failover` store (`database`, then `memory`, by default) sends each operation to the first of its
  stores that works, skips one that failed for ten seconds, logs `The cache failed over to its next store` on
  `laravel::cache` when one starts failing, returns the last error when all fail, keeps its locks in its first
  store, and stops the application when it names a store that isn't defined, names none or fails over to itself.
- Rate limiting: `ctx.state().rateLimiter()` with `attempt(key, Limit.perMinute(60))`, `check`, `hit` and `clear`,
  Laravel for Rust's generic cell rate algorithm on the default cache store: attempts come back one at a time, and
  a refused one says how long to wait (`TooManyAttempts.retryAfter()`; `respond(ctx, request, exchange)` answers
  `429` with `Retry-After`, `X-RateLimit-Limit`, `X-RateLimit-Remaining` and `X-RateLimit-Reset`, and
  `httpError()` is the bare `429`).
- The `Throttle` route middleware, Laravel for Rust's `Throttle`: `route.middleware(Throttle.perMinute(60))
  .post("/messages", ..)`, with `perSecond`, `perHour`, `perDay`, `per(max, span)`, `create(limit)` and
  `.and(Limit.perDay(100))` for several limits (a request one refuses doesn't count toward the others). It counts
  each user by their type and ID (the session guard's user, a request guard's, whose type is the guard's name, or
  a test's `actingAs`) and each guest by IP address; `.bucket("uploads")` gives equal throttles counts of their
  own (a bucket keeps the share of its limit used when the limit changes), `.by("team:42")` counts by a key of the
  application's own, and `.global()` counts every client together. A response a handler gives has
  `X-RateLimit-Limit` and `X-RateLimit-Remaining` from the throttle with the fewest requests left (a group's and a
  route's); a refused request gets the `429` above, JSON on an API route. A middleware of the application's own
  chooses a throttle for each request and runs its `handle`, as Laravel for Rust's middleware functions do. In
  tests, `app.fromIp("10.0.0.1").get(..)` makes a request from another address (Laravel for Rust's `with_ip`);
  other test requests come from `127.0.0.1`.
- The queue: the `queue` section of the configuration (`QUEUE_CONNECTION`, the `database` connection's
  `DB_QUEUE_CONNECTION`, `DB_QUEUE_TABLE` and `DB_QUEUE`, `DB_QUEUE_FAILED_CONNECTION` and `DB_QUEUE_FAILED_TABLE`),
  with Laravel for Rust's connections: `database` (the default), `sync`, `discard`, `redis` (`REDIS_QUEUE_CONNECTION`,
  `REDIS_QUEUE`) and `sqs`. A job is a
  struct with `impl Job` (its `name()`, `handle(attempt, app)`, and optionally `options(options)` for
  `onQueue`, `tries`, `backoff`, `timeout` and `retryFor`, and `failed(error, attempt, app)`), and `ToJson` and
  `FromJson` for its data; `.withJobs((jobs) => { jobs.register<ProcessPodcast>(); })` registers it, as `#[job]`
  does. `await Queue.dispatch(job).onConnection("database").onQueue("podcasts").delay(Span.minutes(5)).send(app)`
  sends one and returns its ID (a UUIDv7), `app.dispatchJob(job)` with the defaults, and `Queue.dispatchSync` runs
  one now. `sync` runs a job at once and returns its failure after running its `failed` hook; `database` keeps it
  in the skeleton's `jobs` table; `redis` keeps each queue in a list, two sorted sets and two hashes under the
  queue's hash tag, changed only by Laravel for Rust's Lua scripts; `sqs` (`SQS_PREFIX`, `SQS_QUEUE`, `SQS_SUFFIX`,
  `AWS_DEFAULT_REGION`, `AWS_ENDPOINT_URL_SQS`, the AWS keys, and `SQS_OVERFLOW_ENABLED` with `SQS_OVERFLOW_STORE`)
  keeps each job in a message wrapped in Laravel for Rust's envelope: its attempt is the message's receive count, a
  release hides it, a delay over SQS's 15 minutes goes in hops, a FIFO queue (`.fifo`) keeps each message group in
  order, and a payload over 1 MiB goes into a cache store when overflow is on; in the `testing` environment every job
  goes to the default connection. An
  attempt can `release(delay)`, `delete()` or `fail(error)`, and a job refused by the rate limiter
  (`JobError.tooManyAttempts`) is released until the limit allows it. `queue:work [connection] [--queue=high,low]
  [--concurrency=1] [--sleep=3] [--max-jobs=] [--max-time=] [--stop-when-empty]` takes jobs in queue order, up to
  `--concurrency` at once, which suits jobs that mostly wait, as they share one thread. It runs each under its
  timeout while renewing its 60-second hold every 15 seconds, then retries it after its backoff while it has tries
  (or until its `retryFor` passes), else fails it for good: into `failed_jobs`, with its `failed` hook run and
  `JobFailed` dispatched. `JobProcessed` is dispatched after each attempt. A job whose worker died is taken again
  once its hold lapses; one that no longer reads, or whose name isn't registered, fails for good. `queue:failed`,
  `queue:retry {ids*|all}`, `queue:forget {id}`, `queue:flush [--hours=]`, `queue:retry-batch {ids*}`,
  `queue:prune-batches [--hours=24] [--unfinished=] [--cancelled=]`, `queue:clear [connection] [--queue=]`
  (which asks first in production), and `queue:restart`, `queue:pause` and `queue:continue`, which signal running
  workers through the default cache store. `await Queue.sizes(app, "database", "emails")` counts a queue's jobs:
  `pending`, `delayed`, `reserved`, their `total()`, and when the oldest pending one was dispatched; SQS's counts are
  estimates. `queue:monitor {queues} [--max=1000] [--json]`, which PHP's Laravel has and Laravel for Rust doesn't, shows
  them for `database:emails,default` and dispatches `QueueBusy` for each queue of `--max` jobs or more, for a listener
  to send an alert; schedule it to watch the queues. `app.fakeQueue()` records jobs instead while it lives, with `only<J>()`,
  `except<J>()`, `pushed<J>()` (each with its ID, connection, queue and delay) and Laravel for Rust's assertions and
  messages (`assertPushed`, `assertPushedWhere`, `assertPushedTimes`, `assertNotPushed`, `assertNotPushedWhere`,
  `assertNothingPushed`). `app.runJob(job)` and `TestJob<J>.of(job).attempt(2).run(app)` run one attempt in a test,
  with `assertSucceeded`, `assertReleased`, `assertReleasedAfter`, `assertDeleted` and `assertFailed`.
- Job chains: `await Queue.chain(download).then(transcribe).then(publish).catch(alert).send(app)` runs each job once
  the one before it succeeds or deletes itself, on every connection; `chainEach` and `thenEach` take a list, and
  `onConnection`, `onQueue` and `delay` (of the first job) say where and when, else each job goes to its own queue.
  The jobs to come wait in the running one's payload, as Laravel for Rust stores them. A release pauses the chain (on
  `sync`, which runs nothing again, it ends it) and a final failure stops it: its `catch` callbacks run, in order, before the job's `failed` hook, and `queue:retry` of
  the failed job resumes the chain. A callback is a struct with `impl ChainCatch` (`name()` and `catch(error, app)`)
  and JSON, registered with `jobs.callback<AlertTeam>()` in `withJobs`. A running job adds to its chain, or starts
  one, with `attempt.prependToChain(job)`, `appendToChain(job)`, `prependEachToChain` and `appendEachToChain`, which
  count only if it ends well. When the next job can't be dispatched, the finished one counts as failed, and may run
  again. In tests, a fake's `assertChained<Download>([Transcribe.name(), Publish.name()][..])` and
  `assertPushedWithoutChain<J>()`, a pushed job's `chain()` (`count()`, `nameAt(i)`, `get<J>(i)`) and `catches(names)`,
  and a test run's `chain()` and `assertChained(names)`.
- Job batches: `await Queue.batch(first).add(second).name("Import CSV").then(done).catch(failed).finally(tidy).send(app)`
  runs the jobs side by side on as many workers as take them, and returns the batch's ID; `Queue.batchEach` and
  `addEach` take a list, and `Queue.batchChain` and `addChain` a chain, whose jobs each count. The batch is counted in
  the tables `job_batches` and `job_batch_jobs` (`queue.batches` in the configuration), which the skeleton's migration
  makes, so it needs a database on every connection. When a job fails for good, the batch is cancelled and its other
  jobs are skipped, unless it has `allowFailures()`; `onConnection` and `onQueue` send every job to one place. A
  callback is a struct with `impl BatchCallback` (`name()` and those of `then`, `catch` and `finally` it is used for,
  each given the `Batch`) and JSON, registered with `jobs.batchCallback<ImportFinished>()`. `Queue.findBatch(app, id)`
  gives the `Batch` (`totalJobs`, `pendingJobs`, `failedJobs`, `processedJobs`, `progress`, `isFinished`, `isCancelled`
  and more, and its JSON), and `Queue.cancelBatch(app, id)` cancels it. A running job has `attempt.batchId()`,
  `addToBatch(job)`, `addEachToBatch`, `addChainToBatch` and `cancelBatch()`; what it adds counts only if it ends well. A
  job that releases itself on `sync`, which runs nothing again, stays pending, so its batch doesn't finish. A
  batch can be a step of a chain, which goes on once the batch finishes: `Queue.chain(download).thenBatch(batch)`,
  `Queue.chainBatch(batch).then(publish)`, and `attempt.prependBatchToChain(batch)` or `appendBatchToChain`.
  `sendIn(tx, app)` waits for a commit. `queue:retry-batch` retries a batch's failed jobs, unless it was cancelled. In
  tests, a fake records batches (`batches()`, `assertBatched(check)`, `assertBatchCount(n)`, `assertNothingBatched()`),
  `TestJob.of(job).inBatch()` runs a job in one (`addedToBatch()`, `assertBatchCancelled()`), and
  `TestCallback.of(callback).totalJobs(3).then(app)` calls a callback.
  A console command sends a job, chain or batch with `app.state()`: `Async.run(Queue.batch(first).send(app.state()))`.
- Jobs in a transaction: `await ctx.state().dispatchJobIn(tx, ProcessPodcast { id: id })` inside
  `db.transaction(async (tx) => ..)`, and `sendIn(tx, app)` in place of `send(app)` for a `Queue.dispatch(..)` or a
  `Queue.chain(..)`, make the job wait until the outermost transaction commits, on any queue connection, and a rollback
  drops it (that of a savepoint, those dispatched in it), as Laravel for Rust's `dispatch` does inside a transaction.
  A fake records the job at the commit. If it can't be queued then, or fails on `sync`, the transaction's error is an
  after-commit error (`isAfterCommitError`) and the data stays; an undefined connection fails at once. `send`,
  `dispatchJob` and `dispatchSync` never wait. Queued mail (`Mail.to(user).queue(mailable).sendIn(tx, app)`),
  background mail (`sendBackgroundIn(tx, mailable, app)`), queued notifications (`Notify.queueIn(tx, user, ..)` and
  `queueAllIn`), workflow starts (`start(workflow).sendIn(tx)`, which answers `Started.Pending` with the run's ID) and
  resumes (`resumeIn(tx, token, value)`, which answers `Resumed.Pending`), and broadcasts (`dispatchIn(tx, app)` on
  what `Broadcasting` builds; `sendNow` publishes at once all the same) wait in the same way. Mail and notifications
  are rendered and checked at the call, and their fakes record at the commit; a workflow's unique key and claimed
  tokens are checked at the commit.
- Bulk dispatches: `await Queue.bulk(first).add(second).send(app)`, or `Queue.bulkEach<NotifySubscriber>(jobs.view())`
  and `addEach` for a list, push many jobs in few requests, and return their IDs in order: 500 rows an insert in a
  database, 1,000 jobs a script on Redis, and ten messages a request to SQS. Each job keeps its own options and goes to
  its own queue, unless `onQueue` names one for all; `onConnection` names the connection. Jobs in a row for one queue go
  together, and a debounced or a unique one goes on its own. The jobs aren't tracked together, as a batch's are. When
  the connection fails partway, those before may be queued already; on `sync` each runs at once, and the first failure
  ends the dispatch. `sendIn(tx, app)` waits for the commit, and a fake records each job.
- `options.maxErrors(3)` beside `tries(25)` fails a job for good after three failed runs, whatever tries it has left:
  a release or a rate limit's refusal isn't one, so a job can wait many times and still fail soon. A run that stopped its
  worker counts. The errors are counted in the default cache store for a day, under Laravel for Rust's keys, so every
  worker must share it; when it can't be reached, an error isn't counted, with a warning. `queue:retry` starts afresh.
- Job middleware: a job's `middleware(group)` adds structs with an `impl JobMiddleware`, `group.add(MailLimit {});`, which
  wrap its `handle` on each attempt, the first outermost. Each gets `handle(attempt, next, app)`: `await next.run()` runs
  the rest of the job and returns its result, so a middleware can work before and after it, skip it, turn its error into a
  release, or `attempt.release(..)`, `delete()` or `fail(..)` the job. Returning
  `JobError.tooManyAttempts(borrow limited)` for a refusal of `app.rateLimiter()` releases the job until the limit allows
  it. Middleware run on workers, on `sync`, in `dispatchSync` and in `app.runJob`, within the job's `timeout`, and not
  around its `failed` hook. A plain `if` adds one only at times, a function that takes the `JobMiddlewareGroup` shares
  some between jobs, and a queued listener has `middleware(event, group)`.
- Debounced jobs: `options.debounceFor(Span.seconds(30))` makes each dispatch wait that long, and runs only the latest of
  those with the same `debounceId()` (by default, one ID for the type); a worker deletes the others, with the outcome
  `Debounced`, and their chains don't run. A dispatch's own `delay` takes the place of the wait, and
  `options.maxWait(Span.minutes(2))` lets a dispatch run at once when the first one waiting has waited that long. The
  latest dispatch is kept in the default cache store, under Laravel for Rust's keys, so every process must share it. A
  dispatch in a transaction replaces the others at the commit; one that can't be queued replaces none, and
  `queue:retry` doesn't make a job the latest. `sync` and `dispatchSync` run every dispatch. A queued listener is
  debounced by its `options` and `debounceId(event)`. When a job is unique too, a dispatch that its lock refuses
  replaces none.
- Unique jobs, after PHP Laravel's `ShouldBeUnique`: `options.uniqueFor(Span.hours(1))` allows one job with each
  `uniqueId()` (by default, one of the type) from its dispatch until it succeeds, deletes itself or fails for good, and
  `options.uniqueUntilProcessing(..)` until a worker starts it. A dispatch meanwhile does nothing and returns the ID of
  the job that is there. The lock is in the default cache store, which the processes that dispatch and work the job
  must share (so not `memory`, but for `sync`), and lasts the given time at most, in case the job is lost or
  `queue:clear` removes it. A chain whose first job is held off isn't dispatched, and one whose next job is held off
  ends there, with a warning in the log. A job in a batch isn't held off. `queue:retry` and `dispatchSync` take no lock, and a fake records a unique
  job once.
- Mail: the `mail` section of the configuration (`MAIL_MAILER`, `MAIL_FROM_ADDRESS`, `MAIL_FROM_NAME`,
  `MAIL_QUEUE_CONNECTION`, `MAIL_QUEUE`, `MAIL_LOGO_URL` and `RESEND_API_KEY`, as Laravel for Rust reads them), with
  its mailers: `resend` (the default), `ses`, `log` and `failover`, and custom drivers registered with
  `.withMailDriver("postmark", transport)` (an `impl MailTransport`), each mailer with settings of its own
  (`MailerKind.customWith`). A mailable is a struct with `impl Mailable`, whose `build` returns a `Message`
  (`to`, `cc`, `bcc`, `replyTo`, `from`, `subject`, `html`, `text`, a view for either body with `MailView.of(name,
  data)` and a text body made from the HTML when only that is given, `attach` and `embed` with `Attachment.fromPath`,
  `fromBytes` and `fromUrl`, `header`, `tag`, and options for one provider, such as `ResendTemplate` and
  `ResendTopic`); a `Message` is a mailable itself. `await Mail.to(user).cc(copies).send(mailable, app)` renders and
  checks it, then sends it through the default mailer or `Mail.mailer(name)`; `Mail.queue(mailable).onConnection(..)
  .onQueue(..).delay(..).send(app)` renders it now and has a worker deliver it (the `laravel.mail.deliver.v1` job,
  which every application registers, with the email encrypted in its data); `Mail.render(mailable, app)` returns the
  email. Addresses are checked, and domains beyond ASCII sent in their Punycode form; attachments over 25 MiB in all,
  or whose files are missing, fail the send. `resend` posts to Resend's API over HTTPS with the email's ID as its
  idempotency key and reports Resend's message when it refuses one (for good for a 4xx but 408, 409 and 429);
  `ses` (`AWS_DEFAULT_REGION`, `AWS_ENDPOINT_URL_SESV2`, the AWS keys and `SES_CONFIGURATION_SET`) sends the email
  as raw MIME through SES v2's `SendEmail`, so attachments, inline images and headers arrive, with its tags as SES
  message tags;
  `failover` tries its mailers in order; `log` logs the email, text body included, at `info` on `laravel::mail`. `app.fakeMail()` records
  sent and queued email instead, with `sent<M>()`, `queued<M>()` (with each one's connection, queue and delay),
  `sentMailables` and `queuedMailables`, and Laravel for Rust's assertions and messages (`assertSent`, `assertSentTo`,
  `assertSentWhere`, `assertSentTimes`, the same four for queued email, `assertNotSent` and `assertNothingSent`).
- File storage, Laravel for Rust's `storage`: the `filesystems` section of the configuration (`FILESYSTEM_DISK`, the
  `s3` disk's `AWS_BUCKET`, `AWS_DEFAULT_REGION`, `AWS_PREFIX`, `AWS_URL`, `AWS_ENDPOINT`,
  `AWS_USE_PATH_STYLE_ENDPOINT` and keys, and Laravel Cloud's buckets from `LARAVEL_CLOUD_DISK_CONFIG` as S3 disks),
  with Laravel for Rust's disks: `local` (`storage/app/private`, served signed under `/storage/private/local`),
  `public` (`storage/app/public`, served under `/storage`) and `s3`, and more with `config.filesystems.addDisk(name,
  DiskKind.Local(..))` or `DiskKind.S3(..)`. `app.disk("s3")?` or `ctx.state().defaultDisk()?` gives a `Disk`, with
  `put`, `get` (at most 8 MiB, or `getWithLimit`), `getText`, `json<T>`, `exists`, `missing`, `metadata`, `size`,
  `lastModified`, `mimeType`, `delete`, `copy`, `moveTo`, `copyToDisk`, `moveToDisk`, `files`, `allFiles`,
  `directories`, `allDirectories`, `makeDirectory`, `directoryExists`, `deleteDirectory`, `path`, `url` and
  `temporaryUrl(path, span)`. Paths are normalized, and one that leaves the disk is refused. A local disk writes
  through a temporary file that it renames into place, readable by everyone on a public disk and by the application
  alone on a private one, and doesn't follow symbolic links. An S3 disk writes over 8 MiB in parts, lists through
  continuation tokens and keeps directories as markers, and its temporary URLs are presigned for up to 7 days.
  A local disk's temporary URL is signed with `APP_KEY` (or a previous key) and served at its mount, with ranges,
  as are public files. `disk.download(path)` and `disk.response(path)` give a `FileResponse` (`named`,
  `withContentType`, `send(request, exchange)`). `app.fakeStorage("s3")` puts a disk in a temporary directory while
  it lives, with `assertExists`, `assertMissing` and `assertContents`.
- Notifications: a notifiable implements `Notifiable` (`mailAddress()`, and `route(channel)` for a package
  channel), and a notification `Notification<N>`, whose `channels(notifiable, selected)` chooses `mail` and package
  channels for each notifiable, `mail(notifiable)` builds its email (`NotificationMail.of(mailable)`) and
  `message(channel, notifiable)` its message on a package channel, as JSON. `.withNotificationChannel("webhook",
  channel)` registers a package channel (an `impl NotificationChannel`, with `send(route, message, app)` and
  `check(message)`). `await Notify.send(user, notification, app)`, `sendAll(users, ..)`, `queue(user, ..,
  NotificationQueue.create().onConnection(..).onQueue(..).delay(..), app)` and `queueAll` build and check every
  message for every notifiable before any goes, send each notifiable's in the order its channels were chosen, and
  queue one job for each notifiable and channel (email as queued mail, a package channel's message as the
  `laravel.notification.deliver.v1` job). `app.fakeNotifications()` records them instead, one `SentNotification`
  for each notifiable reached (its email, the mailable that built it, each channel's message and whether it was
  queued), with `sentNotifications`, `sentCount` and Laravel for Rust's assertions and messages (`assertSent`,
  `assertSentWhere`, `assertSentTo`, `assertSentToWhere`, `assertNotSentTo`, `assertSentTimes`, `assertNotSent`,
  `assertNothingSent`), telling notifiables apart by where each channel reaches them.
- The `slack` notification channel, which every application has, Laravel for Rust's `laravel::slack`: a notifiable's
  `route("slack")` is a `SlackRoute`'s JSON (`SlackRoute.channel("C0123")`, with `.token("xoxb-..")` for a
  workspace's own bot token, `SlackRoute.webhook(url)`, or `SlackRoute.of(text)`, a webhook for `https://` text),
  and a notification's `message("slack", ..)` a `SlackMessage`'s JSON: its text (escaped), `header`, `section`
  (`SlackSection` with markdown text, `field(label, value)` and an `image`), `divider`, `image`, `context`, `actions`
  of link buttons (`SlackButton.link(label, url).primary()` or `.danger()`), `block` for JSON of the application's
  own, and `thread`, `replyBroadcast`, `username`, `iconEmoji`, `iconUrl`, `unfurlLinks` and `unfurlMedia`.
  `Slack.markdown("*{}* paid {}", values)` escapes each value into markdown of the application's own (Laravel for
  Rust's `slack::markdown!`), with `Slack.link(url, label)` and `Slack.mention(userId)`. A channel route posts with
  `chat.postMessage` and the route's token, else `SLACK_BOT_TOKEN` (or `SLACK_BOT_USER_OAUTH_TOKEN`); a webhook
  route posts to its URL with no token, and no error shows the URL. A message is checked against Slack's limits
  (text, 50 blocks, a header's 150 characters, a section's 3,000 and 10 fields, a context's 1 to 10 elements, an
  actions block's 1 to 25) before anything is sent. Slack's `ok: false` answers and a webhook's 4xx (other than
  408, 409 and 429) refuse a queued delivery for good, except Slack's errors that pass (rate limits, its own
  failures). `config.slack` holds the tokens, the signing secret and client credentials (`SLACK_SIGNING_SECRET`,
  `SLACK_CLIENT_ID`, `SLACK_CLIENT_SECRET`), the timeout and the API's `endpoint`.
- The `sms` notification channel, which every application has, and `Sms.send(app, number, message)`, Laravel for
  Rust's `laravel::sms`: a notifiable's `route("sms")` is its phone number as a JSON string, and a notification's
  `message("sms", ..)` an `SmsMessage`'s JSON (`SmsMessage.create(text).from(number)`), with an ID of its own that
  is Telnyx's `Idempotency-Key`. The `sms` section (`SMS_SENDER`, `log` by default, or `telnyx`; `SMS_FROM`;
  `TELNYX_KEY` or `TELNYX_API_KEY` and `TELNYX_MESSAGING_PROFILE_ID`) chooses the sender: `telnyx` posts to
  Telnyx's `POST /v2/messages` and gives its message ID, and `log` writes `SMS logged` on `laravel::sms` (the text
  only at `debug`). A number is put in E.164 form (`+1 (555) 555-0123` is `+15555550123`), and one that isn't is
  refused before it's sent. A 4xx from Telnyx other than 408 and 429 refuses the message for good, as does a 409
  unless Telnyx says a request with the same key is still running, with Telnyx's own detail.
- Broadcasting: an event implements `Broadcast` (`broadcastOn(channels)`, where `channels.publicChannel("updates")`
  or `channels.add(ChannelKind.Private, String.format($"orders.{id}"))` adds a channel, and `broadcastAs`,
  `broadcastWith` and `broadcastWhen`, which default to the type's name, its `ToJson` and true) and is registered
  with `events.broadcast<OrderShipped>()`, or `events.broadcastNow<..>()` to publish without the queue
  (`ShouldBroadcastNow`). Dispatching it broadcasts it, then runs its listeners; a failed broadcast stops them.
  `Broadcasting.event(e).toOthers(request).via("secondary").onConnection(..).onQueue(..).dispatch(app)` sets the
  options, and `Broadcasting.privateChannel("exports.42").send("export.progress", payload)` (or `sendNow`) sends a
  message that isn't an event. Channel names, event names, socket IDs (`X-Socket-ID`) and payloads are checked as
  Laravel for Rust checks them. A queued broadcast is the `laravel.broadcast.deliver.v1` job (`BROADCAST_QUEUE_CONNECTION`,
  `BROADCAST_QUEUE`); the `reverb` connection posts to Reverb's Pusher-compatible API, signed with HMAC-SHA256 and the
  body's MD5, a hundred channels at a time, and a 4xx but 408, 409 and 429 fails the job for good; `log` logs the
  broadcast at `info` on `laravel::broadcast`; `discard` drops it. `config.broadcasting` reads `BROADCAST_CONNECTION` and
  `REVERB_*`, and the application won't start with an unusable default connection. `app.fakeBroadcasts()` records
  broadcasts instead (`broadcasted<E>()`, `broadcastNamed(name)`, `assertBroadcasted`, `assertBroadcastedWhere`,
  `assertBroadcastedTimes`, `assertNotBroadcasted`, `assertNothingBroadcasted`), while the listeners still run.
  `routing.channels(channels)` serves `POST /broadcasting/auth` in the `web` group: `ChannelRoutes` matches
  `private-` and `presence-` channels against patterns such as `orders.{order}`, the first match's callback (an
  `impl PrivateChannel` or `PresenceChannel`, reading `ChannelParams`) decides, and the grant is signed with the
  connection's key and secret, with `channel_data` for a `PresenceMember`.
- The Reverb server (`crates/reverb`): `reverb:start [--host=] [--port=] [--path=] [--debug]` serves the
  applications of `config.reverb` (`REVERB_APP_ID`, `REVERB_APP_KEY`, `REVERB_APP_SECRET` and the other `REVERB_APP_*`
  settings, on `REVERB_SERVER_HOST`, `REVERB_SERVER_PORT` and `REVERB_SERVER_PATH`) until Ctrl+C, over `wss://` when
  `REVERB_SERVER_TLS_CERT` (and `REVERB_SERVER_TLS_KEY`) name a certificate. Browsers connect to `/app/{key}` and get
  `pusher:connection_established`; they subscribe to public, `private-` and `presence-` channels, the last two
  checked against the signature the channel authorization route gave this socket, and `cache-` channels replay
  their latest event. Presence channels list their members once each, however many tabs they have open, and tell
  the others with `member_added` and `member_removed`; client events (whispers) reach the other subscribers of a
  private or presence channel, as `REVERB_APP_ACCEPT_CLIENT_EVENTS_FROM` allows. The connection quota, the channels
  per connection, the message size, allowed origins (with `*` patterns) and the rate limit are the application's.
  The HTTP API takes `POST /apps/{app}/events` and `batch_events`, `GET /apps/{app}/connections`, `channels`,
  `channels/{channel}` and `channels/{channel}/users`, and `POST /apps/{app}/users/{user}/terminate_connections`,
  each signed with the application's secret within ten minutes, with Laravel's validation messages, and `/up`.
  `--debug` prints each connection, subscription and message. It is built on `httpserver_ws`'s hub and `web_ws`'s
  sessions, with TLS from `ceetls_web`.
- Feature flags (`laravel::feature`, Laravel Pennant's counterpart): a flag is a struct with `impl Flag<User>` (its
  stored `name()`, and `forGuests()`) and `impl Feature<User>` (`resolve`, and an optional `before` hook), or
  `impl RichFeature<User, Color>` for a value, such as a button color or a limit, that the store keeps as JSON;
  `Global` is the scope of an application-wide flag. `.withFeatures((features) => { features.define(NewApi {});
  features.defineRich(PurchaseButton {}); })` defines them. `ctx.state().features()` (or `app.features()` in a test)
  has `active`, `inactive`, `value`, `activate`, `activateWith`, `deactivate` and `forget` for one scope (null for a
  guest, or for the application), `load(flag, scopes)` to resolve many scopes in one read, `all(scope)`, and
  `forEveryone()` (`activate`, `activateWith`, `deactivate`, `forget`). The first check for a scope resolves the
  flag and stores the value, which later checks reuse; two processes that resolve at once keep the first value, and
  a stored value that no longer decodes is resolved again. A request's checks share what they read. Flags that a
  request or a command names go through `activeNamed`, `valueNamed`, `activateNamed`, `activateNamedWith`,
  `deactivateNamed` and `forgetNamed`, with Laravel for Rust's 404, 422 and 500 errors, `defined()` and
  `similar(name)`. `app.fakeFeature`, `fakeRichFeature`, `fakeFeatureUsing` and `fakeRichFeatureUsing` fix values in
  tests. `config.features` reads `FEATURE_STORE` (`memory`, `database`, the default, or one registered with
  `.withFeatureStore(name, store)`, which may define flags of its own), `DB_FEATURE_CONNECTION` and
  `DB_FEATURE_TABLE`; `FeaturesTable` is the `features` table's migration. Two flags of one name, or a store that
  isn't registered, keep the application from starting. `RequireFeature.of(flag, handler)` answers `400` unless the
  flag is active for the request's scope (a type with `impl RequestScope`; `FeatureScope.user<U>(state)` gives the
  logged-in user), naming the flag in debug mode, and `.otherwise(handler)` answers instead. `feature:purge
  [features...] [--except=] [--except-defined]` deletes stored values.
- Workflows (`laravel::workflow`): durable runs that survive restarts and deploys. A workflow is a struct whose
  fields are the run's input (`ToJson`, `FromJson`), with `impl Workflow` (its stored `name()` and `queue()`) and
  `impl WorkflowHandler<Output>` (`handle(run, app)`, and an optional `failed(error, app)` that runs once the run
  has failed for good); `.withWorkflows((workflows) => { workflows.register<OnboardUser, NoOutput>(); })`
  registers it, and two of one name keep the application from starting. Each advance runs `handle` from the top:
  `run.step(name).tries(n).backoff(spans).run(async () => ...)` runs its work once and records the result, which
  later advances return; a failed try is tried again after its backoff (three tries, 10 s then 60 s, unless set),
  or when `WorkflowError.retryAfter(span, ..)` or `retryAt(at, ..)` says, and `WorkflowError.fatal(..)` fails the
  step at once. `.timeout(span).run<T>(app, Box.create(async move (state) => ..))` cancels a try that runs longer, which
  counts as a failed one; its work owns what it captures. A failed step is a `WorkflowError` with `isStepFailure()`, which the workflow may compensate for
  (`match`) before passing it on. `run.sleep(span)`, `sleepUntil(at)` and their `Named` forms suspend the run with
  no worker holding it; `run.waitFor(token).value<T>()` (or `.within<T>(span)`, null on a timeout) suspends it until
  `workflows.resume(token, value)` gives the token a value, `run.wait()` makes a token of its own (`<run>.1`), and
  `run.inboxFor(token)` (or `inbox()`) reads a token's values in order with `next()`, up to 1,000 reads. Operations
  can run at once in an `Async.scope`. The runtime fails a run that names two steps alike, overlaps an unnamed sleep
  with another operation, or makes a token beside another running operation, as a replay could take another path.
  `run.setAttribute(name, value)` labels the run, and `WorkflowStep.key()`, `attempt()` and `name()` describe the
  running step (an idempotency key). `ctx.state().workflows()` (or `app.workflows()`) has `start(workflow)`
  (`onConnection`, `onQueue`, `delay`, `attribute`, `unique(key)`, `claim(token)` and `purgeWhenFinished`, then
  `send()`, which says whether it started a run or found the unfinished one with that key), `resume`, `find`
  (a `RunInfo`, with its steps), `waitingFor(token)`, `runs()` (by `workflow`, `status`, `attribute`, `limit`,
  newest first), `retry` (from the failed step, reusing completed ones), `cancel(id).reason(..)`, and
  `resumeUrl(token, value)` and `webhookUrl(token)`: signed URLs (`APP_KEY`, `APP_URL`, `expires`) served at
  `/_workflow/resume`, which resume the wait on any request, or with a webhook's JSON body; `respond(name, params)`
  (or `respondAt(path)`) points one at a named route of the application whose handler calls `Resume<T>.load(ctx, request, exchange)` and answers. One
  unfinished run owns a token at a time, and a value given before its run waits is kept only for a run that
  claimed the token. Runs advance on the queue as the job `laravel.workflow.advance.v1`, which the worker shows as
  `workflow <name>`; an advance holds a 60-second lease that it renews, so two workers never advance one run, and a
  run that fails is settled, not retried by the queue or kept as a failed job. `RunCompleted`, `RunCancelled` and
  `RunFailed` are dispatched. `config.workflow` reads `WORKFLOW_STORE` (`memory`, `database`, the default, or one
  registered with `.withWorkflowStore(name, store)`) and `DB_WORKFLOW_CONNECTION`; `WorkflowTables` is the
  migration (`2026_01_01_000000_create_workflow_tables`) of its five tables. `workflow:list [--status=] [--name=]
  [--attribute=] [--limit=] [--json]`, `workflow:show {id} [--json]`, `workflow:retry {ids*}`, `workflow:cancel
  [ids*] [filters] [--reason=] [--force]`, `workflow:recover` (wakes overdue runs, as the `sync` queue can't delay
  a wake-up) and `workflow:prune [--hours=]`. In tests, `app.workflow(job)` (or
  `TestWorkflow.of(job).withStep(name, output).claim(token).start(app)`) runs a run without a worker:
  `advance`, `resume`, and `assertCompleted`, `assertCompletedWith`, `assertFailed`, `assertFailedWith`,
  `assertSleeping`, `assertWaitingFor`, `assertRetrying`, `assertStepRan`, `assertStepNotRan` and
  `assertStepTries`; `app.fakeWorkflows()` records starts (`started<W>()`, `assertStarted`, `assertStartedTimes`,
  `assertStartedWhere`, `assertNothingStarted`).
- Search (`laravel::search`, Laravel Scout's counterpart): a model is searchable with `impl Searchable for Post`,
  whose `searchMarks()` names its indexed columns as `#[searchable(..)]` does: `"title(weight = 3), body(full_text),
  author(prefix), published(filterable), rank(filterable, sortable)"`. `laravel-gen` reads the marks and writes
  `impl SearchIndexed` (the index's fields, its key and each row's values) and `Post.search(terms)`; a model written
  by hand implements `SearchIndexed` itself. `Searchable` may also name the index (`searchIndex()`, the table's name
  by default), limit the rows that are indexed (`indexed(query)`), say which changes need a reindex
  (`needsReindex`), and give the text to embed and its dimensions (`embeddingInput`, `searchDimensions`).
  `.withSearch((search) => { search.model<Post>(); })` registers each searchable model, as there are no macros to
  find them; `search.extend(name, engine)` adds an engine of the application's own (`impl SearchEngine`), and
  `search.embedWith(embedder)` the embedder (`impl SearchEmbedder`) that semantic searches and syncs call, at most
  100 texts at a time, with the count and dimensions checked. `Post.search("rust").filter(col("published").eq(true))
  .orderBy(col("rank").desc()).limit(10)` (also `latest`, `oldest`, `when`, `options` for the engine's own
  parameters, `semantic()`, `hybrid()`, `minSimilarity` and `weights`) runs with `get(db)`, `first`, `keys`, `raw`,
  `paginate(db, page, perPage)` and `simplePaginate`, which give a `SearchPage`; filters are `=`, `!=`, `<`, `<=`,
  `>`, `>=`, `in`, `not in`, null checks and `not`, on columns marked `filterable`, and orders on `sortable` ones,
  with Laravel for Rust's messages otherwise. `config.search` reads `SEARCH_ENGINE` (`database`, the default,
  `meilisearch`, `typesense`, `turbopuffer`, `discard`, or a registered name), `SEARCH_PREFIX`, `SEARCH_QUEUE`, and
  the engines' `MEILISEARCH_*`, `TYPESENSE_*` and `TURBOPUFFER_*` variables; an engine that isn't registered keeps
  the application from starting. The `database` engine runs the search as SQL on the model's table: a row matches when
  one of its text columns holds the terms, anywhere in it, or at its start for a `prefix` column, or when its
  `full_text` columns hold the terms' words (through a full-text index on PostgreSQL, MySQL and MariaDB; SQLite
  matches them as plain columns), and without an order the best full-text matches come first, then the newest
  keys. For a model with `searchDimensions()`, a write, `Search.sync` and `search:import` embed each row and store
  it in the table's `embedding` vector column (null for blank text), a semantic search keeps the rows at least
  `minSimilarity` (0.4) similar to the terms' embedding, and a hybrid search fuses the first 1,000 text matches
  and semantic matches by weighted reciprocal rank: on PostgreSQL with pgvector and MariaDB 11.7 or later. The HTTP
  engines talk to their services through `httpclient`: Meilisearch (index settings derived from the marks, tasks
  waited on, user-provided embeddings and hybrid search), Typesense (collections created on the first write,
  `multi_search`, pages of 250, vector queries) and turbopuffer (namespaces, weighted BM25 ranking, `count`
  aggregations). A write of a model (`create`, `update`, `increment`, `delete`, `destroy`; not an update of
  many rows by a query) on a connection from `app.database()` or `ctx.state().database()` syncs the rows it touched once the
  outermost transaction commits, and not after a rollback; with `SEARCH_QUEUE=true` it queues the job
  `laravel.search.sync`, which takes a cache lock per row and tries ten times. The job of a written row is debounced:
  it waits 5 seconds for more writes of the row (`config.search.debounceFor`), up to a minute after the first
  (`config.search.maxWait`), and only the last one syncs, so the processes must share a cache store. `Search.sync`,
  `Search.syncQuery` and `search:import` queue up to 500 rows a job, which doesn't wait. A failed sync is logged at `error`
  and doesn't undo the write. `db.withoutSyncing()` pauses this, and `Search.sync(db, models)` and
  `Search.syncQuery(db, query)` sync by hand. `search:import {model} [--fresh]`, `search:flush {model}`,
  `search:index [model]` and `search:delete-index {name}` manage the indexes.
- Logging (`laravel::log`, Laravel for Rust's `logging`): `await Log.info("order shipped").number("order_id", 7)
  .write();` (`trace`, `debug`, `info`, `warn`, `error`, `at(level, ..)`, a `target`, and `text`, `number`,
  `unsigned`, `decimal`, `flag` and `field` for JSON values; `writeNow()` from code that isn't a task). The
  `logging` section reads `RUST_LOG`, else `LOG_LEVEL` (a level, with syslog's names, or a filter such as
  `info,my_app=debug`, checked when it is read), `LOG_FORMAT` (`text`, `tracing`'s full format, or `json`, Laravel for
  Rust's JSON lines), `LOG_CHANNEL` (`stderr`, the default, `stdout` and `daily`, each once), their levels
  (`LOG_STDERR_LEVEL`, `LOG_STDOUT_LEVEL`, `LOG_DAILY_LEVEL`) and `LOG_DAILY_DAYS`; the `daily` channel writes
  `storage/logs/laravel.2026-12-18.log` and keeps that many days. Text lines are colored on a terminal (`NO_COLOR`,
  `FORCE_COLOR`), and with `APP_ENV=local` a console shows a finished request in short (`GET     200  /users  1.2ms`).
  `app.initLogging()` installs the logger and gives a `LogGuard` (`flush`, `shutdown`, `finish`); `run` installs it for
  every command. Lines carry the spans of the work they belong to: `request` (`id`, `method`, `path`, `route`),
  `command`, `job` (`id`, `job`, `connection`, `queue`, `attempt`), `scheduled_task`, and a workflow's run and `step`
  (`workflow.name`, `workflow.run`, `workflow.step`, `workflow.attempt`), each an object of its own in a JSON line,
  and the application's own spans (`await Log.span("checkout").run(async () => ..)?`, or `start()`, bound with
  `LOG_SPAN.scope`). Every response has
  an `X-Request-Id`, a reasonable one from the request kept (`currentRequestId()`), and every request is logged with
  its status and duration on `laravel::request`, at `info` locally and `debug` otherwise, health checks at `debug`.
  Commands log `Command finished`, the worker `Job processed`. What wrote to the standard error before (the skeleton's
  listener, the queue worker's and the requests' failures, search syncs, the `log` mailer and broadcast connection,
  stale feature values) logs now. `Log.capture()` keeps every line as JSON for a test.
- OpenTelemetry (Laravel for Rust's `opentelemetry` feature): the `opentelemetry` section reads
  `OTEL_EXPORTER_OTLP_ENDPOINT` or `OTEL_EXPORTER_OTLP_TRACES_ENDPOINT`, `OTEL_EXPORTER_OTLP_HEADERS` and
  `OTEL_EXPORTER_OTLP_TRACES_HEADERS` (percent-decoded), `OTEL_SERVICE_NAME`, `OTEL_RESOURCE_ATTRIBUTES`,
  `OTEL_TRACES_SAMPLER` and `OTEL_TRACES_SAMPLER_ARG` (the six samplers), `OTEL_SDK_DISABLED` and
  `OTEL_TRACES_EXPORTER=none`, and the timeout from the process's `OTEL_EXPORTER_OTLP_(TRACES_)TIMEOUT`. Once an
  endpoint is set, spans are batched (2,048 at most, 512 an export) and posted as OTLP/HTTP protobuf
  (`ExportTraceServiceRequest`, encoded by hand). Requests are server spans (`POST /orders/{order}`, with
  `http.request.method`, `http.route`, `url.path`, `url.scheme`, `http.response.status_code`, a `5xx` failing them)
  that continue a valid `traceparent` and `tracestate` unless `withLogging((logging) =>
  logging.continueIncomingTraces(false))`; requests sent through `httpclient` (Resend, the search engines, Reverb's
  API) are client spans that send their own `traceparent` (`url.full` redacted, `server.address`, `server.port`);
  a queued job's payload carries its dispatcher's trace (`"trace": {"traceparent": ..}`), which each attempt's
  consumer span continues (`messaging.*`); commands (but `serve`, `queue:work`, `schedule:work` and `reverb:start`)
  continue `TRACEPARENT` from the process and record `process.exit.code`; scheduled tasks, workflow runs (`workflow
  orders.ship`) and steps (`step charge`) are spans too.
  What the framework itself calls has client spans: each query and transaction step (`SELECT orders`, with
  `db.system.name`, `db.operation.name`, `db.collection.name`, and `db.query.text` with each literal replaced by
  `?`), each cache operation (`cache.get`, `cache.put`, `cache.remove`, `cache.increment`, `cache.flush`, with
  `cache.store`, `cache.key` and `cache.hit`) with its store's queries or Redis commands inside it, the Redis commands
  of the cache, queues and sessions (`GET`, without arguments), and each email and text message (`mail.render`,
  `mail.send`, `sms.send`, without addresses, subjects or bodies). A failed one exports a summary, never the error's
  message: `error.type` `23505` and `database error 23505`, `redis error WRONGTYPE`, `cache decode failed`, `Resend
  rejected the email with HTTP 422`; so do the spans around it that the same error fails, and the framework's log lines
  about it. A queue worker's upkeep and the scheduler's locks have no spans, so an idle worker sends nothing. Log lines become their span's events (the framework's with
  only its exported fields) and JSON lines carry `trace_id` and `span_id`. `logging.exportSpansTo(exporter)` sends
  spans to an `impl SpanExporter` instead, such as `MemorySpanExporter` in a test.

- **Errors**: a failure, an answer with a `5xx` status, is logged at `error` on `laravel::errors` with its type, location
  and causes, then given to the application's reporters. `return Err(AppError.create("the disk is full").raise())` fails a
  request with a reason; `.named("PaymentError")`, `.causedBy(message)` and `.withStatus(503)` say more. `e.httpError()`
  does it for the package's own errors (`DbError`, `ViewError`, `StorageError`, `MailError`, `JobError`, `WorkflowError`,
  `CacheError` and the others), under the name of their type. `await AppError.create(..).report()` reports one and lets
  the code go on (`laravel::report`). `.withErrors((errors) => { errors.reportAll(Tracker {}); errors.report("DbError",
  Pager {}); errors.dontReport("ViewError"); })` says who hears of them, each an `impl ErrorReporter`; jobs that fail for
  good, panicked jobs and background work are reported too. With `APP_DEBUG=true` a failure's page shows its message,
  type, causes, the source it was made in (read under the application's directory), the template at fault and the
  request, without its cookies and credentials, and its JSON has `error`, `file`, `line` and `causes`; otherwise both say
  "Server Error". Leave it off in production. In tests, `response.assertReported("DbError")`, `assertNotReported(..)`
  and `assertNothingReported()` check what a request reported.
- **Context values**: `AppContext.addText("tenant", tenant)` and `AppContext.add("user_id", borrow id)`, for any `ToJson`,
  add a value to the running request, command, job, scheduled task or workflow run (Laravel for Rust's
  `laravel::context`). Every log line written there carries it: after the line's own fields in the text format, and under
  `context` in JSON. `get<T>(key)`, `has`, `forget` and `all` read and remove them, in an error reporter too.
  `addHidden`, `addHiddenText`, `getHidden<T>` and `forgetHidden` are for values that aren't logged; they aren't
  encrypted, and are stored with the job or run in plain text. A job starts each attempt with the values of the code that
  dispatched it, at the time of the dispatch; the chain's next step, the `catch` callbacks, the `failed` hook, the
  failure's report and the `JobFailed` event have those its last attempt ended with, or the dispatched ones after a
  timeout. A batch's jobs have the dispatcher's, and every advance of a workflow run those it was started with. Child
  tasks share the values. Elsewhere, as in a test, `await AppContext.scope(async () => ..)` gives work a context of its
  own; adding a value outside any is a `ContextError`, where Laravel for Rust panics, and so is a value that doesn't write
  as JSON, which Laravel for Rust logs.
- **Once**: `await AppContext.once<T>(app, async (state) => ..)` computes a value once in a request, command, job, scheduled
  task or workflow advance (Laravel for Rust's `laravel::once`); later calls from the same place in the source get the
  same result, an error too, so put the call in a function to use it in several places. `onceFor<K, T>(app, key, async
  (key, state) => ..)` keeps a result for each key (`laravel::once_for`). Tasks that ask at the same time share one
  computation; if the one computing is cancelled, another starts it again, where Laravel for Rust's goes on for the
  others. The result is an `Arc<T>`, as CeeSafe has no `Clone` interface. The function can't capture variables, and gets
  the application's state; keys are compared by their type and JSON. There is no `#[laravel::once]` attribute. Outside a
  context it is `ContextError.NoContext`. A value that asks for itself waits forever, as in Laravel for Rust.
- **HTTP client**: `await ctx.state().httpClient().get("https://api.example.com/users").query("page", "2").send()` sends a
  request (Laravel for Rust's `laravel::http::client`); outside a request it is `app.httpClient()`. `baseUrl`, `token`,
  `basicAuth`, `header`, `accept`, `userAgent`, `query`, `queryFrom(borrow object)` and `urlParameter` (`/users/{user}`,
  with `{+endpoint}` for a whole URL) build it; `json`, `form`, `formFrom`, `body`, `bodyFile` and `attach` give its body,
  and `attachUpload` forwards a request's upload. Files are read as they are sent, from the application's base path. A
  builder's mistake, such as a header name that isn't valid, is an `Invalid` error when the request is sent. A request takes
  30 seconds at most; `timeout` and `totalTimeout`, for every attempt together, change that. `retry(3,
  Span.milliseconds(100))` and `retryWith(3, RetryBackoff.exponential(..))` send it up to three times, until a response is
  successful, waiting at least the `Retry-After` of a `429` or `503`; `retryWhen` chooses the failures. An error status is a
  response, with `status()`, `failed()`, `json<T>()` and `text()`, unless the request has `retry` or `ensureSuccessful()`. `HttpClientError` is
  `Connection`, `Status`, `Decode` or `Invalid`; its messages leave out the query, and `redactUrl()` the path too. `stream()`
  gives a body in pieces, with the timeout for each, and `.events()` its server-sent events. `.withHttpClient((client,
  config) => client.userAgent("Acme/1.0"))` sets the application's defaults, `beforeSending` and `afterResponse` hooks
  among them. Each attempt is logged at `debug` on `laravel::http::client`, and has a client span whose trace the server
  can continue. In tests, `app.fakeHttp()?.on("api.github.com/*", FakeResponse.json(borrow user))` answers instead of the
  network until it is dropped, with `onSequence`, `onCall`, `FakeResponse.failedConnection()`, `preventStrayRequests` and
  `allowStrayRequests`; `assertSent`, `assertNotSent`, `assertSentCount`, `assertNothingSent`, `sent` and `recorded` check
  what was sent. Faked retries don't wait.
- **Streamed responses**: `return await Streamed.create().send(ctx, request, exchange, Box.create(async move (app, chunks) => {
  await chunks.text("Deploying\n")?; return Ok(); }));` sends an answer as it is made (Laravel for Rust's
  `laravel::http::Streamed`), for the `useStream` hooks among others. It is `text/plain` unless `contentType(..)` says
  otherwise. `JsonStream.create().key("users").send(.., Box.create(async move (app, items) => ..))` sends a list as
  `{"users":[..]}`, or as `[..]` without a key, an item at a time with `items.send(borrow user)`, so that a large query's
  rows are never in memory together: read them with `lazyById(500)`, as `cursor()` reads them all at once. The closure owns
  what it captures, and may change it; a struct with `impl ChunkSource` or `impl JsonSource`, given to `sendFrom(ctx,
  request, exchange, mut source)`, may borrow. When the client leaves, the producer is cancelled where it waits, and
  nothing is reported. Any other error it returns is reported, as is an item that can't be written as JSON, and the
  connection is then closed before the response is complete, so that the client can tell; `response.assertCutShort()`
  checks that in a test. A server that is stopping waits for the response, as for any other. The headers go out, and the
  session is saved, before the producer starts.
- **Event streams**: `return await EventStream.create().send(ctx, request, exchange, Box.create(async move (app, events) => {
  await events.text("Starting")?; return Ok(); }));` answers a route with server-sent events (Laravel for Rust's
  `laravel::http::sse::EventStream`). The closure owns what it captures, and may change it. `events.text(..)` and
  `events.json(borrow value)` send an `update` event, which the `@laravel/stream` hooks listen for, and `events.send(..)`
  any `ServerSentEvent`: `named(name, data)`, `message(data)`, without a name, or `ofJson(name, borrow value)`, each with
  `withId(id)`. The type is the HTTP client's too, so an event it received can be sent on. A producer that borrows, or keeps
  more state, is a struct with `impl EventSource`, given to `sendFrom(ctx, request, exchange, mut source)`. When the producer
  returns, an `update` event with `</stream>` ends the stream; `endWith(event)` and `withoutEndEvent()` change that. A quiet
  stream sends a comment every 15 seconds, or as `keepAlive(span)` says. When the client leaves, the producer is cancelled
  where it waits, and nothing is reported. Any other error it returns is reported, and the stream then ends without its end
  event, as it does when the server begins to stop. An event whose name or ID has a line break is reported and skipped. The
  headers go out, and the session is saved, before the producer starts: add headers and cookies, and change the session,
  before `send`. A `HEAD` request gets the headers, and no producer runs. In tests, a response is there once its stream ends,
  so a stream that never ends keeps the test waiting.
- **Processes**: `await ctx.state().processes().run(["git", "status", "--short"][..])` runs a program to its end (Laravel
  for Rust's `laravel::process`); outside a request it is `app.processes()`. `command([..][..])` builds one with `path`,
  `env`, `removeEnv`, `withoutInheritingEnv`, `input`, `inputBytes`, `timeout`, `idleTimeout`, `forever`, `quietly` and
  `onOutput(Box.create(async move (output) => ..))`, then `run()`. No shell reads the arguments, so user input among them
  can't run anything else; `shell("du -sh * | sort -h")` runs a script with `sh`, which user input should reach through
  `env`. A program runs in the application's base path, with its environment and the variables of its `.env` file, and for a
  minute at most. The `ProcessResult` has `output()`, `errorOutput()`, `exitCode()` and `successful()`: another exit code
  than 0 is no error until `ensureSuccessful()`. `ProcessError` is `NotStarted`, `Failed`, `TimedOut`, `Invalid`,
  `OutOfMemory` or `Cancelled`, and its message ends with what the program wrote. `start()` gives a `RunningProcess` with
  `id()`, `running()`, `next()` and `waitUntil((output) => ..)` for its output, `signal(ProcessSignal.Hangup)`, `wait()` and
  `stop(Span.seconds(5))`, which kills it when it hasn't ended by then. A timeout, a cancelled task, `stop` and a dropped
  `RunningProcess` end everything the program started too; programs it leaves in the background when it ends itself go on,
  and aren't waited for. The end is logged at `debug` on `laravel::process`, with the program but not its arguments. In
  tests, `app.fakeProcesses()?.on("git *", FakeProcess.output("main\n"))` answers instead of programs until it is dropped,
  with `onSequence`, `onCall`, `FakeProcess.exitCode(1)`, `timedOut()`, `failedToStart(..)` and `preventStrayProcesses`;
  `assertRan`, `assertRanWhere`, `assertRanTimes`, `assertRanInOrder`, `assertNotRan`, `assertNothingRan` and `ran` check
  what ran.

## Not yet, or different

- Phase 4, the web stack, has encryption, cookies, sessions, CSRF protection, logging in, validation, redirects,
  route model binding and error pages, and the posts example behaves as on Laravel for Rust (`differential/posts/`). An error's type
  is the name it was given, as a `HandlerError` carries a status alone and the reason is kept beside it with the request.
  So a reporter is for a name, not a type, a plain `Err(HandlerError.Internal)` is reported as `HandlerError` with no
  reason, and an error's location is where `httpError()` or `AppError.create` was called. A panic ends its request
  without the debug page and isn't reported. There are no renderers or responders (`render`, `respond`), no `status` for
  another package's error, no nonces on the debug page, and no `abort!`/`abort_with` (a handler fails with
  `HandlerError.Status`, or calls `ErrorPage.send` for a message). Route model binding is a call, not a handler argument, and a scoped binding is a
  call too (`findIn`, `findOwned`), not read from the route: `RouteModel.find` on `/users/{user}/blog/{post:slug}` finds
  the post by its slug alone. A key column other than `id` is compared as text. A
  redirect route answers GET and HEAD, not every method, and a parameter in its destination that isn't UTF-8 is a
  `404`. A request guard gives the ID of the user it found, which `Auth` then
  reads from the users table, where Laravel for Rust's gives the user; it can't add values to the request (token
  scopes), and it is a value given to `Authenticate.via`, not a service from the container. `actingAs` is a test
  request of its own, `app.actingAs(user).get(..)`, and the plain `Authenticate` counts the user it acts as, or a
  request guard's, as logged in. There is no `Authenticated<U>` extractor, and user IDs are `u64`, where Laravel for Rust's `Authenticatable::Id` may be a signed integer, a UUID or text.
  The auth pages are named routes, not `#[auth::page(..)]` marks, so a missing page or a page's route without its
  parameters (`{token}`, `{id}` and `{hash}`) is found when a link is built, not when the application starts.
  Policies are structs with an `impl Policy<User>` whose abilities are methods given to `Gate` as closures, not
  `#[policy]` impls, so a user has no `can`/`authorize` (`Authorizable`), and `before` isn't async.
  `MustVerifyEmail` and `CanResetPassword` are implemented by hand, and a verifying type also returns its own
  `hasVerifiedEmail`, where Laravel for Rust's derive registers it. Reset tokens are 64
  letters and digits, where Laravel for Rust's are 32 random bytes in Base64. Signed URLs ignore no parameters
  (`signed_url_ignore`). There is no `laravel-gen` writing of `impl Authenticatable` (`#[derive(Authenticatable)]`).
  There is no `laravel::auth::social`: ceeauth logs users in with Google, Microsoft and others, with accounts of its own and
  without GitHub (docs/ceeauth.md).
  A route can't opt out of CSRF protection by itself (`without_middleware`); `except` takes its path. A form's
  fields are texts, the last of a name that repeats, or lists and objects for bracketed names. A JSON body's keys have
  no limit of their own.
  `minValue`, `maxValue` and `between` take whole limits and compare as `f64`, where `gt` and its kin, `decimal` and
  `multipleOf` compare the digits sent; `multipleOf` takes its step as text, of at most a `u64`'s digits, and a JSON
  number beyond an `f64`'s precision is rounded before any rule sees it.
  A custom rule that waits (`customAsync`) runs after a field's other checks, where Laravel for Rust's runs in its
  place, and so does `currentPassword`. `dateFormat` refuses the directives that CeeSafeLibs'
  `time` can't read back, such as weeks (`%G`, `%V`, `%U`). Rules in a nested form request see no uploaded
  files. `Query<T>` has no
  defaults on its fields: a filter left out is null, or its type's empty value. A field that a form request's input leaves out, or sends as null or blank, takes its
  type's empty value unless a rule requires it, where Laravel for Rust says that a field without `Option` is required;
  its rules are a function, not
  attributes on the fields; a `Uuid` field is the `validate` package's, which the application names in its
  `ceesafe.toml`; a nested form request must be in the same file, for `laravel-gen`. `Rules.validate` is
  synchronous, so the database rules run in `validateIn` after a field's other checks, and their messages come after
  the others; they compare the value as sent (text as text) on the connection given, with no `connection` option or
  route model filters. `regex` takes CeeSafeLibs' syntax, which has no Unicode classes (`\p{L}`) (CEESAFE_GAPS.md).
  `date` and `datetime` take `YYYY-MM-DD` and RFC 3339 alone, as Laravel for Rust's do, and the rules about today
  read the system's clock unless `at` gives a time, not the application's (`travelTo`). A password's symbols are
  what isn't a letter, a number or a control character, where Laravel for Rust's regex counts Unicode's punctuation,
  symbols and spaces. The file rules see the files uploaded as the field's name or with brackets after it, not
  items reached by a dotted path. `email` and `url` are CeeSafeLibs' `validate` and `url` (the WHATWG parser), as
  Laravel for Rust's are the crates'. Old input leaves out passwords found by the field's rules only when `InvalidInput.respond`
  flashes it after validation, not in `Redirect.withInput`.
  `encrypter()` takes texts, not any value as JSON (`encrypt`, `decrypt`), and models have no encrypted columns.
- A `set-cookie` header that a handler writes itself isn't encrypted; use the `CookieJar`. The `database` session
  driver takes a connection from the pool for each operation. The `redis` driver expires a
  session by Redis's clock, so `travelTo` doesn't move it.
- Handlers, structs or async functions and closures (`Route`), take httpserver's `(ctx, request, exchange)`, not
  extractors, so Laravel's `async || Json(…)` is `async (ctx, request, exchange) => …`, and a closure that captures is
  `Route.owning(Box.create(async move (ctx, request, exchange) => …))?`. Scheduled callbacks get `(app, out)`, not
  injected services. See `CEESAFE_GAPS.md`.
- What no route matches is httpserver's fallback, for `GET` and `HEAD`: the storage disks' mounts, the files under
  `public/`, then the fallbacks, as in Laravel for Rust. Another method on a path no route has gets the `404` page,
  and a path whose routes take other methods the `405` page with `Allow`, or `200` to `OPTIONS`. There are no domain
  routes (`route.domain(..)`), so a fallback has no domain, and a fallback takes no middleware of its own. Without a
  fallback, the `404` page is an error view or the built-in page, never the Inertia `errorPage()` component, as what
  no route matches has no session. There are no routes outside the `web` and `api` groups (`routing.routes`).
- The health route always reports the application up.
- Background work waits in a queue of 1,024, and a dispatch fails when it is full. Work that runs after
  the server's grace is cancelled at its next wait. Events' listeners aren't
  discovered: each is registered with `withEvents`, and a type listens for one event. A dispatch within a
  transaction names its connection (`dispatchIn(tx, event)`), where Laravel for Rust finds the task's transaction,
  so a plain `dispatch` inside a transaction runs every listener at once. Queued listeners have no
  `Inject<T>` services (`app` reaches them), and their event is copied through its JSON when it is
  queued, so it has no model fields stored as keys (`Queueable`). `event:list` has no `-v` columns.
- The cache's `flexible` refreshes a stale value in the call that finds it stale, holding a lock, before it returns
  the stale value, as its closure is borrowed; `flexibleOwning`, whose closure is owned, refreshes in the
  background, as Laravel for Rust's `flexible` does (CEESAFE_GAPS.md); a memo
  lasts a request, and remembers nothing outside one, where Laravel for Rust's lasts a context's scope; and a
  `failover` store flattens a nested `failover` store's stores into its own list. The `database` store doesn't
  join a transaction on its connection. Values that are text go in as
  a `String`, and lists as a type of the application's own (CEESAFE_GAPS.md).
- The `sqs` driver signs with the keys in `AWS_ACCESS_KEY_ID` and `AWS_SECRET_ACCESS_KEY` alone, with no profile,
  SSO or role credentials, and makes a client for each operation (CEESAFE_GAPS.md). A job's middleware are
  structs, with no `#[middleware]` functions, and a panic in one ends the program, as anywhere. There is
  no `queue:listen`.
  A dispatch inside a transaction waits for the commit only when it is given the transaction (`sendIn`,
  `dispatchJobIn`), where Laravel for Rust's finds the one around it (CEESAFE_GAPS.md). So do mail, notifications,
  broadcasts, and workflow starts and resumes.
  A worker has no `-q`. A job names itself (`name()`), where Laravel
  for Rust uses its type's path, and its data is written and read by hand (`ToJson`, `FromJson`; there is no derive).
  A job that panics ends alone, but the worker then takes no more jobs, waits for its other running ones and exits
  with code 1, as CeeSafe has no unwinding and what the job held isn't given back (CEESAFE_GAPS.md): the job is taken
  again once its hold lapses. The worker reports a job once, when it fails for good, and warns of a retry, and
  failed jobs keep their error's message, not a report. The `sync` connection runs the job's own value, not
  a copy read back from its JSON, except a chain's or a batch's jobs, which are always read back. A chain and a batch
  can't take their jobs as a tuple (`then` and `add` add each); their jobs and callbacks must be registered, which
  `send` checks; a batch's callbacks aren't held to a timeout; and `prependToChain` takes one job, so several of different types are added
  last first. Unique jobs are an addition, after PHP Laravel's: Laravel for Rust has none. A Laravel for Rust worker on
  the same queue would run one without releasing its lock, which then lasts its whole time.
- The `ses` mailer signs with the AWS keys alone, as the `sqs` driver does, and can't send an attachment given by
  URL, as it takes the contents. There is no SMTP driver, as in Laravel for Rust. A mail view has the globals
  `app_name`, `app_url`, `mail_logo` and `mail_text`, but not the request's helpers (`route`, `url`). Mailables are written by hand
  (no `#[derive(Mailable)]` or `#[mail(subject = ..)]`), as is their data's JSON. Attachments come from paths, bytes
  or URLs, not storage disks or uploads, and a URL is handed to Resend to fetch. Queued and background mail wait for a
  transaction's commit only when given it (`sendIn`, `sendBackgroundIn`). A custom
  driver is one registered instance, not a factory per mailer, and reads its mailer's settings as JSON. The `resend`
  mailer opens a client for each send. A domain beyond ASCII is encoded without IDNA's mapping (CEESAFE_GAPS.md).
- An upload that outlives its request, or whose request was cancelled, is removed at the end of a later one, or when the
  server stops: a value destroyed in a task may not wait for the disk (CEESAFE_GAPS.md). A route's body limit holds for
  what `RequestInput` reads and for any body that declares its length; a handler that reads a chunked body from the
  exchange itself has only the largest limit of all routes, which is the server's. A form of more than 1,000 parts is a
  `400`, whatever `SERVER_MAX_INPUT_VARS` allows (CEESAFE_GAPS.md). A `413`'s message doesn't name the limit. A file is a part with a file name; there is
  no `name[]` grouping beyond `field()`, and a typed form request can't hold an `UploadedFile`. The
  formats are detected by a short list of signatures of this package's own, not the `infer` crate's. There are no
  temporary upload URLs or PUTs at a mount. Reads and writes, but an upload's, hold the whole file in memory, with no streams, and a
  copy or move between disks reads and writes it. S3 disks have no profile, SSO or role credentials, and make a client
  for each operation. Signed URLs are checked against `APP_URL`, not the request's
  origin. A download's file name falls back to `_` for each character beyond ASCII, where Laravel for Rust
  transliterates. There are no `If-Range` or `ETag` checks, and other methods at a mount get the `404`, not a `405`.
  A Laravel Cloud bucket without a URL gets its endpoint's path-style one. A fake's temporary directory is
  removed when it drops, which does I/O, so a test that fakes a disk is a sync test that runs its async part with
  `Async.run` (CEESAFE_GAPS.md). There is no `storage:link`, as in Laravel for Rust.
- Notifications have no database channel (Laravel for Rust has none). Slack has no interactive parts: buttons that
  run an action, menus (`Select`, `UsersSelect`), confirmations, the signed interactions route
  (`slack::interactions`), or the OAuth installation (`authorize_url`, `install`), and markdown has no `slack::date`.
  SMS has no fake of its own (`sms::fake`; a notification fake records a notification's SMS), no queue of its own
  (`SMS_QUEUE_CONNECTION`, `SMS_QUEUE`: a notification's SMS is queued as a notification is) and no senders other
  than `telnyx` and `log`, and a number is checked when it is sent, not when the notification is built. Each send
  opens an HTTP client.
  A notification names its channels in `channels`, which has no default, as there are no associated types or
  macros (`#[notification]`, `#[via]`), and a package channel's route and message are JSON rather than types of its
  own. Every package channel's queued message is the one job `laravel.notification.deliver.v1`, where Laravel for
  Rust names a job after its channel.
- Broadcasting has no `redis` or Pusher connections, as in Laravel for Rust, whose connections are `reverb`, `log` and
  `discard`. Events are registered by hand rather than with
  `#[event(broadcast(..))]`, so there is no shorthand that broadcasts an event's public fields on interpolated
  channels, and a `Broadcast` implementation may allocate but not do I/O (CEESAFE_GAPS.md). Broadcasts wait for a
  transaction's commit only when given it (`dispatchIn`), there are no Inertia broadcast
  props, and the payload is written when the event is dispatched, not when it is delivered. Channel callbacks are
  structs that read `ChannelParams` (`get`, `number`), not closures with extractors, so a parameter isn't bound to a
  model and there is no guest check before a callback runs. Encrypted channels (`private-encrypted-`) are refused, as
  in Laravel for Rust. The types are `ChannelRoutes` and
  `PresenceMember`, as `Channels` and `Member` are taken in the package's one namespace.
- The Reverb server keeps an application's channels behind one lock, where Laravel for Rust shards them and locks
  each channel on its own. Keep-alive is WebSocket pings from `web_ws` every `REVERB_APP_PING_INTERVAL`, not
  `pusher:ping` messages, so a browser that stops answering is closed without `pusher:error` `4201`. A connection
  whose queue of 1,024 messages is full misses the messages that don't fit, where Laravel for Rust closes it
  (CEESAFE_GAPS.md). There is no scaling across servers (Redis), as in Laravel for Rust, and `reverb:start` doesn't
  raise the process's open-file limit.
- Feature flags are structs with `impl Feature` or `RichFeature`, defined with `withFeatures`, not functions that
  `#[flag]` finds; a resolver takes the `AppState` where Laravel for Rust injects services (`Inject<T>`,
  `Section<T>`). There is no `ShareFeatures` middleware or template `feature()` function (no group middleware), no
  lottery values (Laravel for Rust's `Lottery`), and no blanket
  `HasFeatures` for users: a user type implements it, as `ScopeKey.of("User", id)`. `all` checks the store once for
  the flags it hasn't read, but an `all` of many scopes isn't one read. Methods by name and `all` take the scope's
  type (`activeNamed<User>(..)`) (CEESAFE_GAPS.md). `RequireFeature` wraps a route's handler rather than being route
  middleware. The `database` store opens a connection for each operation.
- Workflows are structs registered with `withWorkflows`, not `#[workflow]` impls, and `handle` takes the
  `AppState` where Laravel for Rust injects services; a step's work is an async closure given to `run(..)`. Steps
  have no `timeout`, as an async closure that is a parameter can't be run under `Async.timeout` (CEESAFE_GAPS.md). A
  panic in a step or in `handle` stops the worker, where Laravel for Rust fails the step's try or the run, as CeeSafe
  has no unwinding. The runtime can't tell when `handle` awaits something outside an operation (Laravel for Rust's
  "awaited something outside a step"), as a task's suspension can't be observed. A run's operations are told that
  the run suspended by an error (`isSuspension`) that `handle` passes on with `?`, where Laravel for Rust leaves the
  future pending; a sleep or wait first waits for the operations beside it to finish. A start waits for a database transaction's commit only when
  given it (`sendIn`), as a resume does (`resumeIn`).
  Tokens are text, not typed `Token<T>`. One store serves the application (`WORKFLOW_STORE`), and the `database`
  store opens a connection for each operation. The resume route isn't listed by `route:list`, and `respond` takes a route's name, where Laravel for Rust's
  takes its handler. Leases run on the system's clock, so `travelTo` doesn't end
  them. The test type is `WorkflowTestRun`, as the test harness takes the name `TestRun` (CEESAFE_GAPS.md).
- Search models are registered with `withSearch`, and their marks are a text that `laravel-gen` reads, not
  `#[searchable(..)]`; a model has no `document = ..` (a document built by a function of its own), and the kinds of a
  field are text, integers, floats, booleans and timestamps, with no dates, UUIDs or decimals. The `database` engine
  can't run an engine's `options`, as in Laravel for Rust, and on PostgreSQL it joins the plain and full-text matches
  with `or`, not Laravel for Rust's union of the two, which finds the same rows faster. Results load
  relations with `with` and `withCount` only, and `indexed` can't load relations for the indexed values (it takes
  the table's untyped `Builder`; CEESAFE_GAPS.md), and pages are a `SearchPage` (items, total, page, more) with no links.
  A custom engine is one registered instance, not a factory with settings of its own. The embedder is the
  application's `impl SearchEmbedder`, as there is no AI service to call. A connection syncs only when it was opened
  through the application (it carries a copy of the `AppState`), where Laravel for Rust finds the application from
  the task's context; the context here holds values, not the application.
- Logging has no Laravel Cloud socket channel (`laravel-cloud-socket`), as there is no `cloud` section, no extra
  `tracing` layers (`logging.layer(..)`, such as Sentry's), and no `log` crate bridge. Lines are values built and written by
  the caller, not macros, so a line's fields are always built, and a filter's span directives (`[span{..}]`) aren't
  read. Text fields are quoted as JSON strings, where `tracing` writes a `%` value bare; a command's failure isn't left
  out of the console channels, and a request whose client leaves isn't logged as `499`. Writes are made by the task
  that logs, a channel's file through `Async.blocking`, not by a background writer. Spans a job on the `sync` connection,
  a workflow run or a step opens are entered on the running span rather than bound with a scope (CEESAFE_GAPS.md), so
  a line of operations running at once in an `Async.scope` may carry another's span.
- A worker's or a command's ticks run on the thread of its background work, beside the jobs' own. `app.tick` returns an
  error for an unknown name, where Laravel for Rust panics, and a tick's condition gets the application's state beside
  the host.
- OpenTelemetry has no spans of their own for background work. A Redis command that the application
  sends through `redis().acquire(..)` has none either, as the `redis` package has no hook for one (CEESAFE_GAPS.md). An
  error is known by its message, not its type, so a span is told by a summary only when the error's message still holds
  the failed query's or command's own; and a request's `5xx` is described by its status, as a handler's error holds no
  cause. SQLite's codes are worked out from the error's kind and message (a unique index's is `19`). Only `serve` exports in the background: elsewhere the batch is exported when a
  job or a command ends and finds it due (full, or five seconds old), and when the logger is flushed, so a long idle
  worker holds its spans until then. Sampling, the resource and the exporter are this package's own (CEESAFE_GAPS.md); the
  resource's `telemetry.sdk.*` name this port. A scheduled command runs in-process, so its span is the task's child
  without `TRACEPARENT`. `OTEL_BSP_*` variables aren't read.
- Rate limiting: a `Throttle` is route middleware, so it can't be global middleware (there is none) or be left out
  of one route of a group (`without_middleware`), and the headers of a request that another route middleware
  answers come from no throttle. A guest's address is the connection's, as there are no trusted proxies (Laravel
  for Rust's `TrustProxies`), and a `TooManyAttempts` has no error renderer of the application's own. A request
  guard's user is counted under the guard's name, as a guard gives an ID, not a typed user, so one user found by two
  guards, or by a guard and the session, has two counts.
- Inertia: prop callbacks get the `AppState` rather than capturing services; a prop's value is JSON (`Inertia.prop` for a `ToJson`
  value), not any `Serialize` value. There is no `scroll_with` (a callback that returns a page with its scroll
  metadata), no `inertia::on(&event)` (a live prop names its channel and event), no `broadcast_props`, and the
  `ChannelType` has no `encrypted-private`, as broadcasting refuses those channels. `until` takes seconds, not a
  calendar span. There is no flash data on the page (`flash`), no `clearHistory`,
  `encryptHistory`, `preserveFragment` or `preserveBigIntegers`, and no devtools recorder. The tests of server-side rendering
  use a fake renderer; the real one was run by hand, and its page hydrated in Chrome. The application doesn't
  start or stop the renderer. The version check runs in `render`, not as middleware, and the
  manifest is read on each request.
- The head: a route's comes before its verb (`route.withHead(..).get(..)`), as its name does. A title template without
  exactly one `%s`, or a name that can't be an HTML attribute's, stops the application from running
  (`app.invalidHead()`) or is `Head.merge`'s error, where Laravel for Rust panics; `Head.merge` outside a request is an
  error too. The schemas' names end in `Schema`, so that they don't take an application's `Product` or `Person`, and
  `robots` takes a slice. The metadata is read before the props' callbacks run, so one can't add to it.
- Views: CeeSafeLibs' `jinja` has no formatter of the host's own (MiniJinja's `set_formatter`), so `none` prints as
  `None` rather than nothing and a boolean as `True`, and every string escapes `/` as `&#x2f;`, where Laravel for
  Rust's formatter prints nothing for `none`, `true` and `false`, and leaves slashes as they are. There are no
  `date`, `for_humans`, `compact_for_humans` or `js` filters, no `head()`, `attributes(..)`, `feature()`, `csp_nonce()`
  or `vendor_asset(..)` helpers, and `route(..)` takes its parameters in order, not by name or from a model. A
  template's error names its kind and line, without Laravel for Rust's hints about data that hides a helper. Views
  have no namespaces of the application's own (`billing::invoice`), other engines by extension, or cache of
  environments: each render makes its environment, and reads its templates from the disk (CEESAFE_GAPS.md).
- The scheduler runs its tasks one after another in the program's process, where Laravel for Rust runs them at once
  unless they're `blocking`, and an application command runs in the same process rather than a new one of the
  program. Hooks and `before` callbacks are functions that run to the end, not async callbacks with injected services,
  and `when` and `skip` filters too. A scheduled job needs `FromJson`, as it is kept as JSON and read back for each
  dispatch. `exec` and `shell` run through `sh` (`cd` to the base path, then the program), so they need a POSIX shell,
  and read the process's output whole before writing it to the output file; there is no Laravel Cloud socket for
  a task's output. `withoutOverlappingFor` takes seconds, not a calendar span. `schedule:interrupt` is read by a run's
  sub-minute repeats once a second, between them, as a run starts no task at once. A task's clock is UTC, a fixed
  offset, the system's or a named zone of the tz database (`timezone("America/New_York")`), which is read from the
  system: a minimal container image needs its `tzdata` package.
- A relation's `filter` names a function, as `relations()` is a text. A join row of a type is read with a `Result`, as
  its columns are decoded when it is read and not when the relation loads; its values are checked against its struct,
  but not against the relation they are given to; its columns are named by text (`col("role_user.level")`); and
  `rolesJoined()` has no `cursor`. A morph-to relation's type column is a `String`, not a `MorphType<Commentable>`, so a name that the enum
  doesn't list is an error when the relation loads, not when the row is read; the relation can't be counted with
  `withCount`; and a create doesn't put the parent it was given in the field, as `associate` does. `refresh` keeps the relations a model had loaded rather than loading them again,
  `loadMissing` doesn't reach into relations of models that are loaded already. A nested load of the wrong model is an error
  when the query runs, not when it compiles (CEESAFE_GAPS.md). Relations are declared in `relations()`, a text that
  `laravel-gen` reads, not by attributes, and their accessors are `postsRelation()` and `postsQuery()`, as a method
  can't share a field's name.
- Models' hooks are a model's `impl ModelHooks`, which `laravel-gen` finds in its file, and get the connection; a
  draft is the create's `ModelValues`, and `ModelChanges` holds the values the database stores, not typed columns
  (`changes.old(User::email)`). Model events can be queued only by an application whose model has `ToJson` and
  `FromJson`, and there is no `quietly()` on one write (`db.withoutEvents()` holds for the connection). A cast is a type with `impl ColumnValue`; there are no `Encrypted<T>` columns, as a column's type can't reach
  the application's key, no `Decimal`, dates without times, UUIDs, IP addresses, bytes or vectors, and no values over
  several columns (`#[embed]`). `FromJson` is written for every model whose JSON has its required columns, where
  Laravel for Rust leaves `Deserialize` to the application. A create made with `row()` rather than `draft(..)` that
  lacks a required column is an error when it runs. Their columns are named by text (`col("votes")`), not by typed constants; and
  a model says its table's name, where Laravel for Rust makes the plural of the struct's. There is no `Password` type for a form's
  field. `laravel-gen` writes models and form requests' decoding, not handlers' adapters or registries.
- Factories have no `recycle` or `after_creating`, as CeeSafe can't store an async closure, and `has` takes a
  has-one, has-many or many-to-many relation (no join row values, Laravel for Rust's `has_attached`); their closures capture nothing, so a value from outside goes in with `with`. `Faker` wraps CeeSafeLibs'
  `fake`, so a seed gives Laravel for Rust's values; it has no decimals, dates or ULIDs. Seeders' lines are
  written when the run ends, not as each finishes. Tests have no `seed`, `seed_once` or `refresh_database`.
- Redis has no typed command helpers: a lease is
  the `redis` package's connection, which runs any command. Connections can't be added or removed while the
  application runs (`add_connection`, `remove_connection`, `purge`).
- Schema dumps are compiled in one by one, `dumps.add("postgres", embedText(..))`, where Laravel for Rust's `schema!`
  embeds every file of `database/schema`; and `schema:dump --prune` leaves the pruned migrations' `migrations.add(..)`
  lines for you to remove. The SQLite engine has no virtual tables: `schema:dump` keeps those that another program
  made, and `migrate` loads them into a file, but `migrate:fresh` leaves their shadow tables behind. `make:migration` writes a struct to add by hand, as no directory is read as the application compiles,
  and there are no other `make:*` commands, as Laravel for Rust has none. A transaction's
  work gets the connection, not a `Transaction` value: there is no `begin()` handle that rolls back when dropped,
  no `scope`, no observers (`TransactionObserver`), and queries on another handle of the same connection don't join
  it, as a connection here is one handle. After-commit work is a value with `impl AfterCommit`, or an owning async
  closure through `db.afterCommitOwning(Box.create(async move (db) => ..))`.
  With read hosts, the `database` cache reads from the write server, where Laravel for Rust's reads from a replica: a
  rate limit or a one-time token read there could be out of date. `db.useWriteConnection()` is for the connection, not one statement; `PreventStaleDatabaseReads` is
  route middleware, as there is no global kind, and doesn't note a write after the response's head was sent; and there
  is one write server, without Laravel for Rust's separate settings for each side.
  A `Connection` keeps its pooled connection until it is closed, where Laravel for Rust's takes one for each statement.
  So work that holds one and needs a second, such as dispatching to the `database` queue or using the `database` cache,
  waits while the pool is full; when every holder waits like that, each fails after `acquireTimeout`. Close the first
  before such work, or raise `DB_MAX_CONNECTIONS`. A session setting made with SQL (`SET`, `PRAGMA`) stays with the
  connection for whoever takes it next. SQLite changes that rebuild a table (changing a column, dropping a primary
  key or foreign key) aren't ported. `migrate` creates a missing PostgreSQL database, but not a missing MySQL or MariaDB one. On MySQL
  and MariaDB, a change to a table's definition commits as it runs, so a failed migration keeps the tables it made
  (not its record); there is no `algorithm=instant` or `lock=` option on a change (`instant`, `lock`), and the
  tests ran on MariaDB 10.11 and MySQL 8.4. Laravel for Rust's
  migrations only go forward; `down` and `migrate:rollback`, `reset` and `refresh` follow PHP Laravel.
- Pagination reads the page from a `PageRequest` that the handler gives, not from the current request, and a query's
  page holds `Row`s, not a type of the application's own (`paginate::<User>`). `cursor()` reads the query's rows
  whole on its first `next`, as a connection's queries here read their rows whole; `lazyById` holds a page at a time.
  Cursors hold integers, floats, text, booleans and times, not bytes.
- The query builder has no `json_contains`, `json_has_key`, `json_length` or clock checks (`is_past`, `is_today`).
  A full-text search is a `TextSearch`, joined to other conditions with `condition()`, not with `&` and `|`; a vector
  is a `Vector<f32>` that `Value.embedding()` reads, not a `db::Vector` type, raw SQL takes one as its text with
  `?::vector` or `vec_fromtext(?)`, and models have no typed vector columns. A query is cloned with `copied()`, which can fail, not `clone()`.
  Rows come as `Rows`, not as a type. An aggregate of a distinct or limited query that joins needs its columns named,
  and one of a union can't name a member's table (`sum("peer.id")`): both are errors, where Laravel for Rust reads the
  columns' names from the database first. A `String` goes into a condition as `text.view()` (CEESAFE_GAPS.md).
- Processes differ from Laravel for Rust's in a few ways. They need macOS or Linux; elsewhere a program can't be started.
  `start` is async, and output comes from `next()` instead of a `chunks()` stream. There is no `envs`: call `env` for each
  variable. An error is a `ProcessError`, without the place of the call. Programs, arguments, paths and variables are
  UTF-8 text; input and output may be any bytes (`inputBytes`, `outputBytes`). An `onOutput` closure is async, and owns
  what it captures; for a started process it runs on that process's thread. The scheduler's `exec` and `shell` tasks don't
  go through the fakes, as in Laravel for Rust.
- `Streamed`, `JsonStream` and `EventStream` are sent by the handler, not returned from it, and are made from a producer, not
  from a stream of chunks, items or events. An event's data is text or JSON: a view is rendered first
  (`View.renderView`) and its text sent, so one that fails is the producer's error, where Laravel for Rust skips the event.
  There is no `sender.closed()`: a task that outlives the stream finds that out when `send` fails.
- There is no `Download::stream`: for a download that is made as it is sent, give the response its `content-disposition`
  header and send it with `Streamed`.
- The HTTP client is reached from the application's state or the `Application`, not by free functions, and a request is sent
  by `send()` or `stream()`, not by awaiting it. Pairs are given one at a time (`query(name, value)`), or as an object with
  `queryFrom`, `formFrom` and `urlParametersFrom`. In place of `configure_transport`, `connectTimeout`, `redirects` and
  `trustPem` on a copy of the client (`clone()`, or `fresh()` without the application's defaults) give it connections of its
  own; there are no proxies or client certificates, and none of it can be set for one request. Past the limit of redirects
  the last redirect is the response, not an error. It speaks HTTP/1.1 only and doesn't ask for compressed bodies. A `POST`
  or `PATCH` without an `Idempotency-Key` reuses a connection for a second at most, as a server may have closed it
  since. Hooks, rules and fakes' callbacks capture nothing, except in their `Owning` forms (`beforeSendingOwning(Box.create(move
  ..))`). The client can't be replaced while the application runs. A decoding error doesn't name the type. The assertions
  return a `TestFailure` for `?`; `with` is `on`, `onSequence` and `onCall`, and there is no `Attachment::fake`. The
  providers of mail, SMS, Slack and search don't use this client, so `fakeHttp` doesn't see their requests.
