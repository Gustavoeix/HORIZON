"""Budgeted local portfolio of exact mathematical obligations, not predictions of proofs.

A grant is a *ceiling*, not the work charged; each fresh search or cached-receipt lookup
has a one-unit dispatch toll. Fresh certificate checks are not an extra toll.
Arithmetic inside a replay, serialization and Python
overheads are not unit-cost mathematics: separate clocks measure these too.
Certified source contexts are interned without weakening or sorting hypotheses.
"""
from collections import defaultdict
from fractions import Fraction
import json
import sys
from time import perf_counter_ns, process_time_ns

from .ir import digest, wire

SCHEMA = "forge.obligation-portfolio/1"
MAX_WORK = 100000
MAX_JOBS = 256


def _uint(v, lo, hi, name):
    if type(v) is not int or not lo <= v <= hi:
        raise ValueError(f"{name} must be an integer in [{lo},{hi}]")
    return v


def _pack(jobs):
    if type(jobs) is not list or not 1 <= len(jobs) <= MAX_JOBS:
        raise ValueError("bounded nonempty job list required")
    contexts, targets, refs, goals = {}, {}, {}, {}
    for job in jobs:
        if type(job) is not dict or set(job) != {"id", "packet"}:
            raise ValueError("each job requires exactly id and packet")
        name, p = job["id"], job["packet"]
        if type(name) is not str or not 1 <= len(name) <= 128 or name in refs:
            raise ValueError("unique bounded job ID required")
        if type(p) is not dict or not p:
            raise ValueError("nonempty packet required")
        # Intern arbitrary contracts losslessly. Structural packets differing
        # only in goal share their complete objects, relations and assumptions.
        ctx = dict(p); tgt = {}
        if "target" in ctx:
            tgt["target"] = ctx.pop("target")
        c,t,k = digest(ctx),digest(tgt),digest(p)
        contexts[c] = ctx; targets[t] = tgt; refs[name] = [c,t,k]; goals[k] = p
    return dict(contexts=contexts, targets=targets, jobs=refs), goals


def _compact(jobs, table):
    # Content hashes serve as local intern keys only. Short positions are
    # sufficient on the wire; tiny packets can be cheaper to leave untouched.
    ctxs=table["contexts"];tgts=table["targets"]
    ci={k:i for i,k in enumerate(ctxs)};ti={k:i for i,k in enumerate(tgts)}
    flat={"inline":jobs}
    factored={"contexts":list(ctxs.values()),"targets":list(tgts.values()),
              "jobs":[[j["id"],ci[table["jobs"][j["id"]][0]],ti[table["jobs"][j["id"]][1]]] for j in jobs]}
    return factored if len(wire(factored)) < len(wire(flat)) else flat


def _unpack(pack):
    if type(pack) is not dict: raise ValueError("invalid catalog")
    if set(pack)=={"inline"}: return pack["inline"]
    if set(pack)!={"jobs","contexts","targets"}: raise ValueError("invalid factored catalog")
    ctxs,tgts,refs=pack["contexts"],pack["targets"],pack["jobs"]
    if any(type(m) is not list or not 1<=len(m)<=MAX_JOBS for m in (ctxs,tgts,refs)):
        raise ValueError("invalid bounded catalog")
    if any(type(t) is not dict or set(t)-{"target"} for t in tgts):
        raise ValueError("invalid target table")
    if any(type(c) is not dict or "target" in c for c in ctxs):
        raise ValueError("invalid context table")
    jobs=[]
    for ref in refs:
        if type(ref) is not list or len(ref)!=3: raise ValueError("bad portfolio reference")
        name,c,t=ref
        _uint(c,0,len(ctxs)-1,"context index");_uint(t,0,len(tgts)-1,"target index")
        jobs.append({"id":name,"packet":dict(ctxs[c],**tgts[t])})
    return jobs


def _family(p):
    t=p.get("target")
    if type(t) is dict:
        s=p.get("objects",{}); on=t.get("on")
        names=s.get(on,{}) if type(s) is dict and type(on) is str else {}
        a=names.get("type") if type(names) is dict else None
        return (str(a)[:128],str(t.get("type"))[:128])
    return ("legacy",str(p.get("kind"))[:128])


def _score(group, times, costs, last, progress):
    # Verified outcomes per paid unit, with a one-outcome/one-probe prior.
    # No transfer of proof status between members of a family. Favor unseen
    # families in exploration rounds, not by interpreting a score as a proof.
    ok,paid=times[group],costs[group]
    return (1+ok+Fraction(progress,1+progress))/(1+paid+last)


