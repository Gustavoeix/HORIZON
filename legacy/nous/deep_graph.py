"""Conservative fragment parsing. Every link is a candidate until source review."""

import gzip, json, re, sqlite3, sys
from pathlib import Path
from collections import Counter
from .core import digest
from .semantic_learning import paragraphs, inline
from .semantic import parse
from .semantic_evolution import read

OUT = Path("deep")


def save(name, obj):
    target = OUT / name
    data = json.dumps(
        obj, ensure_ascii=False, sort_keys=True, separators=(",", ":")
    ).encode()
    temp = target.with_suffix(".part")
    temp.write_bytes(
        gzip.compress(data, compresslevel=4, mtime=0) if name.endswith(".gz") else data
    )
    temp.replace(target)


def load(name):
    return json.loads(gzip.decompress((OUT / name).read_bytes()))


TOK = re.compile(r"\\[A-Za-z]+|[A-Za-zΑ-ω][\w\u2080-\u2089\x27]*|\d+|:=|=>|->|\S")
BINARY = {
    "\\cup": "union",
    "∪": "union",
    "\\cap": "intersection",
    "∩": "intersection",
    "\\subseteq": "subset",
    "⊆": "subset",
    "\\in": "member",
    "∈": "member",
    "\\iff": "iff",
    "↔": "iff",
    "\\implies": "implies",
    "→": "implies",
    "\\land": "and",
    "∧": "and",
    "\\lor": "or",
    "∨": "or",
}
BIND = {"∀": "forall", "∃": "exists", "\\forall": "forall", "\\exists": "exists"}
SORT = {
    "union": "Set",
    "intersection": "Set",
    "subset": "Prop",
    "member": "Prop",
    "iff": "Prop",
    "implies": "Prop",
    "and": "Prop",
    "or": "Prop",
}


def ast_of(text):
    tokens = TOK.findall(text)
    if not tokens:
        return ["unknown"]
    if len(tokens) > 128:
        return ["opaque", digest(tokens)]
    if tokens[0] in BIND and "," in tokens:
        index = tokens.index(",")
        return [BIND[tokens[0]], tokens[1:index], ast_of(" ".join(tokens[index + 1 :]))]
    depth = 0
    ops = []
    for j, t in enumerate(tokens):
        if t in ("(", "[", "{"):
            depth += 1
        elif t in (")", "]", "}"):
            depth -= 1
        elif t in BINARY and not depth:
            ops.append((j, BINARY[t]))
    relations = [pair for pair in ops if SORT[pair[1]] == "Prop"]
    if len(relations) == 1:
        ops = relations
    if len(ops) == 1 and not depth:
        j, op = ops[0]
        if 0 < j < len(tokens) - 1:
            return [op, ast_of(" ".join(tokens[:j])), ast_of(" ".join(tokens[j + 1 :]))]
    if len(tokens) == 1:
        return ["symbol", tokens[0]]
    if len(text) < 480 and re.search("[=<>≤≥]", text):
        try:
            terms, rels = parse(text)
            return ["comparison", rels, terms]
        except (SyntaxError, ValueError, KeyError, RecursionError):
            pass
    return ["opaque", digest(tokens)]


DECL = re.compile(
    r"(?m)^([ \t]*)(?:·\s*)?(have|let|suffices|obtain|set|induction|by_cases|by_contra|exact|show|apply|refine|constructor|intro|rcases)\b([^\n]*)"
)
ROLE = {
    "have": "lemma",
    "suffices": "reduce",
    "let": "define",
    "set": "define",
    "obtain": "witness",
    "induction": "induct",
    "by_cases": "split",
    "by_contra": "contradict",
    "exact": "conclude",
    "show": "goal",
    "apply": "backward",
    "refine": "backward",
    "constructor": "decompose",
    "intro": "hypothesis",
    "rcases": "decompose",
}
TEX = re.compile(
    r"(?i)\b(let|define|put|set|choose|suppose|assume|if|since|we claim|it suffices to show|therefore|thus|hence|we obtain|we have|we conclude)\s*(?:that\s*)?$"
)


