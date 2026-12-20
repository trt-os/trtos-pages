#!/usr/bin/env python3
"""Tests for tools/mkpool.py: pool layout, hashes, early flag, base.list resolution and every refusal."""
import hashlib, json, pathlib, subprocess, sys, tempfile
HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import trtp

tmp = pathlib.Path(tempfile.mkdtemp())
failed = 0
def check(label, cond):
    global failed
    if not cond:
        failed += 1; print("FAIL", label)

def tree(name, files):
    d = tmp / "src" / name
    for rel, text in files.items():
        (d / rel).parent.mkdir(parents=True, exist_ok=True); (d / rel).write_text(text)
    return d

pk = tmp / "pk"; pk.mkdir()
(pk / "kernel-core-0.1.0.trtp").write_bytes(trtp.pack(tree("k", {"boot/k.js": "k"}), "kernel-core", "0.1.0", early=True))
(pk / "hello-1.0.0.trtp").write_bytes(trtp.pack(tree("h", {"bin/hello": "h"}), "hello", "1.0.0"))
(pk / "hello-1.1.0.trtp").write_bytes(trtp.pack(tree("h2", {"bin/hello": "h2"}), "hello", "1.1.0"))

def run(base_text, *extra, src=pk):
    base = tmp / "base.list"; base.write_text(base_text)
    out = tmp / "pool"
    r = subprocess.run([sys.executable, "-B", str(HERE / "mkpool.py"), "--from", str(src), "--base", str(base), "--out", str(out), *extra], capture_output=True, text=True)
    return r, out

r, out = run("# base\nkernel-core 0.1.0\nhello 1.1.0\n")
check("build succeeds", r.returncode == 0)
idx = json.loads((out / "index.json").read_text())
check("index has both hello versions", sorted(idx["packages"]["hello"]) == ["1.0.0", "1.1.0"])
e = idx["packages"]["kernel-core"]["0.1.0"]
check("early flag in index", e.get("early") is True and "early" not in idx["packages"]["hello"]["1.0.0"])
check("hash and size match the file", e["sha256"] == hashlib.sha256((out / e["file"]).read_bytes()).hexdigest() and e["size"] == (out / e["file"]).stat().st_size)
check("base.list resolved with hashes", (out / "base.list").read_text() == f"kernel-core 0.1.0 {e['sha256']}\nhello 1.1.0 {idx['packages']['hello']['1.1.0']['sha256']}\n")
r2, _ = run("kernel-core 0.1.0\nhello 1.1.0\n")
check("rebuild over an existing pool is identical", r2.returncode == 0 and json.loads((out / "index.json").read_text()) == idx)

r, _ = run("hello 9.9.9\n"); check("missing base package fails", r.returncode != 0 and "hello 9.9.9" in r.stderr)
r, _ = run("hello\n"); check("malformed base line fails", r.returncode != 0)
bad = tmp / "bad"; bad.mkdir()
(bad / "oops.trtp").write_bytes((pk / "hello-1.0.0.trtp").read_bytes())
r, _ = run("", src=bad); check("wrong file name fails", r.returncode != 0 and "must be hello-1.0.0.trtp" in r.stderr)
(bad / "oops.trtp").write_bytes(b"not a tar"); r, _ = run("", src=bad); check("garbage fails", r.returncode != 0)
keep = tmp / "keep"; keep.mkdir(); (keep / "mine.txt").write_text("x")
r = subprocess.run([sys.executable, "-B", str(HERE / "mkpool.py"), "--from", str(pk), "--base", str(tmp / "base.list"), "--out", str(keep)], capture_output=True, text=True)
check("refuses to delete a directory that is not a pool", r.returncode != 0 and (keep / "mine.txt").exists())
print("FAIL" if failed else "pool tests passed")
sys.exit(bool(failed))
