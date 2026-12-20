import argparse, json, re
from . import runtime, engines


def parse(s):
    s = re.sub(r"^arithmos\s+", "", s.strip().lower()).rstrip(".")
    m = re.fullmatch(
        r"(?:init|inicialize o arithmos)(?:\s*(?:—|-|com)?\s*(sem|quatro|seis|[0-6]) (?:agents|subagentes))?",
        s,
    )
    if m:
        n = m[1] or "0"
        return "init", int({"sem": "0", "quatro": "4", "seis": "6"}.get(n, n))
    return {
        "persistence resume": "resume",
        "deep research": "deep",
        "autogenesis": "evolve",
    }.get(s, s), None


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("command")
    p.add_argument("data", nargs="?", default="{}")
    p.add_argument("-b", default="main")
    p.add_argument("--db", default="mission.sqlite")
    x = p.parse_args()
    op, n = parse(x.command)
    d = json.loads(x.data)
    if op == "check":
        out = engines.health()
    elif op == "outline":
        from .outline import solve
        from proofsearch import run, verify

        out = solve(runtime.execute(x.db, x.b, "outline-input", d), run, verify)

    elif op == "operator":
        from .math_operators.operator_cli import run
        if set(d) != {"kind", "input"}:
            p.error('operator data must contain kind and input')
        out = run(d["kind"], d["input"])
    elif op == "operator-plan":
        from .math_operators.plan_operator import apply
        if set(d) != {"plan", "request"}:
            p.error('operator-plan data must contain plan and request')
        out = apply(d["plan"], d["request"])
    elif op == "benchmark":
        from benchmarks.compare import compare

        out = compare()
    else:
        if n is not None:
            diag = engines.health()
            d["agents"] = n
        out = runtime.execute(x.db, x.b, op, d)
        if n is not None:
            out.update(diagnostics=diag, unavailable=n - out["limit"])
    print(json.dumps(out, ensure_ascii=False))
