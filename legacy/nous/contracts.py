"""Induce scoped unary and binary predicate schemas from indexed declarations.
Only a restricted first-order grammar is accepted. Every use requires source review.
"""

import gzip, json, re, sqlite3, sys
from pathlib import Path
from .consolidate import ROOT, save
from .core import digest
from .ground_rules import bind, fill, unknown

NAME = r"[A-Za-zΑ-ω][\w']*"
DECL = re.compile(r"^(?:private\s+|protected\s+)?(?:lemma|theorem)\s+[\w.\x27]+\s*")
PARAM = re.compile(r"\s*([({\[])\s*([\w' ]+?)\s*:\s*([^(){}\[\]]+?)\s*([)}\]])")


def predicate(text, names):
    text = text.strip()
    if re.fullmatch(r"[\w.]+(?:\s+" + NAME + r")+", text):
        head, *args = text.split()
        if head in names or not head[0].isupper():
            return
    elif re.fullmatch(NAME + r"\s*(?:⊆|=|≤|<|∈)\s*" + NAME, text):
        a, op, b = re.split("(⊆|=|≤|<|∈)", text)
        args = [a.strip(), b.strip()]
        head = {"⊆": "subset", "=": "eq", "≤": "le", "<": "lt", "∈": "member"}[op]
    else:
        return
    if set(args) <= names.keys():
        return [head] + [names[x] for x in args]


def declaration(raw):
    header, sep, _ = raw.strip().partition(":=")
    if not sep:
        return
    header = " ".join(header.split())
    start = DECL.match(header)
    if not start:
        return
    rest = header[start.end() :]
    names = {}
    guards = []
    premises = []
    while m := PARAM.match(rest):
        opening, labels, typ, closing = m.groups()
        if closing != {"(": ")", "[": "]", "{": "}"}[opening]:
            return
        rest = rest[m.end() :].strip()
        prop = predicate(typ, names)
        for name in labels.split():
            if name in names or name == "_":
                return
            if prop:
                if not name.startswith("h"):
                    return
                premises.append(prop)
            else:
                if name.startswith("h"):
                    return
                variable = "?v" + str(len(names))
                guards.append(
                    [
                        variable,
                        opening,
                        re.sub(NAME, lambda x: names.get(x[0], x[0]), typ),
                    ]
                )
                names[name] = variable
    if not rest.startswith(":") or not premises:
        return
    goal = predicate(rest[1:], names)
    if not goal or goal in premises:
        return
    return dict(target=goal, premises=premises, guards=guards)


def induce(path):
    db = sqlite3.connect("file:" + str(path) + "?mode=ro", uri=True)
    rows = json.loads(gzip.decompress((ROOT / "checkpoints/756.json.gz").read_bytes()))[
        "structural_traces"
    ]
    schemas = {}
    seen = set()
    queue = []
    for j, (paper, h, k, _) in enumerate(rows):
        if k != "lean" or h in seen:
            continue
        seen.add(h)
        raw = db.execute("select body from blocks where hash=?", (h,)).fetchone()[0]
        parsed = declaration(raw)
        if not parsed:
            queue.append(j)
            continue
        key = digest(parsed)
        schemas.setdefault(key, dict(**parsed, origins=[]))["origins"].append(j)
    save("contracts.json.gz", dict(schemas=schemas, unparsed=queue))
    print(len(schemas), len(queue))


def instantiate(schemas, goal, context):
    for key, rule in schemas.items():
        env = {}
        if not bind(rule["target"], goal, env):
            continue
        variants = [env]
        for pat in rule["premises"]:
            additions = {}
            for base in variants:
                if not unknown(fill(pat, base)):
                    continue
                for fact in context:
                    trial = base.copy()
                    if bind(pat, fact, trial):
                        additions[digest(trial)] = trial
            variants += list(additions.values())
        for mapping in variants:
            premises = [fill(t, mapping) for t in rule["premises"]]
            if unknown(premises):
                continue
            yield dict(
                operator="source:" + key,
                domain=["review_declaration", rule["origins"], rule["guards"], mapping],
                open=[x for x in premises if x not in context],
                explicit=[x for x in premises if x in context],
            )


if __name__ == "__main__":
    induce(Path(sys.argv[1]))
