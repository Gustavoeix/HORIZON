"""Frozen, single-threaded comparison on Linux. Run as python -m benchmarks.admission.

Each solver receives identical JSON and must return an AXIOM-checkable witness.
Run all imports before forking one private, short-lived measurement at a time.
"""

import hashlib
import json
import os
import platform
import random
import resource
import signal
import sys
import time
from collections import defaultdict
from graphlib import TopologicalSorter
from pathlib import Path

for key in (
    "OMP_NUM_THREADS",
    "OPENBLAS_NUM_THREADS",
    "MKL_NUM_THREADS",
    "NUMEXPR_NUM_THREADS",
):
    os.environ[key] = "1"

import ortools
import scale
import sympy
import z3
from ortools.sat.python import cp_model
from sympy import QQ
from sympy.polys.matrices import DomainMatrix
from sympy.polys.rings import ring

from frontier.forge import explore_routes
from frontier.forge.ir import digest, wire
from horizon.prism import research, verify
from horizon.prism.structural import parse

CPU_MS = 200
WALL_MS = 1000
MEM_MIB = 1536
SEEDS = (211, 431, 661, 881, 1103)
REPEATS = 3
FAMILIES = (
    "cofactor",
    "coupled",
    "slopes",
    "mixed",
    "overlap",
    "alternatives",
    "direct",
)


def polynomial(family, rng):
    def term(c, *powers):
        return [c, list(powers)]

    if family == "slopes":
        # Unique affine law, with no supplied coefficients.
        slope = rng.sample(range(1, 20), 3)
        branches = []
        for _ in range(3):
            diag = rng.sample(range(2, 10), 3)
            offsets = rng.sample(range(1, 9), 3)
            eye = [[int(i == j) for j in range(3)] for i in range(3)]
            maps = [[[diag[i], *eye[i]], [offsets[i], 0, 0, 0]] for i in range(3)]
            cost = [[slope[i] * (diag[i] - 1), *eye[i]] for i in range(3)]
            cost.append([sum(a * b for a, b in zip(slope, offsets)), 0, 0, 0])
            branches.append({"next": maps, "cost": cost})
        return {
            "kind": "polynomial_path_sum",
            "degree": 4,
            "branches": branches,
            "initial": [1, 2, 3],
        }
    p = {"kind": "polynomial_orbit", "degree": 4, "maps": {}}
    if family == "cofactor":
        # The proposed parabola is part of the question. Its cofactors are hidden.
        a = rng.randint(1, 6)
        p.update(
            variables=["x", "y"],
            initial=[1, a],
            identity=[term(1, 0, 1), term(-a, 2, 0)],
        )
        for i, b in enumerate(rng.sample(range(1, 9), 3)):
            h = rng.randint(1, 4)
            p["maps"][str(i)] = [
                [term(1, 1, 0), term(b, 0, 0)],
                [
                    term(a, 2, 0),
                    term(2 * a * b, 1, 0),
                    term(a * b * b, 0, 0),
                    term(h, 1, 1),
                    term(-h * a, 3, 0),
                ],
            ]
    else:
        # Three coupled error coordinates rotate. No single error is inductive.
        slopes = rng.sample(range(2, 12), 3)
        unit = [[int(i == j) for i in range(4)] for j in range(4)]
        p.update(
            variables=list("xyzw"),
            initial=[1, *slopes],
            identity=[term(1, *unit[1]), term(-slopes[0], *unit[0])],
        )
        for j in (1, 2):
            t = rng.randint(1, 6)
            action = [[term(1, *unit[0]), term(t, 0, 0, 0, 0)]]
            for i, a in enumerate(slopes):
                src = (i + j) % 3
                action.append(
                    [
                        term(1, *unit[1 + src]),
                        term(a - slopes[src], *unit[0]),
                        term(a * t, 0, 0, 0, 0),
                    ]
                )
            p["maps"][str(j)] = action
    return p


def horn(family, rng):
    # Acyclic, positive instances. An explicit feasible choice defines the cap.
    rules, goals = [], []

    def rule(head, premises, cost):
        rules.append(
            {
                "id": str(len(rules)),
                "premises": premises,
                "conclusion": head,
                "cost": cost,
            }
        )

    if family == "mixed":
        cap = 0
        for i in range(18):
            x, y, g, h = (f"{s}{i}" for s in "xygh")
            goals.extend([g, h])
            w = rng.randint(1, 4)
            rule(x, ["s"], w)
            rule(g, ["s"], 9)
            rule(h, ["s"], 9)
            if i % 3 == 0:
                rule(y, ["s"], 2)
                rule(g, [x], 0)
                rule(h, [x, y], 0)
            else:
                if i % 3 == 1:
                    rule(y, ["s"], 2)
                else:
                    rule(y, [x], 2)
                rule(g, [x], 1)
                rule(h, [y, x], 1)
            cap += w + 2 + 2 * int(i % 3 != 0)
    else:
        prices = [rng.randint(1, 5) for _ in range(24)]
        sources = [f"x{i}" for i in range(len(prices))]
        for x, w in zip(sources, prices):
            rule(x, ["s"], w)
        cap = sum(prices)
        for i in range(48):
            g = f"g{i}"
            goals.append(g)
            rule(g, ["s"], 1 if family == "direct" else 9)
            rule(g, rng.sample(sources, 3), 1)
            if family == "alternatives":
                rule(g, rng.sample(sources, 2), 1)
            cap += 1
    rng.shuffle(rules)
    rng.shuffle(goals)
    return {
        "kind": "shared_horn_proof",
        "hypotheses": ["s"],
        "goals": goals,
        "rules": rules,
        "max_cost": cap,
    }


