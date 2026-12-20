"""Experimental proof-producing relational composition over a supplied preorder."""

import ast, re
from .core import digest, probabilities


# Strict order is the strict part of the same preorder.
def compose(a, b):
    if a == "=":
        return b
    if b == "=":
        return a
    if a in ("<", "<=") and b in ("<", "<="):
        return "<" if "<" in (a, b) else "<="
    raise ValueError("incompatible relations")


def expression(node):
    if isinstance(node, ast.Name):
        return ("var", node.id)
    if isinstance(node, ast.Constant) and type(node.value) == int:
        return ("int", node.value)
    if isinstance(node, ast.UnaryOp) and isinstance(node.op, ast.USub):
        return ("neg", expression(node.operand))
    if isinstance(node, ast.BinOp) and type(node.op) in (ast.Add, ast.Sub, ast.Mult):
        return (type(node.op).__name__, expression(node.left), expression(node.right))
    raise ValueError("unsupported term")


def parse_simple(text):
    text = re.sub(r"\\leq?\b|≤", "<=", text)
    text = re.sub(r"\\geq?\b|≥", ">=", text)
    text = re.sub(r"\\(?:cdot|times)\b", "*", text)
    text = re.sub(r"\\[,;!]|\\(?:left|right)\b", " ", text)
    if not re.fullmatch(r"[a-zA-Z0-9_ +*()=<>\t\n-]+", text) or "==" in text:
        raise ValueError("syntax")
    node = ast.parse(re.sub(r"(?<![<>])=", "==", text.strip()), mode="eval").body
    if not isinstance(node, ast.Compare):
        raise ValueError("comparison")
    terms = [expression(x) for x in [node.left] + node.comparators]
    rel = [
        {ast.Lt: "<", ast.LtE: "<=", ast.Gt: ">", ast.GtE: ">=", ast.Eq: "="}[type(op)]
        for op in node.ops
    ]
    if any(">" in r for r in rel):
        if any("<" in r for r in rel):
            raise ValueError("direction")
        rel = [r.replace(">", "<") for r in reversed(rel)]
        terms.reverse()
    return terms, rel


def abstract_pair(x, y, bindings):
    if x[0] == y[0] and x[0] not in ("var", "int", "opaque"):
        return [x[0]] + [abstract_pair(a, b, bindings) for a, b in zip(x[1:], y[1:])]
    return bindings.setdefault((x, y), "?" + str(len(bindings)))


def compile_rule(rel):
    result = rel[0]
    steps = []
    for i, r in enumerate(rel[1:], 1):
        steps.append([result, r, compose(result, r)])
        result = steps[-1][-1]
    return dict(
        relations=rel,
        conclusion=result,
        steps=steps,
        stage="compiled_experimental",
        requires="same preorder, equality is identity, strict part induced by preorder",
        obligations="supply each adjacent comparison with its evidence and shared endpoints",
        failure="missing evidence, incompatible order or unsupported expression",
        success="eliminate interior terms by transitivity and substitution",
        transfer="any one typed preorder with these laws",
    )


def features(rel):
    return [
        "chain",
        "length=" + str(len(rel)),
        "strict=" + str("<" in rel),
        "start=" + rel[0],
        "end=" + rel[-1],
    ]


def candidates(rel, catalog):
    for k, rule in catalog.items():
        seq = rule["relations"]
        for j in range(len(rel) - len(seq) + 1):
            if seq == rel[j : j + len(seq)]:
                yield k, j


