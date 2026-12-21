"""Preregistered local FORGE ablations; never invokes a host model.

Exact inputs and scores are portable. Timings are per-process observations,
not token counts. The 4.0 univariate kernel comparison has a narrower matched
population than the 5.0 factorial experiment; their totals are not comparable.
"""
from copy import deepcopy
from hashlib import sha256
from itertools import combinations
from json import dumps
from pathlib import Path
from tempfile import TemporaryDirectory
from time import perf_counter_ns, process_time_ns

BUDGET = 10000
B40_REV = "fd56ccbbd48185c38b77aef7fa91d70f6bc4c3ec"
B40_KERNEL_SHA = "1f18464f1cf5898271ba81d4e49fc3fdb2986595bd5f66940e9e3027f62873b5"
MECHANISMS=("synthesis","library","reformulation")


def _digest(x):
    return sha256(dumps(x,sort_keys=True,separators=(",",":"),allow_nan=False).encode()).hexdigest()


def _p(columns,variables=("k",)):
    return {"kind":"polynomial_antidifference","variables":list(variables),"index":"k",
            "terms":[[str(c),list(e)] for c,e in columns]}


def _axis(name, low, high):
    # low, high = tuples (slope k, slope n, intercept).
    a,b,c=low; d,e,f=high
    return [{"axis":name,"coeff":[-1,a,b,-c]}, {"axis":name,"coeff":[1,-d,-e,f]}]


def _slice(*axes):
    return {"kind":"lattice_slice_count","dimensions":[x[0]["axis"] for x in axes],
            "facets":[f for x in axes for f in x]}


def _data():
    train=[_p([(1,(2,)), (1,(1,))]), _p([(1,(2,)),(-1,(1,))]),_p([(1,(0,))])]
    # Hold out whole SOURCE representations from operator acquisition. Shared
    # lower-level antidifference structure is intentional; not proof of OOD
    # transfer to arbitrary disciplines. Do not call these open research tasks.
    hold=[
        ("affine_fiber_count","triangular band",_slice(_axis("x",(1,0,1),(0,1,2)))),
        ("affine_fiber_count","two independent counters",_slice(
            _axis("x",(0,0,0),(1,0,0)),_axis("y",(0,0,1),(-1,1,0)))),
        ("affine_fiber_count","three axes shifted",_slice(
            _axis("x",(-1,1,0),(0,1,2)),_axis("y",(1,0,-2),(0,1,0)),_axis("z",(0,0,0),(0,1,1)))),
        ("binomial_weighted_moment","shifted second factorial moment",{
            "kind":"binomial_moment","index":"k","size":"n","variables":["k","n"],
            "terms":[["2",[2,0]],["-2",[1,0]],["3",[0,1]]]}),
        ("binomial_weighted_moment","cubic weighted with parameter",{
            "kind":"binomial_moment","index":"k","size":"n","variables":["a","k","n"],
            "terms":[["2/3",[1,3,0]],["1",[0,2,1]]]}),
        ("intersecting_set_packing","row-column conflicts",{
            "kind":"set_packing","sets":[["r0","c1"],["r0","c2"],["r1","c0"],
                ["r1","c1"],["r2","c2"],["r2","c0"]]}),
        ("restricted_image","distinct summands",{"kind":"restricted_linear_image",
            "domains":[[-1,0,1,2],[0,1,2,3]],"weights":[1,1],
            "avoid":[{"coeff":[1,-1],"offset":0}]}),
    ]
    # Degree and coefficient choices are frozen for the common 4.0 comparison.
    common=[[2,-1,3],[-5,0,2,1],[1,0,0,0,2,-1],[4,-7,2,0,0,0,1],[0]]
    return train,hold,common


def _timed(f):
    t,w = process_time_ns(),perf_counter_ns()
    r=f()
    return r,perf_counter_ns()-w,process_time_ns()-t


def _compact(result):
    # Generic trace objects may contain programs; avoid storing them in logs.
    return {k:result.get(k) for k in ("status","work")}


