"""Frozen offline proof benchmark: fixed-point quotients vs direct orbit traversal.

Run from the checkout: python benchmarks/research35_controls.py.
No retrieval, learned parameters, provider API or host inference is involved.
"""
from __future__ import annotations

from concurrent.futures import TimeoutError as _WatchdogTimeout
from copy import deepcopy
from dataclasses import dataclass
from hashlib import sha256
from itertools import product
from pathlib import Path
from statistics import median
from time import perf_counter_ns
import argparse
import json
import platform
import signal
import sys

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))

BUDGETS = (4096, 65536)
REPEATS = 2
WALL_SECONDS = 4


def _digest(obj):
    return sha256(json.dumps(obj, sort_keys=True, separators=(",", ":")).encode()).hexdigest()


def _cycle(n):
    return [(u, (u + 1) % n) for u in range(n)]


def _rotation(n, step=1):
    return [(u + step) % n for u in range(n)]


def _reflection(n):
    return [(-u) % n for u in range(n)]


def _swap(n, u, v):
    ans = list(range(n))
    ans[u], ans[v] = v, u
    return ans


def _case(name, n, edges, q, generators, policy="proper", quota=None, role="comparison"):
    return {"id": name, "role": role, "spec": {
        "kind": "graph_orbits", "vertices": n,
        "edges": [list(e) for e in sorted({tuple(sorted(x)) for x in edges})],
        "colors": q, "policy": policy, "quota": quota, "generators": generators,
    }}


