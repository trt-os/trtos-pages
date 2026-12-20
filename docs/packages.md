covers: `tools/trtp.py` `tools/test_trtp.py` `tools/mkpool.py` `tools/test_pool.py` `base.list` `packages.list` `.github/workflows/pages.yml`

# Packages (.trtp)
Design: no scripts, so a package is only files. Not implemented yet: the boot-menu installer and the `trtp` command inside the OS. `tools/trtp.py` is the reference for what a valid package is, and the installers must accept and refuse exactly what it does.

## File format
`NAME-VERSION.trtp` is an uncompressed tar with exactly two regular files, in this order:
- `meta.json` first, so a stream reader can stop after it. A JSON object with `name` (`[a-z0-9][a-z0-9_.+-]*`), `version` (Linux-style `X.Y.Z`, so a file name splits at its last `-`), optionally `early` (boolean, default false) and `format` (integer, default 1, only 1 exists). Unknown keys are ignored, so later fields (dependencies, an ABI version) need no new format.
- `data`: a tar of the files, gzip-compressed (the name has no extension; an installer sniffs `1f 8b`, and an uncompressed tar is accepted too). It is installed relative to `/`.

`early: true` means the files go straight to OPFS instead of into the root image. It is for what is needed before the image can be mounted (the kernel core and the filesystem code). A package that needs both is split in two.

## Rules for `data` (it is untrusted: it is the whole attack surface)
Entries are regular files, directories and symlinks only (no hard links, devices, fifos). Paths are relative, with no empty, `.` or `..` part. No entry may lie below a symlink of the same package, and no path is listed twice (two directories of the same name are fine). Installers must also refuse to write through a symlink already on disk and to overwrite a file that belongs to another package. Owners are not stored (everything is root for now); modes are.

## tools/trtp.py
`trtp.py pack SRC NAME VERSION [--early] [-o OUT]` builds a package from a directory tree (reproducible: sorted, mtime 0, same bytes every time) and checks it. `info`, `list` and `check` read one. As a module: `pack`, `check` (returns the meta), `members` (the validated entries of `data`). `tools/test_trtp.py` runs the round trip and every rejection rule.

## The pool
The pool is the package repository, published at https://trt-os.github.io/trtos-pages/pool/ . It is a build output and is never committed (`pool/` is in `.gitignore`); `tools/mkpool.py` builds it. Layout:
- `NAME-VERSION.trtp`: the packages. A file is never overwritten with other content, so caches cannot serve a stale one.
- `index.json`: `{"format": 1, "packages": {NAME: {VERSION: {"file", "sha256", "size", "early"?}}}}`, every version in the pool.
- `base.list`: what the boot menu's install entry installs, one `NAME VERSION SHA256` per line. The sha256 is what makes an install reproducible; HTTPS only protects the transfer.

Sources: `tools/mkpool.py --from DIR` takes the `.trtp` files in a directory (local development), `--releases` takes the `.trtp` release assets of every repo listed in `packages.list` (one `owner/repo` per line; set `GH_TOKEN`, anonymous API calls are rate limited). Every package is checked with `tools/trtp.py` and must be named `NAME-VERSION.trtp`. The tracked `base.list` in the root of this repo holds only `NAME VERSION` lines (the source of truth for the base system); the build adds the hashes and fails when a listed version is not in the pool. An existing output directory is replaced, but only if it is empty or already a pool. `tools/test_pool.py` tests all of this.

## Publishing
Locally: `python3 tools/mkpool.py --from DIR` writes `pool/` (untracked) and `python3 tools/serve.py` serves it at http://localhost:8000/pool/ next to `boot/`.
On GitHub, `.github/workflows/pages.yml` runs the two test files, copies the entry files and `boot/` into `_site`, builds `_site/pool` from the release assets and deploys `_site` with the Pages artifact flow, so a deploy always replaces the whole site and the pool is rebuilt from every release asset, old versions included. It needs the repo's Pages source set to "GitHub Actions"; until then it only runs by hand and Pages still publishes the root of `main` without a pool. A package repo can trigger a redeploy with a `repository_dispatch` event of type `package-released`.