def benchmark(*, budget=BUDGET):
    if type(budget) is not int or not 1<=budget<=50000:
        raise ValueError("bounded benchmark budget must be in [1,50000]")
    from .engine import research, verify
    from frontier.harness import invoke
    from logos import difference_synthesis as old
    train,held,common = _data()
    lib=None; train_rows=[]
    for goal in train:
        r=research(goal,budget=budget,library=lib,evaluation=False,learn=True)
        if r.get("library") is not None: lib=r["library"]
        train_rows.append({"verified": bool(r.get("certificate") and
                          verify(goal,r["certificate"]).get("accepted")),"work":r.get("work"),
                          "goal_sha256":_digest(goal)})
    frozen=_digest(lib)
    masks=[set(m) for i in range(4) for m in combinations(MECHANISMS,i)]
    arms=[]
    for mask in masks:
        rows=[]
        for family,case,goal in held:
            state=deepcopy(lib)
            def run():
                r=research(deepcopy(goal),budget=budget,library=state,
                           evaluation=True,ablate=tuple(sorted(mask)))
                c=r.get("certificate")
                v=verify(goal,c) if c is not None else {}
                return r,v
            (r,v),wall,cpu=_timed(run)
            if _digest(state) != frozen: raise AssertionError("held-out library was mutated")
            accepted=v.get("accepted") is True
            if r.get("status") == "verified" and not accepted:
                raise AssertionError("solver declared closure without replay")
            # A true interval is progress, not closure of a max/count problem.
            exact = r.get("status")=="verified" and accepted
            if goal["kind"]=="restricted_linear_image" and r.get("certificate"):
                c0=r["certificate"]
                if "exact" in c0: exact=exact and (c0["exact"] is True)
            rows.append({"family":family,"case":case,"goal_sha256":_digest(goal),
                         **_compact(r),"certificate_accepted":accepted,"exact":exact,
                         "wall_ns":wall,"cpu_ns":cpu})
        arms.append({"disabled":sorted(mask),"exact":sum(x["exact"] for x in rows),
                     "verified_any":sum(x["certificate_accepted"] for x in rows),
                     "rows":rows})
    # Run the original 4.0 symbolic solver using its preserved native command.
    # Report this kernel-only control separately from the absent LLM arms.
    kernel=sha256(Path(old.__file__).read_bytes()).hexdigest()
    if kernel!=B40_KERNEL_SHA: raise RuntimeError("legacy difference solver is not pinned 4.0 source")
    pairs=[]
    with TemporaryDirectory() as tmp:
        for coeff in common:
            spec={"initial":[0],"forcing":coeff}
            goal=_p([(v,(j,)) for j,v in enumerate(coeff) if v])
            def old_run():
                r=invoke("FRONTIER SYNTHESIZE",{"difference_spec":spec,"budget":budget},root=tmp)
                c=r.get("certificate")
                v=invoke("FRONTIER VERIFY",{"difference_spec":spec,"budget":budget,
                           "certificate":c},root=tmp) if c is not None else {}
                return {"exact":v.get("status")=="proved","work":c.get("spent") if c else None}
            def new_run():
                r=research(goal,budget=budget,library=None,evaluation=True)
                valid=bool(r.get("certificate") and verify(goal,r["certificate"]).get("accepted"))
                return {"exact":r.get("status")=="verified" and valid,"work":r.get("work")}
            b,bw,bc=_timed(old_run); c,cw,cc=_timed(new_run)
            pairs.append({"forcing":coeff,"legacy":dict(b,wall_ns=bw,cpu_ns=bc),
                          "forge_cold":dict(c,wall_ns=cw,cpu_ns=cc)})
    return {"protocol":"bounded-symbolic-controls-v1","family_packet_sha256":_digest([train,held,common]),
            "development":{"family":"univariate_polynomial_antidifference","training":train_rows,
                           "frozen_library_sha256":frozen},
            "evaluation":{"source_families":sorted({x[0] for x in held}), "size":len(held),
                          "ablation_arms":arms},
            "common_local_control":{"legacy_revision":B40_REV,"legacy_source_sha256":kernel,
                 "scope":"same univariate polynomial summations on natural indices, distinct native encodings",
                 "pairs":pairs},
            "host_study":{"A_Astra_alone":None,"B_Astra_FRONTIER4":None,
                          "C_Astra_FRONTIER5":None,"tokens":None,"amplification":"scientifically unverified"},
            "limitations":["Curated bounded source families; shared algebraic structure is deliberate.",
              "Training split freezes source families, not pretrained-host exposure; no LLM was used by this benchmark.",
              "Local timing includes a fresh proof replay; no equal-cost claim for unlike work counters.",
              "One local timing per problem and arm, warm in-process dictionaries; no comparative speed inference.",
              "Unmatched legacy problem representations were not counted as failures."]}
