"""Run from a trusted tree. Never install packages or execute an unpinned checkout."""

import subprocess, sys, os, hashlib, json, re, tempfile
from pathlib import Path


def check(root):
    if sys.version_info < (3, 10):
        raise RuntimeError("Python >=3.10 required")
    import sqlite3, zlib

    if (root / "VERSION").read_text().strip() != "6.0.0-rc1+operators.1":
        raise RuntimeError("wrong version")
    files = json.loads((root / "manifest.json").read_text())
    for name, digest in files.items():
        p = root / name
        if (
            not p.resolve().is_relative_to(root.resolve())
            or hashlib.sha256(p.read_bytes()).hexdigest() != digest
        ):
            raise RuntimeError(name)
    for p in root.rglob("*.py"):
        if ".git" not in p.parts and p.relative_to(root).as_posix() not in files:
            raise RuntimeError("unlisted source " + str(p))


if __name__ == "__main__":
    root = Path(__file__).resolve().parent
    if len(sys.argv) > 1:
        repo, commit, dest = sys.argv[1:]
        if not re.fullmatch("[a-f0-9]{40}", commit):
            raise SystemExit("supply trusted full commit")
        root = Path(dest).resolve()
        subprocess.run(
            ["git", "clone", "--no-checkout", "--", repo, str(root)], check=True
        )
        subprocess.run(["git", "checkout", "--detach", commit], cwd=root, check=True)
    check(root)
    subprocess.run(
        [sys.executable, "-BE", "-m", "harness", "ARITHMOS CHECK"], cwd=root, check=True
    )