def cases():
    for family in FAMILIES:
        for seed in SEEDS:
            rng = random.Random(seed)
            p = (polynomial if family in FAMILIES[:3] else horn)(family, rng)
            yield f"{family}/{seed}", wire(p)


def algebra(p):
    """SymPy exact sparse multivariate division with growing generators, or QQ RREF."""
    if p["kind"] == "polynomial_path_sum":
        n = len(p["initial"])
        rows = []
        for branch in p["branches"]:
            eq = defaultdict(lambda: [0] * (n + 1))
            for i, f in enumerate(branch["next"]):
                eq[tuple(int(j == i) for j in range(n))][i] -= 1
                for c, *e in f:
                    eq[tuple(e)][i] += c
            for c, *e in branch["cost"]:
                eq[tuple(e)][n] += c
            rows.extend(eq.values())
        mat, pivots = DomainMatrix.from_list(rows, QQ).rref()
        assert pivots == tuple(range(n))
        law = []
        for j, row in enumerate(mat.to_list()[:n]):
            q = row[-1]
            if q:
                law.append(
                    [
                        int(q.numerator),
                        int(q.denominator),
                        *(int(i == j) for i in range(n)),
                    ]
                )
        return {
            "source": digest(p),
            "potential": law,
            "equations": [],
            "induction": [[] for b in p["branches"]],
            "conclusion": [[] for b in p["branches"]],
        }
    R, *xs = ring(",".join(p["variables"]), QQ)

    def read(poly):
        return R.from_dict({tuple(a): QQ(c) for c, a in poly})

    actions = [list(zip(xs, map(read, row))) for _, row in sorted(p["maps"].items())]
    equations = [read(p["identity"])]
    links = [[] for a in actions]
    trivial = [0] * len(xs)
    for f in equations:
        for j, a in enumerate(actions):
            q, r = f.compose(a).div(equations)
            link = [[i, str(c), list(e)] for i, g in enumerate(q) for e, c in g.items()]
            if r:
                link.append([len(equations), 1, trivial])
                equations.append(r)
            links[j].append(link)
    return {
        "source": digest(p),
        "equations": [[[str(c), list(e)] for e, c in f.items()] for f in equations],
        "induction": links,
        "conclusion": [[[0, 1, trivial]]],
    }


def boolean_proof(p, solver):
    """Both solvers use identical event encoding. No step variables on DAGs."""
    seeds, goals, rules = parse(p)
    assert "max_depth" not in p
    order = TopologicalSorter()
    producers = defaultdict(list)
    for k, (prem, h, w) in rules.items():
        producers[h].append(k)
        order.add(h, *prem)
    atoms = list(order.static_order())
    if solver == "Z3":
        s = z3.SolverFor("QF_FD")
        x = {k: z3.Bool(k) for k in rules}
        add = s.add

        def clause(keys, antecedent=None):
            add(
                z3.Or(
                    [x[k] for k in keys]
                    + ([] if antecedent is None else [z3.Not(x[antecedent])])
                )
            )

        def unique(keys):
            add(z3.AtMost(*[x[k] for k in keys], 1))
    else:
        model = cp_model.CpModel()
        x = {k: model.new_bool_var(k) for k in rules}

        def clause(keys, antecedent=None):
            model.add_bool_or(
                [x[k] for k in keys] + ([] if antecedent is None else [~x[antecedent]])
            )

        def unique(keys):
            model.add_at_most_one(x[k] for k in keys)

    for keys in producers.values():
        if len(keys) > 1:
            unique(keys)
    for g in goals:
        if g not in seeds:
            clause(producers[g])
    for k, (prem, h, w) in rules.items():
        for u in prem:
            if u not in seeds:
                clause(producers[u], k)
    if solver == "Z3":
        add(z3.PbLe([(x[k], w) for k, (_, _, w) in rules.items()], p["max_cost"]))
        if s.check() != z3.sat:
            return None
        model = s.model()
        chosen = {k for k in rules if z3.is_true(model.eval(x[k]))}
    else:
        model.add(sum(w * x[k] for k, (_, _, w) in rules.items()) <= p["max_cost"])
        s = cp_model.CpSolver()
        s.parameters.num_search_workers = 1
        if s.solve(model) not in (cp_model.OPTIMAL, cp_model.FEASIBLE):
            return None
        chosen = {k for k in rules if s.value(x[k])}
    steps = [i for a in atoms for i in producers[a] if i in chosen]
    return {
        "kind": "structural_witness",
        "problem": digest(p),
        "receipt": {"steps": steps, "cost": sum(rules[i][2] for i in steps)},
    }


