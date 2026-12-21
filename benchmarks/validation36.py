"""FRONTIER 3.6 offline mathematical controls and independently sourced host A/B gate."""
from __future__ import annotations

import argparse
import hashlib
import itertools
import json
from pathlib import Path
import sys
from time import perf_counter_ns

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
ARMS=("model_alone","model_frontier")
MAX_CASES=128
MAX_CALLS=64


class Reject(ValueError):
    """The supplied evidence is not an admissible host comparison."""


def digest(x):
    return hashlib.sha256(json.dumps(x,sort_keys=True,separators=(",",":"),allow_nan=False).encode()).hexdigest()


def _require(condition,why):
    if not condition:
        raise Reject(why)


def _fields(x,keys):
    return type(x) is dict and set(x)==set(keys.split())


def _id(x):
    return type(x) is str and 0<len(x)<=160


def _hash(x):
    return type(x) is str and len(x)==64 and all(c in "0123456789abcdef" for c in x)


def _integer(x,lo=0,hi=10**15):
    return type(x) is int and lo<=x<=hi


def _protocol(d,locked_digest):
    _require(_fields(d,"schema run_id provider model model_build settings_sha256 budget treatments cases schedule"),"protocol schema")
    _require(d["schema"]=="frontier_host_ab_v1" and
             all(_id(d[k]) for k in ("run_id","provider","model","model_build")) and
             _hash(d["settings_sha256"]),"unbound provider/model configuration")
    b=d["budget"]
    _require(_fields(b,"max_calls total_tokens wall_ms") and
             _integer(b["max_calls"],1,MAX_CALLS) and _integer(b["total_tokens"],1) and
             _integer(b["wall_ms"],1),"unbound budget")
    h=d["treatments"]
    _require(type(h) is dict and set(h)==set(ARMS) and all(_hash(v) for v in h.values())
             and len(set(h.values()))==2,"unbound treatment fingerprints")
    _require(type(d["cases"]) is list and 1<=len(d["cases"])<=MAX_CASES,"case count")
    cases={}
    for row in d["cases"]:
        _require(_fields(row,"case_id problem_sha256 prompts") and _id(row["case_id"]) and
                 _hash(row["problem_sha256"]),"unbound mathematical task")
        _require(row["case_id"] not in cases and all(row["problem_sha256"]!=c["problem_sha256"]
                 for c in cases.values()),"duplicate problem")
        p=row["prompts"]
        _require(type(p) is dict and set(p)==set(ARMS) and all(_hash(v) for v in p.values()),"unbound prompt")
        cases[row["case_id"]]=row
    schedule=d["schedule"]
    want={(c,a) for c in cases for a in ARMS}
    _require(type(schedule) is list and len(schedule)==len(want) and
             all(type(t) is list and len(t)==2 and all(_id(v) for v in t) for t in schedule)
             and {tuple(t) for t in schedule}==want,"nonpaired or incomplete schedule")
    _require(_hash(locked_digest) and digest(d)==locked_digest,"protocol does not match external lock")
    return cases


