#!/usr/bin/env python3
"""Tests for tools/trtp.py: pack/check round trip, reproducible bytes, and every rule that must reject a hostile package."""
import gzip, io, json, pathlib, sys, tarfile, tempfile
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import trtp

def tar_of(entries):
    """entries: (name, kind, payload) -> uncompressed tar bytes."""
    out = io.BytesIO()
    with tarfile.open(fileobj=out, mode="w") as t:
        for name, kind, payload in entries:
            ti = tarfile.TarInfo(name); ti.type = kind
            if kind == tarfile.REGTYPE:
                ti.size = len(payload); t.addfile(ti, io.BytesIO(payload))
            else:
                ti.linkname = payload if kind in (tarfile.SYMTYPE, tarfile.LNKTYPE) else ""; t.addfile(ti)
    return out.getvalue()

def build(data_entries, meta=None, gz=True, order=("meta.json", "data")):
    inner = tar_of(data_entries)
    meta = {"name": "p", "version": "1.0.0"} if meta is None else meta
    parts = {"meta.json": json.dumps(meta).encode(), "data": gzip.compress(inner) if gz else inner}
    return tar_of([(n, tarfile.REGTYPE, parts[n]) for n in order])

tmp = pathlib.Path(tempfile.mkdtemp())
failed = 0
def expect(label, blob, ok):
    global failed
    f = tmp / "x.trtp"; f.write_bytes(blob)
    try:
        trtp.check(f); good = True
    except trtp.PackageError:
        good = False
    if good != ok:
        failed += 1; print(f"FAIL {label}: expected {'accept' if ok else 'reject'}")

# round trip through pack(), reproducible
src = tmp / "src"; (src / "bin").mkdir(parents=True); (src / "bin/hello").write_text("x"); (src / "bin/hello").chmod(0o755)
(src / "bin/hi").symlink_to("hello")
a, b = trtp.pack(src, "hello", "1.2.3", early=True), trtp.pack(src, "hello", "1.2.3", early=True)
if a != b: failed += 1; print("FAIL pack is not reproducible")
(tmp / "h.trtp").write_bytes(a)
meta = trtp.check(tmp / "h.trtp")
if meta != {"format": 1, "name": "hello", "version": "1.2.3", "early": True}: failed += 1; print("FAIL meta", meta)
got = {n: ti.mode for n, ti in trtp.members(tmp / "h.trtp")}
if sorted(got) != ["bin", "bin/hello", "bin/hi"] or got["bin/hello"] != 0o755: failed += 1; print("FAIL members", got)

R, D, S = tarfile.REGTYPE, tarfile.DIRTYPE, tarfile.SYMTYPE
expect("plain", build([("a", R, b"1")]), True)
expect("uncompressed data", build([("a", R, b"1")], gz=False), True)
expect("unknown meta key ignored", build([("a", R, b"1")], {"name": "p", "version": "1.0.0", "depends": ["q"]}), True)
expect("absolute path", build([("/etc/passwd", R, b"1")]), False)
expect("dotdot", build([("a/../../b", R, b"1")]), False)
expect("dot part", build([("./a", R, b"1")]), False)
expect("device node", build([("dev", tarfile.CHRTYPE, b"")]), False)
expect("hard link", build([("a", R, b"1"), ("b", tarfile.LNKTYPE, "a")]), False)
expect("through symlink", build([("l", S, "/etc"), ("l/passwd", R, b"1")]), False)
expect("duplicate file", build([("a", R, b"1"), ("a", R, b"2")]), False)
expect("file then directory", build([("a", R, b"1"), ("a", D, b"")]), False)
expect("directory then file", build([("a", D, b""), ("a", R, b"1")]), False)
expect("symlink then directory", build([("a", S, "b"), ("a", D, b"")]), False)
expect("two directories of the same name", build([("a", D, b""), ("a", D, b"")]), True)
expect("meta not first", build([("a", R, b"1")], order=("data", "meta.json")), False)
expect("extra outer member", build([("a", R, b"1")], order=("meta.json", "data", "meta.json")), False)
expect("bad version", build([("a", R, b"1")], {"name": "p", "version": "1.0"}), False)
expect("bad name", build([("a", R, b"1")], {"name": "../p", "version": "1.0.0"}), False)
expect("early not bool", build([("a", R, b"1")], {"name": "p", "version": "1.0.0", "early": "yes"}), False)
expect("unknown format", build([("a", R, b"1")], {"name": "p", "version": "1.0.0", "format": 2}), False)
expect("meta not object", build([("a", R, b"1")], []), False)
print("FAIL" if failed else "trtp tests passed")
sys.exit(bool(failed))