def execute(data, model):
    # A conditional derivation, not a certificate for user-supplied premises.
    if not data.get("order"):
        raise ValueError("order identifier required")
    terms, rel = parse(data["chain"])
    evidence = data["premises"]
    if len(evidence) != len(rel):
        raise ValueError("premises")
    for i, p in enumerate(evidence):
        ts, rs = (
            parse_opaque(p["statement"])
            if terms[0][0] == "opaque"
            else parse(p["statement"])
        )
        if (
            ts != terms[i : i + 2]
            or rs != rel[i : i + 1]
            or p["order"] != data["order"]
            or not p["source"]
        ):
            raise ValueError("premise mismatch; supply in normalized order")
    nodes = list(range(len(rel)))
    proof = []
    while len(rel) > 1:
        choices = list(candidates(rel, model["catalog"]))
        if not choices:
            break
        pi = probabilities(
            model["weights"], features(rel), sorted({k for k, i in choices})
        )
        k, i = max(choices, key=lambda item: pi[item[0]])
        rule = model["catalog"][k]
        n = len(rule["relations"])
        if compile_rule(rel[i : i + n]) != rule:
            raise ValueError("invalid schema")
        proof.append(
            dict(
                operator=k,
                dependencies=nodes[i : i + n],
                endpoints=[terms[i], terms[i + n]],
            )
        )
        nodes[i : i + n] = [len(evidence) + len(proof) - 1]
        del terms[i + 1 : i + n]
        rel[i : i + n] = [rule["conclusion"]]
    return dict(
        status="conditional" if len(rel) == 1 else "open",
        order=data["order"],
        proof=proof,
        residual=[terms, rel],
        assumptions=evidence,
    )


def dispatch_experimental(request):
    import gzip, json
    from pathlib import Path
    from .core import library
    from .logic import term, moves

    folder = Path(__file__).resolve().parents[1] / "semantic"
    if request.get("mode") == "status":
        return json.loads((folder / "summary.json").read_bytes())
    model = json.loads(gzip.decompress((folder / "experimental.json.gz").read_bytes()))
    mode = request["mode"]
    if mode == "chain":
        return execute(request, model)
    if mode == "imitation":
        k = request["language"]
        deps = request["dependencies"]
        ctx = [k, "deps=" + str(min(len(deps), 3))] + [
            "uses=" + t for t in sorted(set(deps))
        ]
        ctx.append("last=" + ",".join(request["prefix"][-2:]))
        return probabilities(model["imitation"], ctx, model["vocabulary"][k])
    if mode == "rewrite":
        ops = library(model["rewrites"])
        return [
            step
            for step in moves(term(request["term"]), request["domain"], ops)
            if step[0] in model["rewrites"]
        ]
    if mode == "catalog":
        return dict(chains=model["catalog"], rewrites=model["rewrites"])
    raise ValueError("experimental semantic mode")


def parse(text):
    try:
        return parse_simple(text)
    except (SyntaxError, KeyError, ValueError):
        pass
    return parse_opaque(text)


def parse_opaque(text):
    # Opaque endpoints require explicit evidence. Never evaluate TeX commands.
    normalized = re.sub(r"\\(?:leqslant|leq|le)\b|≤", "<=", text)
    normalized = re.sub(r"\\(?:geqslant|geq|ge)\b|≥", ">=", normalized)
    if re.search(
        r"[,;:&$#%!]|\\(?:iff|implies|forall|exists|land|lor|Longrightarrow|Rightarrow|in|neq|not|ne|begin|end|text)\b",
        normalized,
    ):
        raise ValueError("ambiguous expression")
    pieces = re.split(r"(<=|>=|=|<|>)", normalized)
    rel = pieces[1::2]
    if not rel:
        raise ValueError("no relation")
    terms = []
    for piece in pieces[::2]:
        piece = piece.strip()
        if not piece or not re.search("[a-zA-Z0-9]", piece):
            raise ValueError("empty endpoint")
        stack = []
        for char in piece:
            if char in "([{":
                stack.append(char)
            if char in ")]}" and (not stack or stack.pop() != "([{"[")]}".index(char)]):
                raise ValueError("nested relation")
        if stack:
            raise ValueError("unclosed endpoint")
        terms.append(("opaque", piece))
    if any(">" in r for r in rel):
        if any("<" in r for r in rel):
            raise ValueError("direction")
        terms.reverse()
        rel = [r.replace(">", "<") for r in reversed(rel)]
    return terms, rel
