"""Consistent read-only export. A preexisting destination is never overwritten."""

import sqlite3, tempfile, os
from pathlib import Path
from .memory import Store


def migrate(source=".nous", target=".frontier"):
    src = Path(source) / "logos.sqlite"
    dst = Path(target) / "logos.sqlite"
    if dst.exists():
        return "existing"
    if not src.is_file():
        return "no v2 database"
    dst.parent.mkdir(parents=True, exist_ok=True)
    from contextlib import closing

    with tempfile.TemporaryDirectory(dir=dst.parent) as tmp:
        staged = Path(tmp) / "copy"
        with (
            closing(
                sqlite3.connect(src.resolve().as_uri() + "?mode=ro", uri=True)
            ) as inp,
            closing(sqlite3.connect(staged)) as out,
        ):
            inp.backup(out)
            if out.execute("pragma integrity_check").fetchone() != ("ok",):
                raise ValueError("SQLite integrity")
            db = Store(out)
            for (h,) in out.execute("select hash from blobs"):
                db.load(h)
            for (h,) in out.execute("select hash from refs"):
                db.load(h)
        try:
            os.link(staged, dst)
        except FileExistsError:
            return "existing"
    return "copied"
