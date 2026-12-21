"""Index scoped constraints and transformation candidates, using only prior sources."""

from pathlib import Path
import gzip, json, re, sqlite3, sys
from collections import Counter
from .deep_graph import load
from .semantic_learning import inline, paragraphs

OUT = Path("grounding")


def store(name, data):
    path = OUT / name
    raw = json.dumps(
        data, ensure_ascii=False, sort_keys=True, separators=(",", ":")
    ).encode()
    tmp = path.with_suffix(".part")
    tmp.write_bytes(
        gzip.compress(raw, compresslevel=4, mtime=0) if name.endswith(".gz") else raw
    )
    tmp.replace(path)


def read(name):
    return json.loads(gzip.decompress((OUT / name).read_bytes()))


IDENT = r"[A-Za-zΑ-ω][\w\x27]*"
binder = re.compile(
    r"[(\[{](" + IDENT + r"(?: +" + IDENT + r")*)\s*:\s*([^(){}\[\]\n]{1,150})[)\]}]"
)
properties = "Injective Surjective Bijective Monotone StrictMono Continuous Differentiable IsCompact CompleteSpace Convex Finite Fintype WellFounded Measurable Integrable IndepFun RegularSpace Symmetric Invariant Unique Nonempty IsClosed IsOpen LinearMap Isometry ConnectedSpace IsConnected".split()
quant = re.compile(
    r"(∀|∃!?|\\forall\b|\\exists\b)\s*("
    + IDENT
    + r")(?:\s*[:∈]\s*([^,;\n]{1,65}))?\s*[,;]"
)
argument = re.compile(r"(" + IDENT + r")\s*\(([^()]{1,90})\)")
relation = re.compile(r"(?<![:<>])=|≤|≥|\\leq?\b|\\geq?\b|<|>")


def extract(body, k):
    constraints = []
    trans = []
    bindings = []
    scopes = []
    if k == "lean":
        head = body.split(":=", 1)[0]
        names = set()
        for b in binder.finditer(head):
            ids, typ = b.groups()
            words = re.findall(IDENT, typ)
            deps = sorted(names.intersection(words))
            names.update(ids.split())
            bindings.append([b.start(), ids, typ, deps])
            if words and (set(words) & set(properties) or ids.startswith("h") and deps):
                constraints.append([b.start(), "declared_binder", typ, deps])
        parts = [(m.start(), m.group()) for m in re.finditer(r"[^\n]{3,450}", body)]
    else:
        parts = [
            (m.start(), next(x for x in m.groups() if x)) for m in inline.finditer(body)
        ]
    for offset, part in parts:
        bound = []
        for m in quant.finditer(part):
            kind, x, typ = m.groups()
            scopes.append([offset, m.start(), kind, x, typ, list(bound)])
            bound.append(x)
        if k == "tex":
            cue = body[max(0, offset - 55) : offset]
            if re.search(
                r"(?i)\b(?:assume|suppose|provided|given|if)\s*(?:that\s*)?$", cue
            ):
                constraints.append([offset, "explicit_fragment", part, bound])
        # Recognize equations of the form F(x) R F(T(x)) only on complete fragments.
        raw = part.strip().replace(r"\left", "").replace(r"\right", "")
        if k == "lean":
            raw = raw.split(":=")[0].split(":")[-1].strip()
        rs = list(relation.finditer(raw))
        if len(rs) != 1:
            continue
        r = rs[0]
        left = raw[: r.start()].strip()
        right = raw[r.end() :].strip()
        op = r[0]
        if op in (">", "≥", r"\ge", r"\geq"):
            left, right = right, left
        op = "eq" if op == "=" else "lt" if op in ("<", ">") else "le"
        a, b = argument.fullmatch(left), argument.fullmatch(right)
        if a and b and a[1] == b[1] and a[2] != b[2]:
            trans.append([offset, "same_map", op, a[1], a[2], b[2]])
        elif a and b and a[2] == b[2] and a[1] != b[1]:
            trans.append([offset, "pointwise", op, a[2], a[1], b[1]])
        if (
            op == "eq"
            and re.fullmatch(IDENT, left)
            and left not in re.findall(IDENT, right)
            and re.fullmatch(r"[A-Za-z0-9_ +*()-]+", right)
        ):
            trans.append([offset, "definition_candidate", op, left, right, None])
        # Repeated endpoint comparisons yield conditional bridges in later synthesis.
        if (
            left
            and right
            and all(
                re.fullmatch(r"[A-Za-zΑ-ω0-9_ +*()-]{1,75}", v) for v in (left, right)
            )
        ):
            trans.append([offset, "relation", op, None, left, right])
    return dict(
        context=constraints, binders=bindings, quantifiers=scopes, relations=trans
    )


def mine(path):
    rows = json.loads(gzip.decompress(Path("checkpoints/756.json.gz").read_bytes()))[
        "structural_traces"
    ]
    q = load("queue.json.gz")
    pending = set(q["unresolved"])
    assert len(pending) == 17705 and len(q["representatives"]) == 2017
    priority = [x["index"] for x in q["representatives"]]
    order = priority + sorted(pending - set(priority))
    db = sqlite3.connect("file:" + str(path) + "?mode=ro", uri=True)
    cache = sqlite3.connect(".nous/constraints.sqlite")
    cache.execute("create table if not exists fragments(k text primary key,v blob)")
    extra = paragraphs(path)
    counts = Counter()
    for start in range(0, len(order), 256):
        batch = {}
        with cache:
            for j in order[start : start + 256]:
                p, h, k, _ = rows[j]
                key = "c1:" + k + h
                hit = cache.execute(
                    "select v from fragments where k=?", (key,)
                ).fetchone()
                if hit:
                    rec = json.loads(gzip.decompress(hit[0]))
                else:
                    body = (
                        extra[h]
                        if h in extra
                        else db.execute(
                            "select body from blocks where hash=?", (h,)
                        ).fetchone()[0]
                    )
                    rec = extract(body, k)
                    cache.execute(
                        "insert into fragments values(?,?)",
                        (key, gzip.compress(json.dumps(rec).encode(), mtime=0)),
                    )
                batch[j] = rec
                counts.update(x[1] for x in rec["relations"])
                counts.update(x[1] for x in rec["context"])
                counts["quantifiers"] += len(rec["quantifiers"])
        store("constraints-%05d.json.gz" % start, batch)
    print(counts)


if __name__ == "__main__":
    mine(Path(sys.argv[1]))