def verify_host_comparison(protocol,locked_digest,run_refs,*,lookup_run=None,lookup_usage=None,replay=None):
    """Admit real, audited paired receipts only; no default I/O or inference.

    Three caller-approved adapters verify independent evidence:
      lookup_run(opaque run reference): trusted isolated runner record;
      lookup_usage(opaque provider request reference): original provider usage;
      replay(problem sha, artifact sha, submitted verdict): independent proof result.

    Never construct these adapters from submitted result files. Their identity,
    authentication, clock provenance and completeness are operator obligations.
    The CLI leaves the host experiment not_run; this function is its intake gate.
    """
    try:
        cases=_protocol(protocol,locked_digest)
        _require(all(callable(cb) for cb in (lookup_run,lookup_usage,replay)),
                 "independent runner, provider and mathematical verifiers required")
        _require(type(run_refs) is list and len(run_refs)==len(protocol["schedule"])
                 and all(_id(r) for r in run_refs) and len(set(run_refs))==len(run_refs),
                 "missing or reused run reference")
        records={}
        sessions=set()
        requests=set()
        identities=set()
        prior_finish=-1
        runner_clock=None
        b=protocol["budget"]
        for ordinal,ref in enumerate(run_refs):
            cid,arm=protocol["schedule"][ordinal]
            expected=cases[cid]
            r=lookup_run(ref)
            _require(_fields(r,"source run_id ref ordinal case_id arm protocol_sha256 "
                             "problem_sha256 prompt_sha256 treatment_sha256 settings_sha256 "
                             "budget session_id isolated fresh all_calls_recorded isolated_workdir "
                             "clock_id started_ns finished_ns call_refs status artifact_sha256"),
                     "missing authoritative runner fields")
            _require(r["source"]=="verified_isolated_runner" and r["run_id"]==protocol["run_id"]
                     and r["ref"]==ref and _integer(r["ordinal"]) and r["ordinal"]==ordinal
                     and (r["case_id"],r["arm"])==(cid,arm) and r["protocol_sha256"]==locked_digest,
                     "runner provenance, paired order or lock mismatch")
            _require((r["problem_sha256"],r["prompt_sha256"],r["treatment_sha256"],r["settings_sha256"])==
                     (expected["problem_sha256"],expected["prompts"][arm],protocol["treatments"][arm],
                      protocol["settings_sha256"]) and _fields(r["budget"],"max_calls total_tokens wall_ms")
                     and all(_integer(v,1) for v in r["budget"].values()) and r["budget"]==b,
                     "request, treatment or budget mismatch")
            _require(r["isolated"] is True and r["fresh"] is True and r["isolated_workdir"] is True
                     and r["all_calls_recorded"] is True and _id(r["session_id"])
                     and r["session_id"] not in sessions,"incomplete or non-isolated session")
            sessions.add(r["session_id"])
            _require(_id(r["clock_id"]) and (runner_clock is None or r["clock_id"]==runner_clock)
                     and _integer(r["started_ns"],0,10**22) and _integer(r["finished_ns"],0,10**22)
                     and r["started_ns"]>=prior_finish and r["finished_ns"]>=r["started_ns"]
                     and r["finished_ns"]-r["started_ns"]<=b["wall_ms"]*10**6,
                     "runner start/finish clock, overlap or wall budget")
            runner_clock=r["clock_id"]
            prior_finish=r["finished_ns"]
            calls=r["call_refs"]
            _require(type(calls) is list and 1<=len(calls)<=b["max_calls"]
                     and all(_id(q) for q in calls),"missing metered calls or exceeded call budget")
            tokens={x:0 for x in ("input_tokens","output_tokens","total_tokens",
                                  "cached_input_tokens","reasoning_tokens")}
            for q in calls:
                _require(q not in requests,"reused provider receipt")
                requests.add(q)
                u=lookup_usage(q)
                _require(_fields(u,"source measurement provider model model_build settings_sha256 "
                                 "ref provider_request_id session_id input_tokens output_tokens "
                                 "total_tokens cached_input_tokens reasoning_tokens"),
                         "missing authoritative provider usage")
                _require(u["source"]=="provider_reported" and u["measurement"]=="actual"
                         and u["ref"]==q and u["session_id"]==r["session_id"]
                         and all(u[k]==protocol[k] for k in ("provider","model","model_build","settings_sha256"))
                         and _id(u["provider_request_id"]) and u["provider_request_id"] not in identities,
                         "synthetic, estimated, reused or mismatched provider usage")
                identities.add(u["provider_request_id"])
                _require(all(_integer(u[k]) for k in tokens) and u["total_tokens"]>0
                         and u["input_tokens"]+u["output_tokens"]==u["total_tokens"]
                         and u["cached_input_tokens"]<=u["input_tokens"]
                         and u["reasoning_tokens"]<=u["output_tokens"],"provider token accounting")
                for k in tokens:
                    tokens[k]+=u[k]
            _require(tokens["total_tokens"]<=b["total_tokens"],"aggregate token budget exceeded")
            verdict=r["status"]
            _require(verdict in ("proved","refuted","open") and _hash(r["artifact_sha256"]),
                     "missing inspectable mathematical artifact")
            _require(replay(expected["problem_sha256"],r["artifact_sha256"],verdict)==verdict,
                     "mathematical verdict failed independent replay")
            records[cid,arm]={"status":verdict,"calls":len(calls),"tokens":tokens,
                              "wall_ms":(r["finished_ns"]-r["started_ns"])/10**6}
        _require(all({records[cid,a]["status"] for a in ARMS}!={"proved","refuted"}
                     for cid in cases),"opposite certified verdicts on the same task")
        return {"status":"admitted","scope":"this locked paired run only",
                "protocol_sha256":locked_digest,"pairs":[
                    {"case_id":cid,**{a:records[cid,a] for a in ARMS}} for cid in cases]}
    except (ValueError, KeyError, TypeError, AttributeError, OSError, LookupError) as ex:
        return {"status":"rejected","reason":str(ex) if isinstance(ex,Reject) else "malformed or unavailable independent evidence"}


