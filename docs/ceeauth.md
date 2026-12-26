# Accounts with ceeauth

[ceeauth](https://github.com/CeeSafe/ceeauth) keeps an application's accounts: signing up, passwords, sessions, a second
factor, passkeys, and logging in with Google, Microsoft or any other provider that has OpenID Connect. This package has no
social login of its own (Laravel for Rust's `laravel::auth::social`), so ceeauth is the way to log users in with another
provider.

**ceeauth says of itself that it is not ready to protect anything:** nobody outside has reviewed it. Read
[its threat model](https://github.com/CeeSafe/ceeauth/blob/main/docs/threat-model.md) before you rely on it.

## What to know first

- **It takes the place of this package's login.** Its users, passwords and sessions are in a store of its own, not in your
  `users` table. `Auth<User>`, `Authenticate`, policies and `actingAs` don't know who is logged in with it.
  `SignedIn.of(ctx)` gives the user's ID, by which your own tables can name them.
- **It has no GitHub,** which has no OpenID Connect for people, and it keeps no access token for a provider's API. For
  Microsoft it takes one company's accounts, or people's own.
- Its routes answer JSON, and your pages call them. ceeauth's
  [example](https://github.com/CeeSafe/ceeauth/tree/main/example) has a page for every flow.
- Its routes have none of the `web` group's middleware, so they need no CSRF token: ceeauth itself refuses what another
  site makes a browser send. `route:list` doesn't show them.

## Dependencies

ceeauth and this package pin different versions of `httpserver` and `sqlite`, and a build has one of each (N0326). `[patch]`
chooses the newer ones:

```toml
[dependencies]
laravel = { path = "../laravel", patches = true }
httpserver = { git = "https://github.com/CeeSafe/httpserver.git", rev = "8d2d09cdfae2a6f2cf67ae68c51148c100ca6f57" }
web_http = { git = "https://github.com/CeeSafe/CeeSafe.Web.git", rev = "7cf72e0113f37737226ab3b99d5980c6bd178fa0", dir = "packages/web_http" }
web_transport = { git = "https://github.com/CeeSafe/CeeSafe.Web.git", rev = "7cf72e0113f37737226ab3b99d5980c6bd178fa0", dir = "packages/web_transport" }
ceetls_web = { git = "https://github.com/CeeSafe/ceetls.git", rev = "8fba4ec9e1fe37bf2be65be47843d7225533c218", dir = "web" }
ceeauth = { git = "https://github.com/CeeSafe/ceeauth.git", rev = "1f420949c809a2ce5d3b5566089dd5cc73f89c22" }
ceeauth_http = { git = "https://github.com/CeeSafe/ceeauth.git", rev = "1f420949c809a2ce5d3b5566089dd5cc73f89c22", dir = "http" }
ceeauth_oidc = { git = "https://github.com/CeeSafe/ceeauth.git", rev = "1f420949c809a2ce5d3b5566089dd5cc73f89c22", dir = "oidc" }
ceeauth_password = { git = "https://github.com/CeeSafe/ceeauth.git", rev = "1f420949c809a2ce5d3b5566089dd5cc73f89c22", dir = "password" }
ceeauth_sqlite = { git = "https://github.com/CeeSafe/ceeauth.git", rev = "1f420949c809a2ce5d3b5566089dd5cc73f89c22", dir = "sqlite" }

[patch]
httpserver = { git = "https://github.com/CeeSafe/httpserver.git", rev = "8d2d09cdfae2a6f2cf67ae68c51148c100ca6f57" }
httpserver_static = { git = "https://github.com/CeeSafe/httpserver.git", rev = "8d2d09cdfae2a6f2cf67ae68c51148c100ca6f57", dir = "static" }
httpserver_ws = { git = "https://github.com/CeeSafe/httpserver.git", rev = "8d2d09cdfae2a6f2cf67ae68c51148c100ca6f57", dir = "ws" }
sqlite = { git = "https://github.com/CeeSafe/sqlite.git", rev = "1a7ec50059eecfe458206484e80ac40428b90c05" }
```

## The accounts

`src/accounts.cee`:

```ceesafe
import ceeauth;
import ceeauth_http;
import ceeauth_oidc;
import ceeauth_password;
import ceeauth_sqlite;
import ceetls_web;
import web_transport;
import laravel.Env;

/// Writes each link on the terminal, to try it out. A link logs its holder in, so a real `Mailer` hands it to a mail
/// server and writes it nowhere else.
struct Shown {
    origin: String;
}

impl Mailer for Shown {
    async fn send(borrow this, mail: Mail) {
        // `mail.kind` says what it is about, and so which page of yours the link is for.
        let token = match (borrow mail.token) {
            Some(t) => t.view(),
            null => { return; },
        };
        if (AuthSite.link(this.origin.view(), "/choose-password", token) is Ok(link)) {
            let _ = await AsyncConsole.writeLine(link.view());
        }
    }
}

/// Google; `OidcProvider.microsoft(tenant, ..)` and `OidcProvider.of(name, issuer, ..)` are others.
fn providers(origin: StringView, clientId: StringView, secret: StringView) -> Box<dyn Providers + Send + Share> {
    var config = TlsConfig.client()!;
    config.trustSystem()!;
    let tls: Box<dyn Connector + Send + Share> = Box.create(TlsConnector.create(config)!)!;
    let network: Box<dyn Network + Send + Share> = Box.create(Web.create(tls)!)!;
    var all = Vector<OidcProvider>.create();
    all.push(OidcProvider.google(clientId, secret)!)!;
    let place = String.format($"{origin}/accounts/login/provider")!;
    return match (Oidc.create(all, place.view(), network)) {
        Ok(o) => Box.create(o)!,
        Err(_) => { fail("the providers are not good"); },
    };
}

fn fail(text: StringView) -> never {
    Console.writeErrorLine(text);
    Process.exit(1);
}

async fn opened(path: StringView) -> Result<SqliteStore, OpenError> {
    await SqliteStore.migrate(path)?;
    return await SqliteStore.open(path, 4);
}

/// The accounts of the site at `origin`, in `accounts.db`.
fn accounts(origin: StringView) -> Arc<AuthSite> {
    let kept = match (Async.run(opened("accounts.db"))) {
        Ok(s) => s,
        Err(_) => { fail("the accounts' file does not open"); },
    };
    let store: Box<dyn AuthStore + Send + Share> = Box.create(kept)!;
    let passwords: Box<dyn PasswordHasher + Send + Share> = Box.create(Argon2Passwords.defaults()!)!;
    let mailer: Box<dyn Mailer + Send + Share> = Box.create(Shown { origin: String.from(origin)! })!;
    var auth = Auth.create(store, passwords, mailer, AuthSettings.defaults())!;
    // `Environment.variable` wouldn't see what `.env` sets.
    let env = Env.fromProcess();
    if (env.text("GOOGLE_CLIENT_ID") is Some(id)) {
        let secret = env.text("GOOGLE_CLIENT_SECRET") ?? { fail("GOOGLE_CLIENT_SECRET is missing"); };
        auth = auth.withProviders(providers(origin, id, secret));
    }
    return match (AuthSite.create(auth, origin)) {
        Ok(s) => Arc<AuthSite>.create(s)!,
        Err(_) => { fail("that is no origin"); },
    };
}
```

With several servers, `PostgresStore` takes the place of `SqliteStore`. Behind a reverse proxy on the same machine, use
`site.behindProxy()`, or all its clients are throttled as one. Outside development the origin has to be `https`. The
application also has to call the store's `purge` now and then; ceeauth's README and example show it.

## The application

`src/main.cee` puts ceeauth's routes under `/accounts`, and lets only logged-in users see `/account`:

```ceesafe
import laravel.Application;
import laravel.Route;
import laravel.Router;
import laravel.RouteMiddleware;
import laravel.AppState;
import httpserver;
import web_http;
import ceeauth;
import ceeauth_http;

/// The accounts, for the middleware of the routes.
static ACCOUNTS: OnceLock<Arc<AuthSite>> = OnceLock<Arc<AuthSite>>.constant();

/// Lets through who is logged in with ceeauth.
struct SignedInOnly {}

impl RouteMiddleware for SignedInOnly {
    @effects()
    fn name(borrow this) -> StringView => "SignedInOnly";

    async fn handle(
        borrow this,
        ctx: borrow mut Context<AppState>,
        request: borrow Request,
        exchange: borrow mut Exchange,
    ) -> Result<Flow, HandlerError> {
        let site = ACCOUNTS.get() ?? { return Err(HandlerError.Internal); };
        let guard: Box<dyn Middleware<AppState> + Send + Share> =
            Box.create(RequireLogin.create(site.clone())).mapErr((e) => HandlerError.Internal)?;
        return await guard.before(ctx, request, exchange);
    }
}

fn web(route: borrow mut Router) -> Result<void, RouteError> {
    route.get("/", Route.of(async (ctx, request, exchange) => await Reply.text(exchange, Status.ok(), "welcome")))?;
    route.middleware(SignedInOnly {}).get("/account", Route.of(async (ctx, request, exchange) => {
        let who = SignedIn.of(ctx) ?? { return Err(HandlerError.Internal); };
        let id = who.user.text().mapErr((e) => HandlerError.Internal)?;
        return await Reply.text(exchange, Status.ok(), id.view());
    }))?;
    return Ok();
}

fn create(site: Arc<AuthSite>) -> Result<Application, RouteError> {
    let _ = ACCOUNTS.set(site.clone());
    var app = Application.configure().withDotEnv().withRouting((routing) => { routing.web(web); }).create()?;
    AuthRoutes.mount<AppState>(app.http(), "/accounts", site)?;
    return Ok(app);
}

fn main() {
    let site = accounts("http://localhost:8000");
    let app = match (create(site)) {
        Ok(a) => a,
        Err(_) => {
            Console.writeLine("the routes could not be declared");
            Process.exit(1);
        },
    };
    Process.exit(app.run());
}
```

`POST /accounts/sign-up`, `/accounts/login` and `/accounts/logout` are there now, and the
[others](https://github.com/CeeSafe/ceeauth/blob/main/http/src/routes.cee). At Google, register
`https://YOUR-SITE/accounts/login/provider/google/callback`. After a visit there the browser comes to your page `/provider`
with `?result=`; `AuthSite.returningTo` names another page.

## What was tried

On 2026-12-26, with ceeauth 1f42094 and ceesafec 0.95.124 on macOS, a built application like this one went through these over
HTTP: signing up by a mailed link, logging in and out, a wrong password, the guarded route, a request from another site,
logging in with a provider (a fake one), a wrong `state`, and a session that outlived a restart. With the real Google it
only made the address of the login page: nobody logged in there. Passkeys, the second factor and `PostgresStore` weren't
tried in a Laravel application.
