"""KOSMOS: citeable typed retrieval without importing a theorem or running a monitor."""
from copy import deepcopy
from dataclasses import dataclass
from datetime import datetime, timezone
import re

from .literature import SOURCES
from .morphe import key, read, sort, wire

SCHEMA = "kosmos35-reviewed-scope-v1"
MAX_PREMISE_TRIALS = 1024
TRUST_BOUNDARY = (
    "Comparison of reviewed local statement records only; no source proof is imported "
    "or locally certified, and no novelty conclusion follows."
)
GRAPH_SORT = "graph:finite-simple-undirected:v1"
DYADIC = "graph:erdos60:power-of-two-parameter:v1"
PLANE_ORDER = "graph:erdos60:order-equals-q-squared-plus-q-plus-one:v1"
LARGE = "graph:erdos60:source-specific-sufficiently-large:q:v1"
EX_THRESHOLD = "graph:erdos60:above-true-c4-free-extremal-edge-number:v1"
C4_BOUND = "graph:erdos60:ordinary-unlabelled-c4-copy-count-at-least-q-minus-one:v1"

RECORDS = (
    dict(record="lean-and-comm-forward", source_ids=("LeanAndComm",),
         scope_kind="direction_of_formal_library_declaration",
         mir=dict(objects={"P":"Bool","Q":"Bool"},context=[["and","P","Q"]],goal=["and","Q","P"]),
         semantic_ids={}, roles=("swap_conjunction","reconstruct_from_two_proofs")),
    dict(record="m432-root-balance-arithmetic", source_ids=("M432",),
         scope_kind="extracted_arithmetic_obligation_not_full_manuscript_theorem",
         mir=dict(objects={"n":"Z","r":"Z","e":"Z"},
                  context=[["le",1,"n"],["le",0,"r"],["le","r","n"],
                           ["eq",["add","r","e"],"n"],["eq",["add",1,"e"],"n"]],
                  goal=["eq","r",1]),
         semantic_ids={}, roles=("component_count_balance","obtain_both_count_identities_before_reuse")),
    dict(record="hmy21-dyadic-c4-lower-bound", source_ids=("HMY21","HMY19"),
         scope_kind="restricted_published_conclusion_with_extremal_threshold_context",
         mir=dict(objects={"G":"Graph","q":"N"},
                  signature={"dyadic":["N","Bool"],"plane_order":["Graph","N","Bool"],
                             "sufficiently_large":["N","Bool"],"above_ex":["Graph","Bool"],
                             "q_minus_one_c4":["Graph","N","Bool"]},
                  context=[["dyadic","q"],["plane_order","G","q"],["sufficiently_large","q"],["above_ex","G"]],
                  goal=["q_minus_one_c4","G","q"]),
         semantic_ids={"sort:Graph":GRAPH_SORT,"symbol:dyadic":DYADIC,
                       "symbol:plane_order":PLANE_ORDER,"symbol:sufficiently_large":LARGE,
                       "symbol:above_ex":EX_THRESHOLD,"symbol:q_minus_one_c4":C4_BOUND},
         roles=("restricted_extremal_control","retain_actual_threshold_and_order_family")),
    dict(record="mathlib-continuity-product-map", source_ids=("MathlibProdMap",),
         scope_kind="formal_library_declaration_with_typed_product_representation",
         mir=dict(objects={"f":"FirstMap","g":"SecondMap"},
                  signature={"continuous_f":["FirstMap","Bool"],"continuous_g":["SecondMap","Bool"],
                             "product_map":["FirstMap","SecondMap","ProductMap"],
                             "continuous_product":["ProductMap","Bool"]},
                  context=[["continuous_f","f"],["continuous_g","g"]],
                  goal=["continuous_product",["product_map","f","g"]]),
         semantic_ids={
             "sort:FirstMap":"topology:arbitrary-continuity-map:X-to-Xprime:v1",
             "sort:SecondMap":"topology:arbitrary-continuity-map:Y-to-Yprime:v1",
             "sort:ProductMap":"topology:map:XXY-to-XprimeXYprime:product-topologies:v1",
             "symbol:continuous_f":"topology:global-continuity-first-map:v1",
             "symbol:continuous_g":"topology:global-continuity-second-map:v1",
             "symbol:product_map":"topology:binary-cartesian-product-map:v1",
             "symbol:continuous_product":"topology:global-continuity-product:v1",
         }, roles=("decompose_product_continuity","not_inverse_continuity")),
)

