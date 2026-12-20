"""Offline induction. No inference service, evaluation or solver calls."""

import gzip, json, math, re, sqlite3, sys, zlib
from collections import Counter, defaultdict
from pathlib import Path
from .grouping import save, out
from .core import update, digest
from .semantic import parse, compile_rule, features, candidates, abstract_pair
from .abstraction import infer


def paragraphs(path):
    result = {}
    manifest = json.loads(Path("checkpoints/manifest-756.json").read_text())
    for p in manifest:
        if p["id"] not in ("M376", "M499"):
            continue
        for f in p["files"]:
            if not f.endswith(".tex"):
                continue
            raw = (
                (path.parent / f)
                .read_text()
                .split(r"\begin{document}")[-1]
                .split(r"\end{document}")[0]
            )
            raw = re.sub(r"(?<!\\)%[^\n]*", "", raw)
            for para in re.split(r"\n\s*\n", raw):
                result[digest(" ".join(para.split()))] = para
    return result


inline = re.compile(r"\$([^$]{3,480})\$|\\\((.{3,480}?)\\\)|\\\[(.{3,480}?)\\\]", re.S)
laws = {
    "assoc": "assoc",
    "comm": "swap",
    "zero_add": "left",
    "add_zero": "right",
    "one_mul": "left",
    "mul_one": "right",
}


def mine(body, language):
    chains = []
    rules = []
    if language == "tex":
        for match in inline.finditer(body):
            frag = next(x for x in match.groups() if x)
            if not re.search("[=<>≤≥]|\\\\[lg]e", frag):
                continue
            try:
                terms, rel = parse(frag)
            except (SyntaxError, ValueError, KeyError, RecursionError):
                continue
            if len(rel) >= 2:
                chains.append([match.start(), terms, rel])
    else:
        for match in re.finditer(
            r"\b(?:rw|simp(?:a)?(?:\s+only)?)\s*\[([^\]]{1,300})\]", body
        ):
            names = [x.strip() for x in match[1].split(",")]
            for domain, native in [
                ("sum", {"add_assoc", "add_comm", "zero_add", "add_zero"}),
                ("product", {"mul_assoc", "mul_comm", "one_mul", "mul_one"}),
            ]:
                if len(names) < 2 or not set(names) <= native:
                    continue
                trace = [(laws.get(n, laws.get(n.split("_")[-1])), ()) for n in names]
                try:
                    a, b = infer(trace, domain)
                except ValueError:
                    continue
                if a != b:
                    rules.append(
                        dict(
                            offset=match.start(),
                            names=names,
                            pattern=a,
                            result=b,
                            source=domain,
                            trace=trace,
                            requires=sorted({n for n, p in trace}),
                        )
                    )
    return dict(chains=chains, rewrites=rules)


def learn(path):
    db = sqlite3.connect("file:" + str(path) + "?mode=ro", uri=True)
    rows = json.loads(gzip.decompress(Path("checkpoints/756.json.gz").read_bytes()))[
        "structural_traces"
    ]
    groups = json.loads(gzip.decompress((out / "groups.json.gz").read_bytes()))
    assert digest(rows) == groups["source"]
    extra = paragraphs(path)
    cache = sqlite3.connect(".nous/grounding.sqlite")
    cache.execute("create table if not exists fragments(id text primary key,data blob)")
    records = []
    vocab = defaultdict(set)
    for _, _, k, s in rows:
        vocab[k].update(s)
    for first in range(0, len(rows), 256):
        with cache:
            for p, h, k, s in rows[first : first + 256]:
                key = "v2:" + k + ":" + h
                hit = cache.execute(
                    "select data from fragments where id=?", (key,)
                ).fetchone()
                if hit:
                    record = json.loads(zlib.decompress(hit[0]))
                else:
                    body = extra.get(h)
                    if body is None:
                        body = db.execute(
                            "select body from blocks where hash=?", (h,)
                        ).fetchone()[0]
                    record = mine(body, k)
                    cache.execute(
                        "insert into fragments values(?,?)",
                        (key, zlib.compress(json.dumps(record).encode())),
                    )
                records.append(record)
    save("grounding.json.gz", records)
    print(
        "sources",
        sum(bool(x["chains"]) for x in records),
        sum(bool(x["rewrites"]) for x in records),
        flush=True,
    )
    return rows, records, groups, vocab