def fragments(body, k):
    if k == "lean":
        for m in DECL.finditer(body):
            indent, word, tail = m.groups()
            value = tail.strip()
            role = ROLE[word]
            bound = None
            if word in (
                "have",
                "let",
                "set",
                "by_cases",
                "suffices",
                "by_contra",
                "intro",
                "obtain",
            ):
                name = re.match(r"([A-Za-zΑ-ω][\w\x27]*)\s*(?::|$)", value)
                if name:
                    bound = name[1]
                    value = value[name.end() :].lstrip("= ")
                    if not value:
                        value = "contextual_goal"
            if word == "induction" and " generalizing " in tail:
                role = "strengthen"
            yield m.start(), len(indent), role, bound, value
    else:
        for m in inline.finditer(body):
            value = next(x for x in m.groups() if x).strip()
            before = body[max(0, m.start() - 80) : m.start()]
            cue = TEX.search(before)
            word = cue[1].lower() if cue else ""
            role = "expression"
            bound = None
            if (
                word in ("let", "define", "set", "put", "choose")
                or ":=" in value
                or r"\coloneqq" in value
            ):
                definition = re.fullmatch(
                    r"([A-Za-z](?:_\w)?)\s*(?::=|=|\\coloneqq)\s*(.+)", value, re.S
                )
                if definition:
                    bound, value = definition.groups()
                    role = "define"
                else:
                    role = "construct"
            elif word in ("suppose", "assume", "if", "since"):
                role = "hypothesis"
            elif word == "it suffices to show":
                role = "reduce"
            elif word in ("thus", "therefore", "hence", "we conclude"):
                role = "conclude"
            elif word:
                role = "lemma"
            yield m.start(), 0, role, bound, value


