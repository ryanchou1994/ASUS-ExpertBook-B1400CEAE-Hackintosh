#!/usr/bin/env python3
"""Download the third-party components listed in manifest/components.json.

This repository does not redistribute any third-party driver or firmware.
Each file is fetched from its upstream project's release page, or from a file
at a fixed tag or commit, and checked against the SHA-256 recorded in the manifest.

Usage:
    python3 scripts/fetch_components.py --out <download-dir>
    python3 scripts/fetch_components.py --out <download-dir> --only lilu,opencore
    python3 scripts/fetch_components.py --out <download-dir> --include-post-install

Options:
    --manifest PATH         manifest file (default: manifest/components.json next to this script)
    --out DIR               where downloads are stored (required)
    --only a,b,c            fetch only these component ids
    --include-post-install  also fetch the installers used after macOS is installed
    --print-hashes          maintainer mode: print the SHA-256 of each download instead of
                            failing when the manifest has no hash yet

Only the Python standard library is used.
"""
import argparse
import hashlib
import json
import os
import sys
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
DEFAULT_MANIFEST = os.path.join(HERE, "..", "manifest", "components.json")


def sha256_of(path):
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def download(url, dest):
    tmp = dest + ".part"
    req = urllib.request.Request(url, headers={"User-Agent": "fetch-components"})
    with urllib.request.urlopen(req, timeout=120) as resp, open(tmp, "wb") as fh:
        while True:
            chunk = resp.read(1 << 20)
            if not chunk:
                break
            fh.write(chunk)
    os.replace(tmp, dest)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--manifest", default=DEFAULT_MANIFEST)
    ap.add_argument("--out", required=True)
    ap.add_argument("--only", default="")
    ap.add_argument("--include-post-install", action="store_true")
    ap.add_argument("--print-hashes", action="store_true")
    args = ap.parse_args()

    with open(args.manifest, "r", encoding="utf-8") as fh:
        manifest = json.load(fh)
    only = {x.strip() for x in args.only.split(",") if x.strip()}
    os.makedirs(args.out, exist_ok=True)

    ok = skipped = failed = 0
    manual = []
    for comp in manifest["components"]:
        cid = comp["id"]
        if only and cid not in only:
            continue
        if comp.get("stage") == "post-install" and not args.include_post_install and not only:
            skipped += 1
            continue
        if comp["source"] == "manual":
            manual.append(comp)
            continue
        dest = os.path.join(args.out, comp["file"])
        want = comp.get("sha256", "")
        if os.path.exists(dest) and want and sha256_of(dest) == want:
            print(f"ok      {cid}: already downloaded")
            ok += 1
            continue
        print(f"fetch   {cid}: {comp['url']}")
        try:
            download(comp["url"], dest)
        except Exception as exc:  # network errors, 404, ...
            print(f"FAILED  {cid}: {type(exc).__name__}: {exc}")
            failed += 1
            continue
        got = sha256_of(dest)
        if not want:
            if args.print_hashes:
                print(f"hash    {cid}: {got}")
                ok += 1
            else:
                print(f"FAILED  {cid}: manifest has no sha256 for this file (got {got})")
                failed += 1
            continue
        if got != want:
            os.replace(dest, dest + ".mismatch")
            print(f"FAILED  {cid}: sha256 mismatch (want {want}, got {got}); kept as {comp['file']}.mismatch")
            failed += 1
            continue
        print(f"ok      {cid}: sha256 verified")
        ok += 1

    for comp in manual:
        print(f"manual  {comp['id']}: {comp['how']}")
    print(f"done: {ok} ok, {failed} failed, {len(manual)} manual, {skipped} post-install skipped")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