def fit(rows, records, groups, vocab):
    from functools import lru_cache
    from .logic import freeze

    classes = {j: c for c, ids in groups["clusters"].items() for j in ids}
    evidence = defaultdict(list)
    catalog = {}
    macros = {}
    examples = []
    patterns = {}
    for j, record in enumerate(records):
        for x in record["rewrites"]:
            macros[str(j)] = x
        for offset, terms, rel in record["chains"]:
            examples.append((j, rel))
            for size in range(2, min(4, len(rel)) + 1):
                for pos in range(len(rel) - size + 1):
                    seq = rel[pos : pos + size]
                    key = " ".join(seq)
                    catalog.setdefault(key, compile_rule(seq))
                    evidence[key].append((j, offset, pos))
                    chunk = freeze(terms[pos : pos + size + 1])
                    if key not in patterns:
                        patterns[key] = [chunk]
                    elif len(patterns[key]) == 1 and patterns[key][0] != chunk:
                        patterns[key].append(chunk)
    general = {}
    for key, pair in patterns.items():
        if len(pair) == 2:
            bindings = {}
            general[key] = [abstract_pair(x, y, bindings) for x, y in zip(*pair)]
    save(
        "derivations.json.gz",
        dict(evidence=evidence, anti_unification=general, conditional_rewrites=macros),
    )

    @lru_cache(8192)
    def expert(state):
        if len(state) == 1:
            return 0, None
        routes = []
        for key, pos in candidates(list(state), catalog):
            rule = catalog[key]
            nxt = (
                state[:pos]
                + (rule["conclusion"],)
                + state[pos + len(rule["relations"]) :]
            )
            cost, _ = expert(nxt)
            routes.append((1 + cost, key, pos, nxt))
        if not routes:
            return math.inf, None
        cost, key, pos, nxt = min(routes)
        return cost, (key, pos, nxt)

    w = {}
    demonstrations = []
    deferred = []
    for j, rel in sorted(examples, key=lambda pair: len(pair[1])):
        state = tuple(rel)
        if len(state) > 10:
            deferred.append(j)
            continue
        while len(state) > 1:
            cost, choice = expert(state)
            if not choice:
                break
            key, pos, nxt = choice
            actions = sorted({a for a, i in candidates(list(state), catalog)})
            demonstrations.append([j, state, actions, key, pos, cost])
            state = nxt
    for rate in (0.08, 0.03):
        for j, state, actions, key, pos, cost in demonstrations:
            update(w, features(state), actions, key, 1, rate)
    save("expert.json.gz", demonstrations)
    # Online contextual imitation, with one replay sample per 16 trajectories.
    progress = Path(".nous/semantic-progress.gz")
    source = digest([groups["source"], classes, "imitation-v1"])
    state = (
        json.loads(gzip.decompress(progress.read_bytes())) if progress.exists() else {}
    )
    if state.get("source") != source:
        state = dict(source=source, cursor=0, policy={}, observations=0)
    order = sorted(classes, key=lambda i: len(rows[i][3]))

    def imitate(j, rate):
        p, h, k, s = rows[j]
        deps = groups["dependencies"][j]
        types = sorted(set(groups["types"].get(d) or "unknown" for d in deps))
        ctx = [k, "deps=" + str(min(len(deps), 3))] + ["uses=" + t for t in types]
        actions = sorted(vocab[k])
        for i, a in enumerate(s):
            update(
                state["policy"],
                ctx + ["last=" + ",".join(s[max(0, i - 2) : i])],
                actions,
                a,
                1,
                rate,
            )

    for start in range(state["cursor"], len(order), 512):
        for idx, j in enumerate(order[start : start + 512], start):
            imitate(j, 0.012)
            if idx and idx % 16 == 0:
                imitate(order[(idx * 73 // 97) % idx], 0.004)
            state["observations"] += len(rows[j][3])
            state["cursor"] = idx + 1
        if not all(math.isfinite(v) for v in state["policy"].values()):
            raise ArithmeticError("weights")
        tmp = progress.with_suffix(".tmp")
        tmp.write_bytes(
            gzip.compress(json.dumps(state).encode(), compresslevel=1, mtime=0)
        )
        tmp.replace(progress)
    pending = [
        i for i, r in enumerate(records) if not r["chains"] and not r["rewrites"]
    ]
    unresolved = set(pending)
    reps = [
        next((i for i in ids if i in unresolved), None)
        for ids in groups["clusters"].values()
    ]
    gaps = Counter()
    for j in pending:
        gaps.update(set(rows[j][3]))
    save(
        "pending.json.gz",
        dict(
            unmapped=pending,
            representatives=[i for i in reps if i is not None],
            missing_by_action=gaps,
            over_budget=deferred,
            validation_required=list(catalog),
            inference_budget=0,
        ),
    )
    assert all(math.isfinite(v) for v in w.values())
    summary = dict(
        trajectories=len(rows),
        clusters=len(groups["clusters"]),
        chains=len(examples),
        grounded_sources=len(rows) - len(pending),
        pending=len(pending),
        operators=len(catalog),
        rewrites=len(macros),
        abstract_pairs=len(general),
        expert_steps=len(demonstrations),
        choice_steps=sum(len(x[2]) > 1 for x in demonstrations),
        operator_weights=len(w),
        imitation_weights=len(state["policy"]),
        observations=state["observations"],
        deferred=len(deferred),
    )
    save(
        "experimental.json.gz",
        dict(
            catalog=catalog,
            weights=w,
            imitation=state["policy"],
            vocabulary={k: sorted(v) for k, v in vocab.items()},
            source=source,
            rewrites=macros,
        ),
    )
    save("summary.json", summary)
    print(summary)


if __name__ == "__main__":
    fit(*learn(Path(sys.argv[1])))
