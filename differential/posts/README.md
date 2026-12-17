# The posts example, on both

The posts handlers of Laravel for Rust's handlers and models guides, as a resource without its forms: `index`,
`show`, `store`, `update` and `destroy`, with route model binding, validation, redirects and error pages.

- `rust/`: on Laravel for Rust 0.3.0 itself (`cargo build --release`; Rust 1.99 or later).
- `ceesafe/`: on this package (`ceesafec build --cc clang`). Its model's `post.gen.cee` is `laravel-gen`'s.
- `compare.py`: migrates a fresh SQLite database for each, serves both, sends them the same requests over HTTP and
  compares status, the headers that carry behaviour, the names of the cookies set, and the body (Inertia's page
  object parsed). Answers known to differ are listed in it with why. `-v` prints every exchange.

This is Phase 4's "done when" in the porting plan: the CRUD example behaves the same on both.