def _complex(vertex_count,triangles,edge_chains,extras=()):
    faces=sorted({tuple(sorted(f)) for f in triangles})
    edges=sorted({e for t in faces for e in itertools.combinations(t,2)}|
                 {tuple(sorted(e)) for e in extras})
    ix={e:i for i,e in enumerate(edges)}
    chains=[]
    for chain in edge_chains:
        chains.append(sorted(ix[tuple(sorted(e))] for e in chain))
    return {"kind":"simplicial_homology_f2","vertices":vertex_count,"edges":list(map(list,edges)),
            "faces":list(map(list,faces)),"queries":chains}


def _loop(vertices):
    return list(zip(vertices,vertices[1:]+vertices[:1]))


def fixtures():
    def v(i,j):
        return 3*(i%3)+j%3
    torus=[]
    for i,j in itertools.product(range(3),repeat=2):
        a,b,c,d=v(i,j),v(i+1,j),v(i,j+1),v(i+1,j+1)
        torus.extend(((a,b,d),(a,c,d)))
    xy=[_loop([v(i,0) for i in range(3)]),_loop([v(0,j) for j in range(3)])]
    missing=torus[0]
    torques=xy+[_loop(list(missing)),[xy[0][0]]]

    def w(i,j):
        return 3*i+j if i<5 else 2-j
    mobius=[]
    for i,j in itertools.product(range(5),range(2)):
        a,b,c,d=w(i,j),w(i+1,j),w(i,j+1),w(i+1,j+1)
        mobius.extend(((a,b,d),(a,c,d)))
    perimeter=sorted(e for e in {e for t in mobius for e in itertools.combinations(sorted(t),2)}
                     if sum(set(e)<=set(t) for t in mobius)==1)
    moques=[_loop([w(i,1) for i in range(5)]),perimeter,_loop(list(mobius[0])),[perimeter[0]]]
    rp=[[0,1,2],[0,1,3],[0,2,4],[0,3,5],[0,4,5],[1,2,5],[1,3,4],[1,4,5],[2,3,4],[2,3,5]]
    embed=lambda i: 8+i if i else 0
    wedge=torus+[tuple(map(embed,t)) for t in rp]
    extra=[_loop(list(map(embed,[0,1,4]))),_loop(list(map(embed,rp[0])))]
    return [("periodic_torus",_complex(9,torus,torques)),
            ("punctured_torus",_complex(9,torus[1:],torques)),
            ("mobius_strip",_complex(15,mobius,moques)),
            ("torus_wedge_projective_plane_and_isolate",_complex(15,wedge,torques+extra))]


