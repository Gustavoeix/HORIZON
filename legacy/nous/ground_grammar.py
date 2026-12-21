"""Abduce sibling predicates that share explicit bound objects, preserving argument positions."""

from .ground_mining import read, store, OUT, IDENT
from .core import digest
from collections import defaultdict
import re


def learn():
    patterns = defaultdict(list)
    for path in sorted(OUT.glob("constraints-*.json.gz")):
        for j, record in read(path.name).items():
            names = {
                x for _, symbols, _, _ in record["binders"] for x in symbols.split()
            }
            predicates = []
            for pos, kind, typ, deps in record["context"]:
                if kind != "declared_binder" or not deps:
                    continue
                if not re.fullmatch(r"[\w.]+(?:\s+[\w\x27]+)+", typ):
                    continue
                name, *args = typ.split()
                if not name[0].isupper() or not set(args) <= names:
                    continue
                predicates.append((pos, name, args))
            for i, (pos, name, args) in enumerate(predicates):
                for b, other, ys in predicates[:i]:
                    if name == other or not set(ys) & set(args):
                        continue
                    table = {}

                    def var(x):
                        return table.setdefault(x, "?" + str(len(table)))

                    key = ((other, *map(var, ys)), (name, *map(var, args)))
                    patterns[key].append([int(j), b, pos])
    data = [
        dict(pair=key, origins=origins, stage="conjectural association")
        for key, origins in patterns.items()
    ]
    store("associations.json.gz", data)
    print(len(data))


if __name__ == "__main__":
    learn()
