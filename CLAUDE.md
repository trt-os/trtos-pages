# trtos
Unix-like OS inside Chromium: JS microkernel-style kernel, C/wasm userland, canvas framebuffer. Inspired by Linux, Minix, Unix.
The project is entirely AI-written and AI-maintained. Code need only be clear to an AI session; don't overcomplicate it.

## Docs must never go stale
- A change is not finished until every doc it affects is updated, in the same commit.
- If a doc disagrees with the code, work out which is wrong and fix it before building on either.
- Delete docs for things that no longer exist.
- `tools/check_docs.py` runs as a pre-commit hook. It can't judge prose, so verify that yourself.
- This applies to these instructions too.

## Rules
- Library-based: split by responsibility, no large files, no pointlessly tiny ones.
- Anything global (IDB names, message types, element ids, URL params, window events, C imports/exports, macros) starts with `trtos_` / `TRTOS_`. Prefer no globals at all.
- No CSS or styling in `boot/` (the display driver styles its own canvas). `boot/index.html` is meant never to change.
- Stored scripts have no `import`: each file is the body of an async function with one argument, returning its exports.
- `boot/` is in this repo but is not part of the OS; don't call it the OS.

## Read only what you need
| task | doc |
|---|---|
| HTML, install, recovery menu, rootfs install | `docs/boot.md` |
| kernel, modules, processes, devices, adding a syscall | `docs/kernel.md` |
| files, mounts, on-disk format | `docs/fs.md` |
| syscall numbers, errno, constants | `docs/abi.md` |
| programs, init, rootfs layout | `docs/userland.md` |
| window manager, window protocol | `docs/wm.md` |
| GUI toolkit (`trtos_trtui`), shared graphics library | `docs/trtui.md` |

## Commands
    git config core.hooksPath tools/hooks   # once per clone
    python3 tools/build.py                  # dist/*.tar (clang + wasm-ld + node)
    node tools/test_fs.mjs                  # filesystem unit + crash tests
    node tools/test_browse.mjs              # trt-browse end to end, no browser (after build.py)
    node tools/test_edit.mjs                # trt-edit end to end, no browser (after build.py)
    python3 tools/serve.py                  # http://localhost:8000/
    python3 tools/test_boot.py              # end to end (python playwright + chromium)
    python3 tools/check_docs.py
