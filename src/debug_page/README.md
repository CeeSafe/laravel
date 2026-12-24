# The debug page's assets

`page.html`, `styles.css` and `scripts.js` are those of Laravel for Rust 0.3.0's exception renderer
(`laravel-rust-http`, `src/errors/renderer`), but for the name in `page.html`'s badge. They are under the MIT License
(`LICENSE.md`); `THIRD-PARTY-LICENSES.txt` and `HIGHLIGHT-LICENSES.txt` have the notices of what the stylesheet and the
script contain. The script highlights source with Shiki's Rust grammar, which reads CeeSafe well enough.
`src/debug_page.cee` embeds the three files and fills the page's `{names}` in.