# Directed references concern provenance/citation, never logical implication.
CITATIONS = (
    ("HHKK26","HMY19","bibliographic reference [5]"),
    ("HSS25","HuShen","bibliographic reference [8]"),
    ("Uyar26","HSS25","author reports re-formalizing related known cases"),
    ("Uyar26","HuShen","author reports re-formalizing related known cases"),
)


def _fields(d,req,optional=()):
    if type(d) is not dict or not set(req)<=set(d)<=set(req)|set(optional):
        raise ValueError("missing or unexpected KOSMOS field")


def _sources(ids):
    if (type(ids) is not list or len(ids)>32
            or any(type(i) is not str or i not in SOURCES for i in ids)
            or len(ids)!=len(set(ids))):
        raise ValueError("an explicit list of distinct curated source IDs is required")
    return tuple(sorted(ids))


def _semantic_ids(x):
    label=re.compile(r"(?:sort|symbol):[A-Za-z_][A-Za-z_0-9]{0,63}\Z")
    value=re.compile(r"[A-Za-z][A-Za-z0-9_.:/-]{0,127}\Z")
    if (type(x) is not dict or len(x)>128
            or any(type(k) is not str or not label.fullmatch(k)
                   or type(v) is not str or not value.fullmatch(v) for k,v in x.items())):
        raise ValueError("semantic IDs must be bounded names from the explicit source glossary")
    return x


def _check_mir(request):
    _fields(request,("goal",),("objects","signature","domains","context"))
    todo=[(request,0)]
    visited=0
    while todo:
        raw, depth=todo.pop()
        visited+=1
        if visited>2500 or depth>48:
            raise ValueError("MIR retrieval scope budget")
        if type(raw) is dict:
            todo.extend((x,depth+1) for x in raw.values())
        elif isinstance(raw,(list,tuple)):
            todo.extend((x,depth+1) for x in raw)
    if len(wire(request))>30000:
        raise ValueError("MIR retrieval size budget")
    return read(request)


def _tree(t, env, sig, binders=()):
    """Weak exact semantics: α-normalized, typed structural MIR only."""
    tp=sort(t,env,sig)
    if type(t) is int:
        return "literal",tp,t,()
    if type(t) is str:
        if t in binders:
            return "bound",tp,binders.index(t),()
        return "free",tp,t,()
    op,*args=t
    if op in ("forall","exists"):
        name,typ,body=args
        return "bind",tp,(op,typ),(_tree(body,{**env,name:typ},sig,(name,)+binders),)
    return "apply",tp,op,tuple(_tree(x,env,sig,binders) for x in args)


def _normalize(request):
    s=_check_mir(request)
    env,sig=request.get("objects",{}),request.get("signature",{})
    return _tree(s.G[0],env,sig),tuple(_tree(h,env,sig) for h in s.gamma)


def _closed_from_outer(node, depth=0):
    k,_,v,children=node
    if k=="bound":
        return v<depth
    return all(_closed_from_outer(c,depth+(k=="bind")) for c in children)


def _match(pattern, value, subs):
    """Free source variables are schematic; substitutions cannot capture."""
    k,typ,v,a=pattern
    x,other,w,b=value
    if typ!=other:
        return False
    if k=="free":
        if v in subs:
            return subs[v]==value
        if not _closed_from_outer(value):
            return False
        subs[v]=value
        return True
    if k!=x or v!=w or len(a)!=len(b):
        return False
    return all(_match(c,d,subs) for c,d in zip(a,b,strict=True))


def _premises(requirements,context,start):
    """Witness every premise under one substitution; never silently add one."""
    trials=0
    best=(start,())
    exhausted=False

    def walk(i,sub,matches):
        nonlocal trials,best,exhausted
        if len(matches)>len(best[1]):
            best=(sub,matches)
        if i==len(requirements):
            return sub,matches
        for j,h in enumerate(context):
            if trials>=MAX_PREMISE_TRIALS:
                exhausted=True
                break
            trials+=1
            env=dict(sub)
            if _match(requirements[i],h,env):
                ans=walk(i+1,env,matches+(j,))
                if ans is not None:
                    return ans
                if exhausted:
                    break
        return None
    full=walk(0,dict(start),())
    env,mapping=full if full is not None else best
    return (full is not None,env,mapping,trials,exhausted)


