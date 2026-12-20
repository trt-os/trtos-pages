#!/usr/bin/env python3
"""Reference packer and checker for .trtp packages (format: docs/packages.md).
Usage: trtp.py pack SRC_DIR NAME VERSION [--early] [-o OUT] | info FILE | list FILE | check FILE
Importable: pack(), check() (returns the meta dict), members() (yields the validated entries of data)."""
import argparse, gzip, io, json, pathlib, re, sys, tarfile

NAME = re.compile(r"^[a-z0-9][a-z0-9_.+-]*$")
VERSION = re.compile(r"^\d+\.\d+\.\d+$")  # Linux-style X.Y.Z

class PackageError(Exception):
    pass

def _ti(name, size=0, mode=0o644, kind=tarfile.REGTYPE, link=""):
    ti = tarfile.TarInfo(name)
    ti.size, ti.mode, ti.type, ti.linkname, ti.mtime = size, mode, kind, link, 0
    ti.uid = ti.gid = 0
    ti.uname = ti.gname = ""
    return ti

def pack(src, name, version, early=False):
    """Bytes of a .trtp holding the tree under src (reproducible: sorted, mtime 0, owner root)."""
    meta = {"format": 1, "name": name, "version": version}
    if early:
        meta["early"] = True
    src = pathlib.Path(src)
    raw = io.BytesIO()
    with gzip.GzipFile(fileobj=raw, mode="wb", mtime=0) as gz, tarfile.open(fileobj=gz, mode="w", format=tarfile.GNU_FORMAT) as inner:
        for p in sorted(src.rglob("*")):
            rel = p.relative_to(src).as_posix()
            mode = p.lstat().st_mode & 0o7777
            if p.is_symlink():
                inner.addfile(_ti(rel, mode=mode, kind=tarfile.SYMTYPE, link=str(p.readlink())))
            elif p.is_dir():
                inner.addfile(_ti(rel, mode=mode, kind=tarfile.DIRTYPE))
            elif p.is_file():
                data = p.read_bytes()
                inner.addfile(_ti(rel, len(data), mode), io.BytesIO(data))
            else:
                raise PackageError(f"{rel}: not a file, directory or symlink")
    data = raw.getvalue()
    meta_b = (json.dumps(meta, indent=1) + "\n").encode()
    out = io.BytesIO()
    with tarfile.open(fileobj=out, mode="w", format=tarfile.GNU_FORMAT) as outer:
        outer.addfile(_ti("meta.json", len(meta_b)), io.BytesIO(meta_b))  # first, so a stream reader can stop after it
        outer.addfile(_ti("data", len(data)), io.BytesIO(data))
    return out.getvalue()

def read_meta(path):
    with tarfile.open(path, "r:") as outer:
        names = outer.getnames()
        if names != ["meta.json", "data"]:
            raise PackageError(f"outer tar must hold exactly meta.json then data, got {names}")
        try:
            meta = json.load(outer.extractfile("meta.json"))
        except ValueError as e:
            raise PackageError(f"meta.json: {e}")
    if not isinstance(meta, dict):
        raise PackageError("meta.json must be an object")
    if not isinstance(meta.get("name"), str) or not NAME.match(meta["name"]):
        raise PackageError(f"bad name {meta.get('name')!r}")
    if not isinstance(meta.get("version"), str) or not VERSION.match(meta["version"]):
        raise PackageError(f"bad version {meta.get('version')!r} (want X.Y.Z)")
    if "early" in meta and not isinstance(meta["early"], bool):
        raise PackageError("early must be true or false")
    if meta.get("format", 1) != 1:
        raise PackageError(f"unsupported format {meta['format']!r}")
    return meta  # unknown keys are ignored on purpose

def members(path):
    """Yield (name, TarInfo) for every entry of data after validating it; raises PackageError on the first bad one."""
    with tarfile.open(path, "r:") as outer:
        blob = outer.extractfile("data").read()
    if blob[:2] == b"\x1f\x8b":
        blob = gzip.decompress(blob)
    links, seen = set(), {}
    with tarfile.open(fileobj=io.BytesIO(blob), mode="r:") as inner:
        for ti in inner:
            n = ti.name.rstrip("/")
            parts = n.split("/")
            if not n or n.startswith("/") or "\0" in n or any(p in ("", ".", "..") for p in parts):
                raise PackageError(f"{ti.name!r}: path must be relative, without . or .. parts")
            if ti.type not in (tarfile.REGTYPE, tarfile.AREGTYPE, tarfile.DIRTYPE, tarfile.SYMTYPE):
                raise PackageError(f"{n}: only files, directories and symlinks are allowed")
            for i in range(1, len(parts)):
                if "/".join(parts[:i]) in links:
                    raise PackageError(f"{n}: goes through the symlink {'/'.join(parts[:i])}")
            if n in seen and not (ti.isdir() and seen[n]):
                raise PackageError(f"{n}: listed twice")  # two directories of the same name are fine
            seen[n] = ti.isdir()
            if ti.issym():
                links.add(n)
            yield n, ti

def check(path):
    meta = read_meta(path)
    for _ in members(path):
        pass
    return meta

def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("pack"); p.add_argument("src"); p.add_argument("name"); p.add_argument("version")
    p.add_argument("--early", action="store_true"); p.add_argument("-o")
    for c in ("info", "list", "check"):
        sub.add_parser(c).add_argument("file")
    a = ap.parse_args()
    try:
        if a.cmd == "pack":
            out = pathlib.Path(a.o or f"{a.name}-{a.version}.trtp")
            out.write_bytes(pack(a.src, a.name, a.version, a.early))
            check(out)
            print(out)
        elif a.cmd == "info":
            print(json.dumps(read_meta(a.file), indent=1))
        elif a.cmd == "list":
            for n, ti in members(a.file):
                print(f"{ti.mode:04o} {n}{'/' if ti.isdir() else ''}{' -> ' + ti.linkname if ti.issym() else ''}")
        else:
            m = check(a.file)
            print(f"ok {m['name']} {m['version']}")
    except (PackageError, tarfile.TarError, OSError) as e:
        sys.exit(f"{a.file if a.cmd != 'pack' else a.src}: {e}")

if __name__ == "__main__":
    main()
