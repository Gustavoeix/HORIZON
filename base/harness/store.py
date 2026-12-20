"""One serialized writer. Immutable branch prefixes and content-addressed deltas."""

import sqlite3, json, zlib, hashlib


def dump(x):
    return json.dumps(
        x, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False
    )


def sha(x):
    return hashlib.sha256(dump(json.loads(dump(x))).encode()).hexdigest()


def require(ok, msg="invalid transition"):
    if not ok:
        raise ValueError(msg)


class Store:
    def __init__(self, path):
        self.db = sqlite3.connect(path, timeout=15)
        self.db.executescript(
            """CREATE TABLE IF NOT EXISTS snapshots(branch TEXT,scope TEXT,n INTEGER,id TEXT,PRIMARY KEY(branch,scope,n));
  CREATE TABLE IF NOT EXISTS log(branch TEXT,n INTEGER,prev TEXT,id TEXT,body BLOB,PRIMARY KEY(branch,n));
  CREATE TABLE IF NOT EXISTS heads(branch TEXT PRIMARY KEY,n INTEGER,id TEXT);
  CREATE TABLE IF NOT EXISTS blobs(id TEXT PRIMARY KEY,body BLOB);"""
        )

    def put(self, x):
        k = sha(x)
        self.db.execute(
            "INSERT OR IGNORE INTO blobs VALUES(?,?)",
            (k, zlib.compress(dump(x).encode())),
        )
        return k

    def get(self, k):
        row = self.db.execute("SELECT body FROM blobs WHERE id=?", (k,)).fetchone()
        require(row, "missing blob")
        x = json.loads(zlib.decompress(row[0]))
        require(sha(x) == k, "corrupt blob")
        return x

    def replay(self, b, until=None):
        state = {}
        last = "6.0"
        n = 0
        events = []
        for i, p, k, raw in self.db.execute(
            "SELECT n,prev,id,body FROM log WHERE branch=? ORDER BY n", (b,)
        ):
            event = json.loads(zlib.decompress(raw))
            require(
                i == n + 1 and p == last and sha([i, p, event]) == k, "broken journal"
            )
            n, last = i, k
            if until is None or i <= until:
                state.update(event["set"])
                events.append(
                    dict(n=i, id=k, op=event["op"], changed=list(event["set"]))
                )
        require(
            self.db.execute("SELECT n,id FROM heads WHERE branch=?", (b,)).fetchone()
            == ((n, last) if n else None),
            "truncated journal",
        )
        require(until is None or 1 <= until <= n, "bad revision")
        return state, events

    def save(self, b, before, s, op, events):
        delta = {k: v for k, v in s.items() if before.get(k) != dump(v)}
        if not delta:
            return
        e = dict(op=op, set=delta)
        n = len(events) + 1
        p = events[-1]["id"] if events else "6.0"
        k = sha([n, p, e])
        self.db.execute(
            "INSERT INTO log VALUES(?,?,?,?,?)",
            (b, n, p, k, zlib.compress(dump(e).encode())),
        )
        self.db.execute("INSERT OR REPLACE INTO heads VALUES(?,?,?)", (b, n, k))