def _current_snapshot():
    return key([SCHEMA,RECORDS,SOURCES,CITATIONS])


def _citation_sources(ids):
    return [dict(deepcopy(SOURCES[ident]),id=ident,provenance_digest=key(SOURCES[ident])) for ident in ids]


def _query(d):
    ids=_sources(d["source_ids"])
    symbols=_semantic_ids(d.get("semantic_ids",{}))
    req=d["request"]
    goal,ctx=_normalize(req)
    return ids,symbols,req,goal,ctx


def retrieve(d):
    _fields(d,("action","request","source_ids"),("semantic_ids","limit"))
    ids,symbols,req,goal,ctx=_query(d)
    limit=d.get("limit",8)
    if type(limit) is not int or not 1<=limit<=32:
        raise ValueError("retrieval result limit")
    allowed=set(ids)
    snapshot=_current_snapshot()
    query_digest=key([req,symbols,ids])
    hits=[]
    inspected=0
    for r in RECORDS:
        if not set(r["source_ids"])<=allowed:
            continue
        inspected+=1
        predicate,hypotheses=_normalize(r["mir"])
        subs={}
        if not _match(predicate,goal,subs):
            continue
        needed={
            k:v for k,v in r["semantic_ids"].items() if symbols.get(k)!=v
        }
        a,b=r["mir"].get("domains",{}),req.get("domains",{})
        # Conservatively reject changes to a nominal model used by the source.
        used_sorts=_sorts([predicate,*hypotheses])
        conflicts=[name for name in sorted(used_sorts) if (name in a or name in b) and a.get(name)!=b.get(name)]
        full,env,mapping,trials,exhausted=_premises(hypotheses,ctx,subs)
        if needed or conflicts:
            outcome="semantic_context_mismatch"
        elif full:
            outcome="scope_compatible"
        elif exhausted:
            outcome="compatibility_search_open"
        else:
            outcome="missing_hypotheses"
        record_digest,substitutions=key(r),key(env)
        hit=dict(record=r["record"],record_digest=record_digest,outcome=outcome,
                         scope_kind=r["scope_kind"],source_ids=list(r["source_ids"]),
                         citations=_citation_sources(r["source_ids"]),typed_role=list(r["roles"]),
                         premise_positions=list(mapping),remaining_source_hypotheses=deepcopy(
                             r["mir"].get("context",[])[len(mapping):]),
                         required_semantic_ids=needed,domain_conflicts=conflicts,
                         substitution_digest=substitutions,trials=trials,
                         proof_imported=False,locally_verified=False)
        if full and outcome=="scope_compatible":
            hit["scope_receipt"]=dict(schema=SCHEMA,query_digest=query_digest,snapshot=snapshot,
                                      record=r["record"],record_digest=record_digest,
                                      premise_positions=list(mapping),substitution_digest=substitutions)
        hits.append(hit)
    ranking={"scope_compatible":0,"missing_hypotheses":1,"compatibility_search_open":2,"semantic_context_mismatch":3}
    hits.sort(key=lambda x:(ranking[x["outcome"]],x["record"]))
    # Coverage is computed before display truncation.
    compatible=sum(h["outcome"]=="scope_compatible" for h in hits)
    return dict(status="screened",scope=TRUST_BOUNDARY,results=hits[:limit],
                compatible_records=compatible,matched_conclusions=len(hits),
                inspected_records=inspected,unshown_records=max(0,len(hits)-limit),
                authorized_sources=list(ids),snapshot=snapshot,query_digest=query_digest,
                proof_imported=False)


def _sorts(nodes):
    out=set()
    pending=list(nodes)
    while pending:
        form,typ,value,sub=pending.pop()
        out.add(typ)
        if form=="bind":
            out.add(value[1])
        pending.extend(sub)
    return out


def recheck_scope(d):
    _fields(d,("action","request","source_ids","receipt"),("semantic_ids",))
    received=d["receipt"]
    if type(received) is not dict or len(wire(received))>4000:
        raise ValueError("an actual bounded scope receipt is required")
    req={k:v for k,v in d.items() if k!="receipt"}
    report=retrieve(dict(req,action="retrieve",limit=32))
    digest=key(received)
    okay=any("scope_receipt" in r and key(r["scope_receipt"])==digest for r in report["results"])
    return dict(status="scope_rechecked" if okay else "rejected",
                query_digest=report["query_digest"],snapshot=report["snapshot"],
                scope=TRUST_BOUNDARY,proof_imported=False)


