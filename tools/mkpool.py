#!/usr/bin/env python3
"""Builds the package pool (layout: docs/packages.md) from .trtp files. Usage: mkpool.py [--from DIR]... [--releases] [--out pool]
--from DIR      take every *.trtp in DIR (repeatable)
--releases      also take the *.trtp release assets of every repo in packages.list (GH_TOKEN raises the API rate limit)
Checks every package, writes index.json and base.list (base.list of the repo with a sha256 added to each line)
and fails when a package listed in base.list is missing."""
import argparse, hashlib, json, os, pathlib, shutil, sys, tempfile, urllib.error, urllib.request
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import trtp

ROOT = pathlib.Path(__file__).resolve().parent.parent

def lines(path):
    """Non-empty, non-comment lines of a list file, split on whitespace."""
    return [l.split() for l in pathlib.Path(path).read_text().splitlines() if l.strip() and not l.lstrip().startswith("#")]

def api(url):
    req = urllib.request.Request(url, headers={"Accept": "application/vnd.github+json", **({"Authorization": "Bearer " + os.environ["GH_TOKEN"]} if os.environ.get("GH_TOKEN") else {})})
    try:
        return urllib.request.urlopen(req, timeout=60)
    except urllib.error.HTTPError as e:
        sys.exit(f"{url}: HTTP {e.code}" + (" (set GH_TOKEN: anonymous API calls are rate limited)" if e.code in (403, 429) else ""))

def fetch_releases(dest):
    for (repo,) in lines(ROOT / "packages.list"):
        page = 1
        while True:
            with api(f"https://api.github.com/repos/{repo}/releases?per_page=100&page={page}") as r:
                releases = json.load(r)
            for rel in releases:
                for a in rel["assets"]:
                    if a["name"].endswith(".trtp"):
                        with api(a["browser_download_url"]) as src, open(dest / a["name"], "wb") as out:
                            shutil.copyfileobj(src, out)
            if len(releases) < 100:
                break
            page += 1

def build(files, out, base_src):
    index, blobs, errors = {}, {}, []
    for f in sorted(files, key=lambda p: p.name):
        try:
            meta = trtp.check(f)
        except Exception as e:
            errors.append(f"{f.name}: {e}"); continue
        n, v = meta["name"], meta["version"]
        if f.name != f"{n}-{v}.trtp":
            errors.append(f"{f.name}: file name must be {n}-{v}.trtp"); continue
        blob = f.read_bytes()
        if f.name in blobs and blobs[f.name] != blob:
            errors.append(f"{f.name}: two different files with this name"); continue
        blobs[f.name] = blob
        entry = {"file": f.name, "sha256": hashlib.sha256(blob).hexdigest(), "size": len(blob)}
        if meta.get("early"):
            entry["early"] = True
        index.setdefault(n, {})[v] = entry
    base = []
    for row in lines(base_src):
        if len(row) != 2:
            errors.append(f"base.list: want 'name version', got {' '.join(row)!r}"); continue
        name, version = row
        e = index.get(name, {}).get(version)
        if e is None:
            errors.append(f"base.list: {name} {version} is not in the pool")
        else:
            base.append(f"{name} {version} {e['sha256']}")
    if errors:
        sys.exit("\n".join(errors))
    if out.exists():
        if any(out.iterdir()) and not (out / "index.json").exists():
            sys.exit(f"{out} exists and is not a pool; refusing to delete it")
        shutil.rmtree(out)
    out.mkdir(parents=True)
    for name, blob in blobs.items():
        (out / name).write_bytes(blob)
    (out / "index.json").write_text(json.dumps({"format": 1, "packages": index}, indent=1, sort_keys=True) + "\n")
    (out / "base.list").write_text("".join(l + "\n" for l in base))
    return index, base

def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--from", dest="dirs", action="append", default=[], type=pathlib.Path)
    ap.add_argument("--releases", action="store_true")
    ap.add_argument("--out", type=pathlib.Path, default=ROOT / "pool")
    ap.add_argument("--base", type=pathlib.Path, default=ROOT / "base.list")
    a = ap.parse_args()
    tmp = pathlib.Path(tempfile.mkdtemp())
    if a.releases:
        fetch_releases(tmp)
    files = list(tmp.glob("*.trtp")) + [f for d in a.dirs for f in sorted(d.glob("*.trtp"))]
    index, base = build(files, a.out, a.base)
    shutil.rmtree(tmp)
    print(f"{a.out}: {sum(len(v) for v in index.values())} package files, {len(base)} in base.list")

if __name__ == "__main__":
    main()