def fixtures():
    """Fresh instances; no expected verdicts embedded or passed to either arm."""
    return [
        _case("dihedral_odd_cycle_independent_quota", 9, _cycle(9), 2,
              [_rotation(9), _reflection(9)], "independent", [6, 3]),
        _case("dihedral_even_cycle_proper_quota", 8, _cycle(8), 3,
              [_rotation(8), _reflection(8)], quota=[3, 3, 2]),
        _case("wreath_three_edges_proper", 6, [(0, 1), (2, 3), (4, 5)], 3,
              [_swap(6, 0, 1), [2, 3, 0, 1, 4, 5], _rotation(6, 2)]),
        _case("octahedral_cube_independent", 8,
              [(u, u ^ (1 << b)) for u in range(8) for b in range(3)], 2,
              [[u ^ 1 for u in range(8)],
               [(u & 4) | ((u & 1) << 1) | ((u & 2) >> 1) for u in range(8)],
               [((u << 1) & 7) | (u >> 2) for u in range(8)]], "independent"),
        _case("dihedral_square_grid_independent_quota", 9,
              [(3*r+c, 3*s+t) for r in range(3) for c in range(3)
               for s in range(3) for t in range(3) if abs(s-r)+abs(t-c)==1], 2,
              [[3*c+(2-r) for r in range(3) for c in range(3)],
               [3*r+(2-c) for r in range(3) for c in range(3)]], "independent", [5, 4]),
        _case("bipartite_color_orbits_part_permutations", 6,
              [(u, v) for u in range(3) for v in range(3, 6)], 3,
              [_swap(6, 0, 1), [1, 2, 0, 3, 4, 5],
               _swap(6, 3, 4), [0, 1, 2, 4, 5, 3]]),
        _case("odd_wheel_zero_three_colorings", 6, _cycle(5)+[(u, 5) for u in range(5)], 3,
              [_rotation(5)+[5], _reflection(5)+[5]]),
        _case("reflected_path_three_proper", 8, [(u, u+1) for u in range(7)], 3,
              [list(reversed(range(8)))]),
        _case("ladder_independent_quota", 12,
              [(u, u+1) for u in range(5)] + [(u, u+1) for u in range(6, 11)]
              + [(u, u+6) for u in range(6)], 2,
              [_rotation(12, 6), [5-(u%6)+6*(u//6) for u in range(12)]],
              "independent", [7, 5]),
        _case("asymmetric_action_rejected", 4, [(0,1),(1,2),(2,3)], 3,
              [_swap(4,0,1)], role="invalid_action"),
        _case("bounded_engine_group_cap", 5, [], 2,
              [_rotation(5), _swap(5,0,1)], role="engine_bound"),
    ]


def protocol():
    return {"schema": "research35_graph_orbits_v1", "cases": fixtures(),
            "budgets": BUDGETS, "repeats": REPEATS, "wall_seconds_per_arm": WALL_SECONDS,
            "units": "candidate assignment or generator application; internal costs differ",
            "independent_oracle": "direct complete traversal at 1000000 work units",
            "arms": ["direct_orbit_traversal", "frontier_fixed_point_quotient"],
            "success": "exact count matches independent oracle and engine certificate replays",
            "no_host_use": True}


# Digest checked at every report. This binds fixtures, budgets, scoring and arms,
# but is not an external timestamp, registered scientific trial or training split.
PROTOCOL_SHA256 = "8209652fac51cd379cd90861e6d79078ee9f07abe807a4e881502d1f92110c4c"


class _BudgetExhausted(Exception):
    pass


def direct_orbits(spec, budget):
    """Enumerates legal tuples and their generated orbits, not fixed points."""
    n, q = spec["vertices"], spec["colors"]
    edges = {tuple(x) for x in spec["edges"]}
    G = spec["generators"]
    for g in G:
        if sorted(g) != list(range(n)) or any(
                tuple(sorted((g[u], g[v]))) not in edges for u, v in edges):
            return {"status":"invalid_action", "work":0}
    work = 0

    def tick():
        nonlocal work
        if work == budget:
            raise _BudgetExhausted
        work += 1

    def legal(x):
        if spec["quota"] is not None and [x.count(a) for a in range(q)] != spec["quota"]:
            return False
        if spec["policy"] == "proper":
            return all(x[u] != x[v] for u, v in edges)
        return all(not (x[u] == x[v] == 1) for u, v in edges)

    seen = set()
    representatives = []
    try:
        for x in product(range(q), repeat=n):
            tick()
            if x in seen or not legal(x):
                continue
            # Lexicographic scan finds the first member of each orbit. A stack
            # explicitly closes that orbit under the submitted generators.
            representatives.append(x)
            seen.add(x)
            stack = [x]
            while stack:
                y = stack.pop()
                for g in G:
                    tick()
                    z = tuple(y[g[v]] for v in range(n))
                    if z not in seen:
                        seen.add(z)
                        stack.append(z)
        return {"status":"proved", "orbit_count":len(representatives), "work":work,
                "representatives_sha256":_digest(representatives)}
    except _BudgetExhausted:
        return {"status":"open", "work":work}


def _arm(spec, budget):
    """Uses the public dispatch, including internal and separate replay."""
    from frontier.harness import invoke
    return invoke("FRONTIER MATHEMATICAL METHODS", {"methods35_spec": spec, "budget":budget})


def _public_replay(spec, certificate):
    from frontier.harness import invoke
    return invoke("FRONTIER VERIFY", {"methods35_spec": spec, "certificate":certificate})


def _measured(f, *args):
    """Bound POSIX CPU-local runs without altering deterministic work budgets."""
    start = perf_counter_ns()
    try:
        if hasattr(signal, "setitimer"):
            old = signal.getsignal(signal.SIGALRM)
            prior, interval = signal.getitimer(signal.ITIMER_REAL)
            if prior or interval:
                raise RuntimeError("cannot nest in another alarm")
            def alarm(*_):
                raise _WatchdogTimeout()
            signal.signal(signal.SIGALRM, alarm)
            signal.setitimer(signal.ITIMER_REAL, WALL_SECONDS)
            try:
                data = f(*args)
            finally:
                signal.setitimer(signal.ITIMER_REAL, 0)
                signal.signal(signal.SIGALRM, old)
        else:
            data = f(*args)
    except _WatchdogTimeout:
        data = {"status":"timeout", "work":None}
    return data, (perf_counter_ns() - start) / 1_000_000


def report():
    if _digest(protocol()) != PROTOCOL_SHA256:
        raise AssertionError("the frozen acceptance protocol changed")
    cases = fixtures()
    # Import both entry points before timing so initialization order cannot look
    # like solver latency. Direct traversal is run at a high independent bound.
    from frontier.harness import invoke
    from logos.methods35 import verify  # noqa: F401; warm import for paired measurements
    _ = invoke
    truth = {c["id"]: direct_orbits(deepcopy(c["spec"]), 1_000_000) for c in cases}
    if any(t["status"] not in {"proved","invalid_action"} for t in truth.values()):
        raise AssertionError("reference oracle exceeded its validation limit")
    rows = []
    for budget in BUDGETS:
        for repeat in range(REPEATS):
            for i,c in enumerate(cases):
                spec,name,role = c["spec"],c["id"],c["role"]
                ans = truth[name].get("orbit_count")
                methods = [("direct_orbit_traversal",direct_orbits),
                           ("frontier_fixed_point_quotient",_arm)]
                if (i+repeat)%2:
                    methods.reverse()
                for arm,f in methods:
                    r, ms = _measured(f, deepcopy(spec), budget)
                    v = r.get("orbit_count")
                    cert = r.get("certificate")
                    replay_ms = None
                    replay_status = None
                    if arm == "frontier_fixed_point_quotient" and r["status"] == "proved":
                        v = cert["detail"]["orbit_count"]
                        replay_result, replay_ms = _measured(_public_replay, deepcopy(spec), cert)
                        replay_status = replay_result["status"]
                    proved = r["status"] == "proved"
                    checked = proved and type(v) is int and v == ans and (
                        arm == "direct_orbit_traversal" or replay_status == "proved")
                    if r["work"] is not None and not 0 <= r["work"] <= budget:
                        raise AssertionError("exceeded paired allowance")
                    rows.append({"case":name, "role":role, "budget":budget,"repeat":repeat,
                                 "arm":arm, "status":r["status"], "work":r["work"],
                                 "count":v, "accepted":checked, "false_verdict":proved and not checked,
                                 "wall_ms":round(ms,4),
                                 "independent_replay_ms":None if replay_ms is None else round(replay_ms,4),
                                 "certificate_sha256":_digest(cert) if cert is not None else None,
                                 "independent_oracle_count":ans,
                                 "obstruction_kind":r.get("obstruction",{}).get("kind")})
    summaries = []
    for budget in BUDGETS:
        for arm in protocol()["arms"]:
            group = [r for r in rows if r["budget"]==budget and r["arm"]==arm and r["role"]=="comparison"]
            summaries.append({"arm":arm,"budget":budget,"attempts":len(group),
                              "accepted":sum(r["accepted"] for r in group),
                              "false_verdicts":sum(r["false_verdict"] for r in group),
                              "timeouts":sum(r["status"]=="timeout" for r in group),
                              "median_wall_ms":round(median(r["wall_ms"] for r in group),4),
                              "median_additional_replay_ms":(
                                  round(median(r["independent_replay_ms"] for r in group
                                               if r["independent_replay_ms"] is not None),4)
                                  if any(r["independent_replay_ms"] is not None for r in group) else None)})
    negatives = [r for r in rows if r["role"]=="invalid_action"]
    positive = next(c for c in cases if c["role"]=="comparison")
    spec = positive["spec"]
    r = _arm(deepcopy(spec), BUDGETS[-1])
    tamper = deepcopy(r["certificate"])
    tamper["detail"]["orbit_count"] += 1
    counter = deepcopy(spec)
    counter["quota"] = [7,2]
    controls = {"non_action_rejected_by_both":all(
                    r["status"] in {"open","invalid_action"} and
                    (r["arm"]=="direct_orbit_traversal" or
                     r["obstruction_kind"]=="generator_not_graph_automorphism") for r in negatives),
                "mutated_count_rejected":_public_replay(spec,tamper)["status"]=="rejected",
                "certificate_other_scope_rejected":_public_replay(counter,r["certificate"])["status"]=="rejected"}
    return {"protocol_sha256":PROTOCOL_SHA256, "python":platform.python_version(),
            "wall_watchdog_enabled":hasattr(signal,"setitimer"), "summary":summaries,
            "controls":controls, "oracle":truth, "rows":rows,
            "host_use":{"provider_calls":0,"provider_model":None,"provider_tokens":None,
                        "reason":"pure local execution; no provider usage to estimate"},
            "scope_note":"No novelty, open-problem solution, cross-domain transfer, model gain, or token savings inferred."}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--protocol", action="store_true")
    args = parser.parse_args()
    result = protocol() if args.protocol else report()
    print(json.dumps(result,indent=2,sort_keys=True))
    if not args.protocol and (not all(result["controls"].values()) or
                              any(r["false_verdict"] for r in result["rows"])):
        raise SystemExit(1)