def project(body, k):
    nodes = []
    env = {}
    stack = []
    uses = Counter()
    for offset, depth, role, name, value in fragments(body, k):
        if not value or len(value) > 2000:
            continue
        while stack and stack[-1][0] >= depth:
            stack.pop()
        env = {x: (d, i) for x, (d, i) in env.items() if d <= depth}
        tokens = set(TOK.findall(value))
        parents = sorted({i for x, (d, i) in env.items() if x in tokens})
        uses.update(parents)
        tree = ast_of(value.split(":=")[0] if k == "lean" and ":=" in value else value)
        sort = SORT.get(
            tree[0],
            "Prop" if tree[0] in ("forall", "exists", "comparison") else "unknown",
        )
        if role == "define" and name in tokens:
            role = "recursive"
        index = len(nodes)
        nodes.append(
            dict(
                offset=offset,
                role=role,
                sort=sort,
                tree=tree,
                inputs=parents,
                scope=stack[-1][1] if stack else None,
                binder=name,
            )
        )
        stack.append((depth, index))
        if name:
            env[name] = (depth, index)
    hits = []
    for i, n in enumerate(nodes):
        role = n["role"]
        tree = n["tree"]
        op = tree[0]
        if uses[i] and role in (
            "define",
            "lemma",
            "hypothesis",
            "witness",
            "split",
            "contradict",
            "reduce",
        ):
            hits.append([role, i])
        if role == "strengthen":
            hits.append([role, i])
        if (
            op in ("subset", "member")
            and tree[2][0] in ("union", "intersection")
            and (op == "member" or tree[2][0] == "intersection")
        ):
            hits.append([op + "_" + tree[2][0], i])
        if op == "subset" and tree[1][0] == "union":
            hits.append(["union_subset", i])
        if op == "iff":
            hits.append(["iff", i])
        if op == "implies":
            hits.append(["implies", i])
        if op in ("forall", "exists") and tree[1] and tree[2][0] != "unknown":
            hits.append([op, i])
        if (
            role == "decompose"
            and sum(1 for child in nodes[i + 1 : i + 5] if child["scope"] == i) >= 2
        ):
            hits.append(["branch", i])
    if k == "lean":
        bridges = {
            "le_antisymm": "antisymmetry",
            "Set.Subset.antisymm": "set_ext",
            "Set.ext": "set_ext",
            "funext": "fun_ext",
            "congrArg": "congruence",
            "Nat.strong_induction_on": "descent",
            "Nat.strongRecOn": "descent",
            "Finset.exists_max_image": "maximum",
            "Finset.exists_min_image": "minimum",
            "IsCompact.elim_finite_subcover": "compact_cover",
            "Classical.byContradiction": "contradict",
            "Equiv.injective": "injective",
            "Function.Injective.comp": "compose_injections",
            "Set.mem_union": "member_union",
            "Set.mem_inter_iff": "member_intersection",
            "Set.union_subset": "union_subset",
            "Set.subset_inter": "subset_intersection",
            "Set.indicator_of_mem": "indicator",
            "Set.subset_antisymm": "set_ext",
            "Nat.find_spec": "least",
            "Nat.find_min": "least",
            "Quotient.inductionOn": "quotient",
            "Set.Finite.induction_on": "finite_induction",
            "Finset.induction_on": "finite_induction",
            "Exists.choose_spec": "choice",
            "not_not.mp": "contradict",
            "Set.image_subset_iff": "adjunction",
            "Set.preimage_mono": "pullback",
            "Set.image_mono": "pushforward",
        }
        for m in re.finditer(
            r"(?<![\w.])(?:" + "|".join(map(re.escape, bridges)) + r")(?![\w.])", body
        ):
            name = m[0]
            if not re.search(
                r"\b(?:apply|exact|refine|using|have|rw|simp|simpa|by|intro|obtain)\b|:=",
                body[max(0, m.start() - 120) : m.start()],
            ):
                continue
            hits.append([bridges[name], len(nodes)])
            nodes.append(
                dict(
                    offset=m.start(),
                    role="reference",
                    sort="unknown",
                    tree=["constant", name],
                    inputs=[],
                    scope=None,
                    binder=None,
                )
            )
    return dict(nodes=nodes, hits=hits)


def build(path):
    rows = json.loads(gzip.decompress(Path("checkpoints/756.json.gz").read_bytes()))[
        "structural_traces"
    ]
    groups = read("groups.json.gz")
    assert digest(rows) == groups["source"]
    db = sqlite3.connect("file:" + str(path) + "?mode=ro", uri=True)
    cache = sqlite3.connect(".nous/deep.sqlite")
    cache.execute("create table if not exists graphs(k text primary key,v blob)")
    extra = paragraphs(path)
    counts = Counter()
    for start in range(0, len(rows), 256):
        graphs = []
        with cache:
            for j, (p, h, k, actions) in enumerate(rows[start : start + 256], start):
                key = "g2:" + k + h
                cached = cache.execute(
                    "select v from graphs where k=?", (key,)
                ).fetchone()
                if cached:
                    graph = json.loads(gzip.decompress(cached[0]))
                else:
                    body = (
                        extra[h]
                        if h in extra
                        else db.execute(
                            "select body from blocks where hash=?", (h,)
                        ).fetchone()[0]
                    )
                    graph = project(body, k)
                    cache.execute(
                        "insert into graphs values(?,?)",
                        (
                            key,
                            gzip.compress(json.dumps(graph).encode(), compresslevel=1),
                        ),
                    )
                counts.update(a for a, i in graph["hits"])
                graph.update(index=j, dependencies=groups["dependencies"][j])
                graphs.append(graph)
        save(f"graph-{start:05d}.json.gz", graphs)
    print(counts)


if __name__ == "__main__":
    build(Path(sys.argv[1]))
