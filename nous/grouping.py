"""Group proof control flow before inspecting source fragments."""

import gzip, json, sqlite3, sys
from collections import Counter, defaultdict
from pathlib import Path
from .core import digest

out = Path("semantic")


def save(name, obj):
    path = out / name
    raw = json.dumps(
        obj, sort_keys=True, ensure_ascii=False, separators=(",", ":")
    ).encode()
    tmp = path.with_suffix(".tmp")
    tmp.write_bytes(gzip.compress(raw, mtime=0) if name.endswith(".gz") else raw)
    tmp.replace(path)


def group(path):
    db = sqlite3.connect(f"file:{path}?mode=ro", uri=True)
    data = json.loads(gzip.decompress(Path("checkpoints/756.json.gz").read_bytes()))
    rows = data["structural_traces"]
    assert len(rows) == 24749 and len({digest(r) for r in rows}) == len(rows)
    edges = defaultdict(set)
    for paper, src, dst in db.execute("select paper,src,dst from edges"):
        edges[paper, src].add(dst)
    kinds = dict(db.execute("select hash,kind from blocks"))
    groups = defaultdict(list)
    freq = Counter()
    graphs = []
    for j, (p, h, k, s) in enumerate(rows):
        deps = sorted(edges[p, h])
        graphs.append(deps)
        signature = [
            k,
            min(5, len(s).bit_length()),
            min(2, len(deps)),
            any(a in s for a in ["cases", "split", "by_cases", "induct", "induction"]),
            len(set(s)) * 2 >= len(s),
        ]
        groups[digest(signature)[:16]].append(j)
        freq.update(set(zip(s, s[1:])))

    def rank(j):
        s = rows[j][3]
        return sum(1 / freq[t] for t in set(zip(s, s[1:]))) / (len(s) ** 0.5) + len(
            graphs[j]
        ) / (len(s) + 1)

    clusters = {k: sorted(v, key=rank, reverse=True) for k, v in groups.items()}
    save(
        "groups.json.gz",
        dict(
            clusters=clusters,
            dependencies=graphs,
            types={d: kinds.get(d) for ds in graphs for d in ds},
            patterns=freq.most_common(),
            source=digest(rows),
        ),
    )
    print(
        len(groups), sum(h not in kinds for p, h, k, s in rows), sum(map(len, graphs))
    )


if __name__ == "__main__":
    group(sys.argv[1])