def _rank(rows):
    """Dense row elimination over F2; no forest or coordinate projection."""
    if not rows:
        return 0
    rows=[list(r) for r in rows]
    rank=0
    for j in range(len(rows[0])):
        i=next((i for i in range(rank,len(rows)) if rows[i][j]),None)
        if i is None:
            continue
        rows[rank],rows[i]=rows[i],rows[rank]
        for t in range(rank+1,len(rows)):
            if rows[t][j]:
                rows[t]=[x^y for x,y in zip(rows[t],rows[rank],strict=True)]
        rank+=1
    return rank


def full_chain_oracle(d):
    # These columns are the full oriented boundary matrices modulo two.
    E=[set(e) for e in d["edges"]]
    F=[set(f) for f in d["faces"]]
    n=d["vertices"]
    first=[[int(u in edge) for edge in E] for u in range(n)]
    sec=[[int(edge<=triangle) for triangle in F] for edge in E]
    _require(all(sum(first[i][j]*sec[j][k] for j in range(len(E)))%2==0
                 for i in range(n) for k in range(len(F))),"invalid boundary composition")
    r1,r2=_rank(first),_rank(sec)
    labels=[]
    for chain in d["queries"]:
        if any(sum(row[j] for j in chain)%2 for row in first):
            labels.append("not_cycle")
        else:
            aug=[row+[int(j in chain)] for j,row in enumerate(sec)]
            labels.append("bounds" if _rank(aug)==r2 else "nontrivial")
    return {"betti":[n-r1,len(E)-r1-r2,len(F)-r2],"ranks":[r1,r2],"query_statuses":labels}


TRANSFER_BUDGET=100000
MATH_LOCK="a8e5fe62fe6bc6b1267057babdd71475d4ceb94c8ccd91829e7031973adedf62"


def _trial_invoke(spec,budget=None,certificate=None):
    from frontier.harness import invoke
    req={"transfer36_spec":spec}
    if certificate is not None:
        req["certificate"]=certificate
        return invoke("FRONTIER VERIFY",req)
    req["budget"]=budget
    return invoke("FRONTIER HOMOLOGY TRANSFER",req)


def mathematical_controls():
    cases=fixtures()
    _require(digest([cases,TRANSFER_BUDGET])==MATH_LOCK,"mathematical protocol lock mismatch")
    rows=[]
    for name,spec in cases:
        start=perf_counter_ns()
        truth=full_chain_oracle(spec)
        ms_oracle=(perf_counter_ns()-start)/1e6
        start=perf_counter_ns()
        r=_trial_invoke(spec,TRANSFER_BUDGET)
        ms_method=(perf_counter_ns()-start)/1e6
        _require(r["status"]=="proved" and r["betti"]==truth["betti"],"Betti mismatch")
        c=r["certificate"]
        _require([x["status"] for x in c["query_results"]]==truth["query_statuses"],"chain label mismatch")
        _require(_trial_invoke(spec,certificate=c)["status"]=="proved","certificate replay failed")
        _require(_trial_invoke(spec,1)["status"]=="open","over-budget claim")
        bad=dict(c,betti=[c["betti"][0],c["betti"][1]+1,c["betti"][2]])
        _require(_trial_invoke(spec,certificate=bad)["status"]=="rejected","mutated certificate accepted")
        rows.append(dict(case=name,counts=[spec["vertices"],len(spec["edges"]),len(spec["faces"])],
                         **truth,work=r["work"],oracle_ms=round(ms_oracle,4),method_ms=round(ms_method,4),
                         certificate_sha256=digest(c)))
    return {"math_lock":MATH_LOCK,"transfer_controls":rows,
            "host":{"status":"not_run","provider_calls":0,"provider_tokens":None,
                    "reason":"no authenticated paired provider usage/isolated runner receipts available"},
            "claim":"exact finite cross-representation checks; no novel theorem, general speed or host-model gain"}


if __name__=="__main__":
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--fixtures",action="store_true",help="print preregistered inputs only")
    args=cli.parse_args()
    print(json.dumps(fixtures() if args.fixtures else mathematical_controls(),indent=2,sort_keys=True))
