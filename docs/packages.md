covers: `tools/trtp.py` `tools/test_trtp.py`

# Packages (.trtp)
Design: no scripts, so a package is only files. Not implemented yet: the pool builder, the boot-menu installer and the `trtp` command inside the OS. Today only `tools/trtp.py` exists; it is the reference for what a valid package is, and the installers must accept and refuse exactly what it does.

## File format
`NAME-VERSION.trtp` is an uncompressed tar with exactly two regular files, in this order:
- `meta.json` first, so a stream reader can stop after it. A JSON object with `name` (`[a-z0-9][a-z0-9_.+-]*`), `version` (Linux-style `X.Y.Z`, so a file name splits at its last `-`), optionally `early` (boolean, default false) and `format` (integer, default 1, only 1 exists). Unknown keys are ignored, so later fields (dependencies, an ABI version) need no new format.
- `data`: a tar of the files, gzip-compressed (the name has no extension; an installer sniffs `1f 8b`, and an uncompressed tar is accepted too). It is installed relative to `/`.

`early: true` means the files go straight to OPFS instead of into the root image. It is for what is needed before the image can be mounted (the kernel core and the filesystem code). A package that needs both is split in two.

## Rules for `data` (it is untrusted: it is the whole attack surface)
Entries are regular files, directories and symlinks only (no hard links, devices, fifos). Paths are relative, with no empty, `.` or `..` part. No entry may lie below a symlink of the same package, and a file is not listed twice. Installers must also refuse to write through a symlink already on disk and to overwrite a file that belongs to another package. Owners are not stored (everything is root for now); modes are.

## tools/trtp.py
`trtp.py pack SRC NAME VERSION [--early] [-o OUT]` builds a package from a directory tree (reproducible: sorted, mtime 0, same bytes every time) and checks it. `info`, `list` and `check` read one. As a module: `pack`, `check` (returns the meta), `members` (the validated entries of `data`). `tools/test_trtp.py` runs the round trip and every rejection rule.
