"""ANAMNESIS content store, CHRONOS immutable parent-linked snapshots, KOSMOS index."""

import sqlite3, zlib, json, contextlib
from pathlib import Path
from logos.morphe import key, wire


class Store:
    def __init__(self, db):
        self.db = db

    def put(self, x):
        h = key(x)
        self.db.execute(
            "insert or ignore into blobs values(?,?)",
            (h, zlib.compress(wire(x).encode())),
        )
        return h

    def load(self, h):
        row = self.db.execute("select data from blobs where hash=?", (h,)).fetchone()
        if not row:
            raise KeyError(h)
        x = json.loads(zlib.decompress(row[0]))
        if key(x) != h:
            raise ValueError("integrity failure")
        return x

    def get(self, k, default=None):
        r = self.db.execute("select hash from refs where name=?", (k,)).fetchone()
        return self.load(r[0]) if r else default

    def set(self, k, x):
        self.db.execute("insert or replace into refs values(?,?)", (k, self.put(x)))

    def commit(self, mission, d, out, model, library):
        parent = self.get("head:" + mission)
        snap = dict(
            parent=parent,
            request=self.put(d),
            result=self.put(out),
            policy=self.put(model),
            library=self.put(library),
        )
        h = self.put(snap)
        self.set("head:" + mission, h)
        for a in out.get("attempts", []):
            for kind, pattern in [
                ("procedure", a["action"]),
                ("experiment", out.get("status")),
                ("source", d.get("source", "local")),
                ("family", d.get("family", "unclassified")),
            ]:
                self.db.execute(
                    "insert or ignore into idx values(?,?,?)", (kind, pattern, h)
                )
        return h

    def query(self, kind, pattern):
        return [
            r[0]
            for r in self.db.execute(
                "select snapshot from idx where kind=? and pattern=? order by rowid desc limit 20",
                (kind, pattern),
            )
        ]


@contextlib.contextmanager
def connect(root):
    path = Path(root)
    path.mkdir(parents=True, exist_ok=True)
    db = sqlite3.connect(path / "logos.sqlite", timeout=60)
    try:
        db.executescript(
            """CREATE TABLE IF NOT EXISTS blobs(hash TEXT PRIMARY KEY,data BLOB);
 CREATE TABLE IF NOT EXISTS refs(name TEXT PRIMARY KEY,hash TEXT);
 CREATE TABLE IF NOT EXISTS idx(kind TEXT,pattern TEXT,snapshot TEXT,PRIMARY KEY(kind,pattern,snapshot));"""
        )
        with db:
            db.execute("begin immediate")
            yield Store(db)
    finally:
        db.close()