def solve(raw, solver):
    p = json.loads(raw)
    if solver in ("PRISM", "ablation"):
        disabled = ["structural", "decomposition"] if solver == "ablation" else []
        if p["kind"] == "shared_horn_proof" and disabled:
            disabled = ["decomposition"]
        r = research(p, budget=1_000_000, ablate=disabled)
        cert = r["certificate"]
        route = r.get("accounting", {}).get("planning") or next(
            (a[0] for a in r.get("routes", []) if a[1] == "candidate"),
            "closure or open",
        )
    elif solver == "SymPy":
        cert = {"kind": explore_routes.TAG, "problem": digest(p), "receipt": algebra(p)}
        route = "QQ"
    else:
        cert = boolean_proof(p, solver)
        route = "PB"
    if cert is None:
        return {"status": "open", "route": route}
    # Full public replay for everyone, in addition to PRISM's internal replay.
    verdict = verify(p, json.loads(wire(cert)))
    assert verdict["accepted"] and verdict["polarity"] == "proof", verdict
    return {"status": "accepted", "route": route}


def measure(raw, solver):
    read, write = os.pipe()
    child = os.fork()
    if child == 0:
        os.close(read)
        resource.setrlimit(resource.RLIMIT_AS, (MEM_MIB << 20,) * 2)
        signal.setitimer(signal.ITIMER_PROF, CPU_MS / 1000)
        signal.setitimer(signal.ITIMER_REAL, WALL_MS / 1000)
        cpu, wall = time.process_time_ns(), time.monotonic_ns()
        try:
            out = solve(raw, solver)
        except Exception as exc:  # noqa: BLE001 - fail the parent on any solver error
            out = {"status": "error", "error": repr(exc)[:250]}
        out.update(
            cpu_ns=time.process_time_ns() - cpu,
            wall_ns=time.monotonic_ns() - wall,
            rss_kb=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,
        )
        if out["cpu_ns"] > CPU_MS * 1_000_000 or out["wall_ns"] > WALL_MS * 1_000_000:
            out["status"] = "timeout"
        os.write(write, json.dumps(out).encode())
        os._exit(0)
    os.close(write)
    _, status, usage = os.wait4(child, 0)
    data = os.read(read, 4096)
    os.close(read)
    if status:
        timed = os.WIFSIGNALED(status) and os.WTERMSIG(status) in (
            signal.SIGPROF,
            signal.SIGALRM,
        )
        return {
            "status": "timeout" if timed else "error",
            "exit": status,
            "rss_kb": usage.ru_maxrss,
            "cpu_ns": int(1e9 * (usage.ru_utime + usage.ru_stime)),
        }
    return json.loads(data)


def main():
    corpus = list(cases())
    key = hashlib.sha256(wire(corpus).encode()).hexdigest()
    info = {
        "python": platform.python_version(),
        "scale_sha256": hashlib.sha256(
            b"".join(
                p.read_bytes() for p in sorted(Path(scale.__file__).parent.glob("*.py"))
            )
        ).hexdigest(),
        "completion_ms": [10, 50, CPU_MS],
        "machine": platform.machine(),
        "z3": z3.get_version_string(),
        "ortools": ortools.__version__,
        "sympy": sympy.__version__,
        "input_sha256": key,
        "cpu_ms": CPU_MS,
        "wall_ms": WALL_MS,
        "as_mib": MEM_MIB,
        "repeats": REPEATS,
        "seeds": SEEDS,
    }
    if "--freeze" in sys.argv:
        print(json.dumps(info, indent=2))
        return
    if key != "9a46a599229f56aa2b155c7ccf540e9cceced21d4adb8f712d08440e1ede77bb":
        raise RuntimeError("frozen input drift")
    runs = []
    for name, raw in corpus:
        solvers = ["PRISM", "ablation"] + (
            ["SymPy"] if name.split("/")[0] in FAMILIES[:3] else ["Z3", "CP-SAT"]
        )
        for i in range(REPEATS):
            for solver in solvers[i:] + solvers[:i]:
                result = measure(raw, solver)
                if result["status"] == "error":
                    raise RuntimeError((name, solver, result))
                runs.append({"name": name, "solver": solver, "repeat": i, **result})
    print(json.dumps({"protocol": info, "runs": runs}, indent=1))


if __name__ == "__main__":
    main()