def novelty_audit(d):
    report=retrieve(d)
    report["status"]="nonexhaustive_audit"
    report["novelty"]="not_established"
    report["finding"]=("covering_prior_scope_in_reviewed_records" if report["compatible_records"]
                       else "no_covering_record_in_authorized_selection")
    report["limits"]=[
        "No global search was performed.",
        "Matching scoped prior evidence must be checked against the primary source before reuse.",
        "A missing or unmatched record never supports a novelty claim.",
    ]
    return report


def citation_graph(d):
    _fields(d,("action","source_ids","roots"),("depth",))
    ids=set(_sources(d["source_ids"]))
    roots=_sources(d["roots"])
    if not roots or not set(roots)<=ids:
        raise PermissionError("start the citation graph only at authorized source IDs")
    depth=d.get("depth",2)
    if type(depth) is not int or not 0<=depth<=4:
        raise ValueError("citation traversal depth")
    seen=set(roots)
    front=set(roots)
    edges=set()
    excluded=truncated=0
    for step in range(depth+1):
        successors=set()
        for a,b,role in CITATIONS:
            if a not in front:
                continue
            if b not in ids:
                excluded+=1
            elif step>=depth:
                if (a,b,role) not in edges:
                    truncated+=1
            else:
                edges.add((a,b,role))
                if b not in seen:
                    successors.add(b)
        seen.update(successors)
        front=successors
    return dict(status="cited",scope="citation edges are not proof dependencies",
                sources=_citation_sources(sorted(seen)),
                cited_edges=[dict(source=a,target=b,relationship=r) for a,b,r in sorted(edges)],
                authorization_omissions=excluded,depth_omissions=truncated,
                snapshot=_current_snapshot(),proof_imported=False)


@dataclass(frozen=True)
class MonitorGrant:
    """Trusted host adapter token, intentionally not deserializable via KOSMOS."""
    scope: str
    source_ids: tuple
    expiration_utc: datetime


def _utc(dt):
    if not isinstance(dt,datetime) or dt.tzinfo is None or dt.utcoffset() is None:
        raise ValueError("trusted time must have an explicit timezone")
    return dt.astimezone(timezone.utc)


def _monitor_scope(req,symbols,ids):
    return key([SCHEMA,req,symbols,[(i,key(SOURCES[i])) for i in ids]])


def grant_monitor(d, *, user_authorized, expiration):
    """Called only after the host has resolved the user's exact permission.

    No public command is routed to this constructor. This does not send a
    notification, schedule an automation, or create any network capability.
    """
    if user_authorized is not True:
        raise PermissionError("trusted explicit authorization required")
    _fields(d,("action","request","source_ids"),("semantic_ids",))
    if d["action"]!="monitor":
        raise ValueError("grant only applies to this monitor plan")
    ids,sym,req,_,_=_query(d)
    if not ids:
        raise ValueError("a monitor plan needs explicit authorized sources")
    return MonitorGrant(_monitor_scope(req,sym,ids),ids,_utc(expiration))


def monitor(d, *, grant=None, now=None):
    _fields(d,("action","request","source_ids"),("semantic_ids",))
    ids,sym,req,_,_=_query(d)
    scope=_monitor_scope(req,sym,ids)
    if (type(grant) is not MonitorGrant or not ids or grant.scope!=scope
        or ids!=grant.source_ids or now is None or _utc(now)>=grant.expiration_utc):
        return dict(status="authorization_required",scope=scope,
                    network_access=False,scheduled=False)
    return dict(status="offline_plan",scope=scope,source_ids=list(ids),
                compare="for approved snapshots only: exact typed scope and revision digest",
                expiration_utc=grant.expiration_utc.isoformat(),network_access=False,scheduled=False)


def invoke(data, *, grant=None, now=None):
    if type(data) is not dict or type(data.get("action")) is not str:
        raise ValueError("one KOSMOS action required")
    action=data["action"]
    if action=="retrieve":
        return retrieve(data)
    if action=="recheck_scope":
        return recheck_scope(data)
    if action=="novelty_audit":
        return novelty_audit(data)
    if action=="citation_graph":
        return citation_graph(data)
    if action=="monitor":
        return monitor(data,grant=grant,now=now)
    raise ValueError("unknown KOSMOS action")
