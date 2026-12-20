covers: `boot/index.html` `tools/serve.py` `index.html` `sw.js` `.nojekyll`

# trtos
Unix-like OS inside Chromium: a JS kernel, C compiled to wasm for userland, a canvas framebuffer and a window manager. This repo holds the general documentation and the one html page everything starts from; the code lives in the other repos of the `trt-os` organisation.

## Repositories
| repo | what |
|---|---|
| `trtos-pages` | this overview, `boot/index.html`, `tools/serve.py`, and the GitHub Pages entry (`index.html`, `sw.js`). It replaces `trtos`, which is archived |
| `trtos-abi` | syscall numbers, errno, constants; generates the C header and the JS constants |
| `trtos-sdk` | headers every C program shares, `libtrtos_gfx` and the font, the compile flags |
| `trtui` | the GUI toolkit `libtrtos_trtui` |
| `trtos-kernel` | the kernel, the filesystem, the dynamic linker, init |
| `trtos-boot` | the boot scripts the page runs (not part of the OS) |
| `trtos-wm` | window manager, panel and menu |
| `trt-browse`, `trt-edit`, `trt-term`, `termdemo`, `calc_gui`, `trtos_hello`, `trtui-demo` | applications, one repo each (`trtui-demo` is the tour of the toolkit; `trt-term` is the terminal emulator and runs `termdemo`, a command line program that shows what a terminal can do) |
| `trtos-image` | pins every repo above as a submodule, builds the boot tar and the rootfs tar, holds the whole-system tests |

Each repo has `main` (finished work) and `dev` (unfinished work). A change that crosses repos is finished when `trtos-image` pins the new commits and its tests pass.

## index.html (`boot/index.html`)
The page never changes (it has no CSS: the display driver styles its own canvas). The only hardcoded names are the IDB database `trtos_boot_db`, store `trtos_boot_store` and key `trtos_boot_stub`.
- No stub: file picker / drop target. Writes every file of a flat tar to its key in one transaction, overwriting, then reloads. The tar is fully parsed first.
- Stub present: runs it. Success = it resolves within 15 s. Throw or timeout: deletes only the stub and shows the installer.
- `?trtos_reset` deletes the stub. This is how to reinstall boot scripts, and the way out if a stub loops forever.
What the stub and the other boot scripts do: the `trtos-boot` repo.

## Hosting
Needs localhost or HTTPS plus headers `Cross-Origin-Opener-Policy: same-origin` and `Cross-Origin-Embedder-Policy: require-corp` (the kernel refuses to start without cross-origin isolation).
- Local: `python3 tools/serve.py [port]` serves `boot/` on localhost with the headers, and a locally built package pool at `/pool/` (packages: `packages.md`).
- GitHub Pages, https://trt-os.github.io/trtos-pages/ (publishes the root of `main`, no build): Pages cannot send headers, so `sw.js` adds them. `index.html` registers `sw.js` and reloads once; from then on `sw.js` answers the site root with the unmodified `boot/index.html` and adds both headers to every same-origin response. The URL stays the site root, so `?trtos_reset` and `?trtos_menu` work as usual. Opening `boot/index.html` by its own URL only gets the headers once the worker is installed. If the worker is blocked, `index.html` shows an error after two tries. `.nojekyll` turns Jekyll off.

## Conventions (all repos)
- Anything global (IDB names, message types, element ids, URL params, window events, C imports/exports, macros) starts with `trtos_` / `TRTOS_`; applications such as `calc_gui`, `trt-browse`, `trt-edit` and `trt-term` have no prefix. Prefer no globals at all.
- Library-based: split by responsibility, no large files, no pointlessly tiny ones.
- Stored scripts have no `import`: each file is the body of an async function with one argument, returning its exports.
- Docs never go stale: a change is finished only when the docs it affects are updated in the same commit. Each doc starts with a `covers:` line and `tools/check_docs.py` (an identical copy in every repo, run as a pre-commit hook) fails when a file is not covered.