def run(request, *, resume=None):
    """Run on local JSON. Returned checkpoint is self-contained and untrusted on input.

    A changed job list can reuse an old checkpoint: only exact contract keys
    remain eligible. Numerical effort hints can change order, never truth.
    """
    from .engine import research, verify, _exact_goal
    start, cpu = perf_counter_ns(),process_time_ns()
    if type(request) is not dict: raise ValueError("expected objective portfolio")
    if set(request)-{"jobs","resume","budget","policy","quantum","reuse","wall_ms","cpu_ms","input_bytes_limit"}:
        raise ValueError("unrecognized portfolio field")
    budget=_uint(request.get("budget",256),1,MAX_WORK,"budget")
    q=_uint(request.get("quantum",16),1,MAX_WORK,"quantum")
    policy=request.get("policy","adaptive"); reuse=request.get("reuse",True)
    if policy not in ("adaptive","fifo") or type(reuse) is not bool: raise ValueError("unknown policy or reuse flag")
    wall_ms=_uint(request.get("wall_ms",120000),1,120000,"wall_ms")
    cpu_ms=_uint(request.get("cpu_ms",120000),1,120000,"cpu_ms")
    byte_cap=_uint(request.get("input_bytes_limit",4000000),128,4000000,"input_bytes_limit")
    if resume is not None:
        if "resume" in request: raise ValueError("two checkpoint sources")
        request={**request,"resume":resume}
    data=wire(request)
    if len(data)>byte_cap: raise ValueError("portfolio input exceeds configured byte limit")
    req=json.loads(data)
    old=req.get("resume")
    if old is not None:
        if type(old) is not dict or set(old)!={"schema","catalog","catalog_key","certificates","effort"} or old["schema"]!=SCHEMA:
            raise ValueError("unknown checkpoint")
        if old["catalog_key"]!=digest(old["catalog"]): raise ValueError("checkpoint catalog digest mismatch")
        previous=_unpack(old["catalog"])
        if any(type(old[n]) is not dict or len(old[n])>MAX_JOBS for n in ("certificates","effort")):
            raise ValueError("invalid receipt or effort table")
    else: previous=None
    jobs=req.get("jobs",previous)
    catalog,goals=_pack(jobs); names=[j["id"] for j in jobs]
    keys={name:catalog["jobs"][name][2] for name in names}
    if reuse:
        slots=list(dict.fromkeys(keys.values())); key=lambda s:s
    else:
        slots=names; key=keys.__getitem__
    rank={s:i for i,s in enumerate(slots)}
    groups={s:_family(goals[key(s)]) for s in slots}
    hints=(old or {}).get("effort",{}) if reuse else {}
    last={s:_uint(hints.get(key(s),0),0,MAX_WORK,"historical grant") for s in slots}
    cache=(old or {}).get("certificates",{}) if reuse else {}
    seen_cache=set(); checked={}; best={}; progress=defaultdict(set); status={}; settled=set(); pay=defaultdict(int); wins=defaultdict(int)
    nspent=defaultdict(int); attempts=defaultdict(int); trace=[]
    charged=used=checks=hits=rejects=0
    reason="agenda complete"
    def deadline():
        return ((perf_counter_ns()-start)>=wall_ms*1000000 or (process_time_ns()-cpu)>=cpu_ms*1000000)
    def admit(slot, cert):
        nonlocal checks
        checks+=1
        if type(cert) is not dict: return None
        v=verify(goals[key(slot)],cert)
        if v.get("accepted") is not True: return None
        if v.get("polarity")=="refutation": return "refuted"
        if v.get("finish")=="inconsistent_premises": return "inconsistent_premises"
        if cert.get("kind")=="discovery51_receipt": return "verified"  # current routes certify original target
        return "verified" if _exact_goal(goals[key(slot)],cert) else "partial"
    def keep(s,cert,kind):
        k=key(s); old_kind=best.get(k)
        if {old_kind,kind}=={"verified","refuted"}: raise RuntimeError("inconsistent independently replayed polarities")
        if not old_kind or kind!="partial":
            best[k]=kind;checked[k]=cert
        status[s]=kind
    for s in slots:
        k=key(s)
        if k not in cache: continue
        if charged>=budget or deadline(): break
        charged+=1;seen_cache.add(k);kind=admit(s,cache[k])
        if kind is None: rejects+=1; last[s]=0; continue
        keep(s,cache[k],kind);hits+=1
        if kind!="partial": settled.add(s)
    while len(settled)<len(slots):
        left=budget-charged
        if deadline(): reason="cooperative time limit";break
        if left<=1: reason="logical budget";break
        # A deterministic retry with identical or lower grant has no new
        # mathematical evidence; wait for a usable increase or a fresh job.
        viable=[s for s in slots if s not in settled and last[s]<left-1]
        if not viable: reason="no larger grant fits";break
        if policy=="fifo":
            s=viable[0]; grant=left-1
        else:
            # At least one grant in every four goes to the least tried job;
            # others use observed family yield/cost and a cheap-first prior.
            # Doubling guarantees a long-horizon arm can receive a real grant
            # as funds permit; any failed preliminary runs are charged in full.
            if len(trace)%4==0: s=min(viable,key=lambda a:(attempts[a],nspent[a],rank[a]))
            else: s=max(viable,key=lambda a:(_score(groups[a],wins,pay,last[a],len(progress[a])),-attempts[a],-rank[a]))
            remaining=len(slots)-len(settled)
            fair_share=max(1,left//remaining-1)
            grant=min(left-1,max(q,last[s]*2,fair_share))
        out=research(goals[key(s)],budget=grant,evaluation=True,learn=False)
        cost=_uint(out["work"],0,grant,"backend work")
        charged+=cost+1;used+=cost;attempts[s]+=1;nspent[s]+=cost+1;pay[groups[s]]+=cost+1
        cert=out.get("certificate"); kind=admit(s,cert) if cert is not None else None
        if kind is not None:
            keep(s,cert,kind)
            if kind!="partial": settled.add(s)
            if kind in ("refuted","verified"): wins[groups[s]]+=1
        if cert is not None and kind is None: rejects+=1
        # Searcher-local subgoal identifiers inform priority, never proof.
        # Rediscovering the same obligation at higher fuel adds no credit.
        progress[s].update(x for x in out.get("verified_subgoals",[]) if isinstance(x,str))
        trace.append({"key":key(s),"grant":grant,"used":cost,"status":kind or "open","intermediate_goals":len(progress[s])})
        prior=last[s];last[s]=grant
        # Do not infer mathematical impossibility from an unfinished backend.
        # Prior under-spend alone is not evidence of saturation: some backends
        # require a larger single indivisible operation before charging it.
        exhausted=out.get("missing_capabilities",[])
        if kind is None and cost==0 and not out.get("trace") and exhausted and not any("budget" in msg for msg in exhausted):
            settled.add(s)
        elif policy=="fifo" or (prior and grant>=MAX_WORK-1):
            settled.add(s)
    # Use a single proof per distinct contract, even in a no-reuse run, but
    # do not credit an unsolved alias from another independent no-reuse job.
    statuses={n:{"key":keys[n],"status":status.get(keys[n] if reuse else n,"open")} for n in names}
    effort={}
    for s in slots:
        k=key(s)
        if (last[s] and k not in checked) or status.get(s)=="partial":
            effort[k]=max(effort.get(k,0),last[s])
    # Preserve unchecked old certificates as *untrusted checkpoint candidates*
    # only; next invocation always replays them. They confer no result now.
    pending={k:v for k,v in cache.items() if k in goals and k not in seen_cache}
    compact_catalog=_compact(jobs,catalog)
    snapshot={"schema":SCHEMA,"catalog":compact_catalog,"catalog_key":digest(compact_catalog),"certificates":dict(pending,**checked),"effort":effort}
    flat_size=len(wire(jobs)); packed_size=len(wire(compact_catalog))
    snapshot_size=len(wire(snapshot))
    try:
        import resource
        peak=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
        rss=int(peak*1024 if sys.platform.startswith("linux") else peak) if sys.platform.startswith("linux") or sys.platform=="darwin" else None
    except (ImportError,AttributeError):
        rss=None
    return {"status":"completed" if all(r["status"] in ("verified","refuted") for r in statuses.values()) else "open",
            "stop":reason,"results":statuses,"checkpoint":snapshot,"trace":trace,
            "metrics":{"distinct_contracts":len(goals),"jobs":len(jobs),"logical_charged":charged,
                       "provider_work":used,"search_calls":len(trace),"boundary_replays":checks,
                       "checkpoint_hits":hits,"rejected_receipts":rejects,"flat_job_bytes":flat_size,
                       "packed_catalog_bytes":packed_size,"checkpoint_bytes":snapshot_size,
                       "process_lifetime_peak_rss_bytes":rss,"local_host_calls":0,"host_tokens":None,"cpu_ns":process_time_ns()-cpu,"wall_ns":perf_counter_ns()-start},
            "scope":"Only original-target replay settles a result; open/partial is not impossibility. Logical work excludes replay arithmetic, reported clocks include it. No inference or token estimate."}
