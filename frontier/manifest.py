"""Check the reviewed manifest by default. Regeneration is always explicit."""
import argparse
import json
import subprocess
import sys
from tempfile import TemporaryDirectory
from pathlib import Path

from .praxis import ROOT, integrity


def check(root):
    expected = json.loads((root / "manifest.json").read_bytes())
    actual = integrity(root)
    if actual == expected:
        return 0
    for path in sorted(actual.keys() | expected.keys()):
        if path not in expected:
            print("missing digest:", path)
        elif path not in actual:
            print("obsolete digest:", path)
        elif actual[path] != expected[path]:
            print("stale digest:", path)
    print("Review all changes before running python -B -m frontier.manifest --write")
    return 1


def check_tree(tree):
    # Read the exact Git blobs, without checkout filters or executing snapshot code.
    with TemporaryDirectory() as tmp:
        root = Path(tmp)
        listing = subprocess.check_output(
            ["git", "ls-tree", "-rz", tree, "--", "manifest.json", "frontier", "horizon", "logos"],
            cwd=ROOT,
        )
        files = {}
        for entry in listing.split(b"\0"):
            if not entry:
                continue
            meta, path = entry.decode().split("\t", 1)
            if path != "manifest.json" and not path.endswith(".py"):
                continue
            mode, kind, oid = meta.split()
            if kind != "blob" or mode not in {"100644", "100755"}:
                raise ValueError(f"expected regular file: {path}")
            files[path] = oid
        blobs = subprocess.check_output(
            ["git", "cat-file", "--batch"], cwd=ROOT,
            input="".join(oid+"\n" for oid in files.values()).encode(),
        )
        pos = 0
        for path in files:
            end = blobs.index(b"\n", pos)
            size = int(blobs[pos:end].split()[-1])
            dest = root / path
            dest.parent.mkdir(parents=True, exist_ok=True)
            dest.write_bytes(blobs[end+1:end+1+size])
            pos = end+size+2
        return check(root)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--write", action="store_true")
    mode.add_argument("--staged", action="store_true")
    mode.add_argument("--commit")
    args = parser.parse_args()
    if args.write:
        data = json.dumps(integrity(), indent=2, sort_keys=True) + "\n"
        (ROOT / "manifest.json").write_bytes(data.encode())
        return 0
    if args.staged:
        return check_tree(subprocess.check_output(["git", "write-tree"], cwd=ROOT, text=True).strip())
    if args.commit:
        oid = subprocess.check_output(
            ["git", "rev-parse", "--verify", "--end-of-options", args.commit+"^{tree}"],
            cwd=ROOT, text=True,
        )
        return check_tree(oid.strip())
    return check(ROOT)


if __name__ == "__main__":
    sys.exit(main())
