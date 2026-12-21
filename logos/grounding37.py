"""Permanently scoped semantic admission for two reviewed benign source anchors.

No raw legacy history is loaded. A manuscript-level join cannot become a
verified historical trajectory. The only replayable trajectories are fixed,
newly generated finite examples tied to source technique annotations.
"""
from fractions import Fraction
from hashlib import sha256
from itertools import product
import json
from pathlib import Path

from .morphe import key, wire

SOURCE_PIN="3bdd64c5841c10a8535f056a1d35b4291522d3fbccd41c41842f3f67dbc6a19b"
SOURCE_COMMIT="25d68c071b4859f800ddbe07a3d51f37830104d2"
SCHEMA="logos-grounding37-v1"
S432="NOUS-M432-root-components"
S336="NOUS-M336-markov-gluing"
T432="curated-M432-oriented-forest-01"
T336="curated-M336-binary-gluing-01"
ALLOW={
 S432:("01dd9e0c56b84f77c2051379e1202821bc2164cd","double_counting"),
 S336:("37305e19574ff62ea248fe2b255cb94d726bffba","local_to_global"),
}
SOURCES_FOR={T432:S432,T336:S336}


def _source_rows():
    path=Path(__file__).resolve().parents[1]/"knowledge"/"semantic_paideia_historical.json"
    raw=path.read_bytes()
    if len(raw)>16384 or sha256(raw).hexdigest()!=SOURCE_PIN:
        raise ValueError("reviewed source allowlist pin mismatch")
    rows=json.loads(raw)
    if type(rows) is not list or len(rows)!=len(ALLOW) or {r["id"] for r in rows}!=set(ALLOW):
        raise ValueError("reviewed source manifest scope")
    for r in rows:
        b,m=ALLOW[r["id"]]
        if (r["domain"]!="graph" or r["provenance"]["origin"]!="source_reviewed" or
            r["provenance"]["revision"]!=SOURCE_COMMIT or r["evidence"]["git_blob"]!=b or
            r["mechanism"]!=m or r["instance"] is not None):
            raise ValueError("source role or provenance mismatch")
    return {r["id"]:r for r in rows}


def source(source_id):
    if type(source_id) is not str or source_id not in ALLOW:
        raise ValueError("source not individually reviewed")
    r=_source_rows()[source_id]
    return dict(tier="source_reviewed_manuscript",admitted_source=True,
                legacy_trace_join=None,admitted_legacy_trajectory=False,
                reviewed_record_hash=key(r),record=r,
                limits="Manuscript-level role assessment, not a certified original proof or historical trace.")


def _forest():
    return dict(vertices=8,arcs=[[0,1],[2,1],[3,2],[5,6],[7,6]],roots=[1,4,6])


def _gluing():
    return dict(kind="finite_binary_markov_gluing",vertices=4,
                bags=[dict(variables=[0,1],mass=[[1,4],[1,4],[1,8],[3,8]]),
                      dict(variables=[1,2],mass=[[3,8],0,[5,8],0]),
                      dict(variables=[2,3],mass=[[1,3],[2,3],0,0])],
                tree=[[0,1],[1,2]])


def _claim(t):
    if t==T432:
        return dict(statement="Every component of the submitted oriented forest has one root.",
                    assumptions=["finite simple oriented forest","roots have outdegree zero",
                                 "every nonroot has outdegree one"],
                    proof_role="count the same arcs from tails and from the underlying tree",
                    scope="explicit eight-vertex instance, including its isolated vertex")
    if t==T336:
        return dict(statement="The constructed joint law has exactly the submitted bag marginals.",
                    assumptions=["finite binary bags with probability laws","running-intersection tree",
                                 "consistent adjacent separator marginals"],
                    proof_role="assemble local conditional factors and check global marginals",
                    scope="explicit four-variable binary instance, including a zero separator assignment")
    raise ValueError("trajectory not allowlisted")


def _forest_generate(d):
    n=d["vertices"]; roots=set(d["roots"])
    neighbors=[set() for _ in range(n)];out=[0]*n
    for a,b in d["arcs"]:
        neighbors[a].add(b);neighbors[b].add(a);out[a]+=1
    remaining=set(range(n)); comps=[]
    while remaining:
        queue=[min(remaining)];seen={queue[0]}
        for v in queue:
            for u in sorted(neighbors[v]-seen):
                seen.add(u);queue.append(u)
        remaining-=seen
        comps.append(sorted(seen))
    ledger=[]
    for c in comps:
        s=set(c);q=len(c);a=len(s&roots);e=sum(x in s for x,_ in d["arcs"])
        ledger.append(dict(component=c,vertices=q,roots=a,edges=e,outdegree=sum(out[v] for v in c),
                           nonroots=q-a,tree_edge_count=q-1))
    return dict(steps=[dict(rule="orient_edges",outdegrees=out),
                       dict(rule="form_undirected_components",components=comps),
                       dict(rule="double_count_outdegrees_and_edges",ledger=ledger)],
                result=dict(component_roots=[sorted(set(c)&roots) for c in comps]))


def _forest_replay(d,payload):
    n=d["vertices"];roots=set(d["roots"])
    pred=list(range(n));heads=[0]*n
    def find(a):
        while pred[a]!=a:
            a=pred[a]
        return a
    seen=set()
    for a,b in d["arcs"]:
        p=tuple(sorted((a,b)))
        if type(a) is not int or type(b) is not int or not 0<=a<n or not 0<=b<n or a==b or p in seen:
            return False
        seen.add(p)
        aa,bb=find(a),find(b)
        if aa==bb:
            return False
        pred[aa]=bb;heads[a]+=1
    if not roots<=set(range(n)) or any(h!=int(v not in roots) for v,h in enumerate(heads)):
        return False
    groups={}
    for v in range(n):
        groups.setdefault(find(v),[]).append(v)
    comps=sorted(groups.values())
    ledger=[]; singleton_roots=[]
    for c in comps:
        V=set(c);q=len(V);a=len(V&roots)
        e=sum(x in V and y in V for x,y in seen)
        h=sum(heads[v] for v in V)
        if not(q>=1 and a<=q and q-a==h==e==q-1 and a==1):
            return False
        ledger.append(dict(component=c,vertices=q,roots=a,edges=e,outdegree=h,
                           nonroots=q-a,tree_edge_count=q-1))
        singleton_roots.append(sorted(V&roots))
    expected=dict(steps=[dict(rule="orient_edges",outdegrees=heads),
                         dict(rule="form_undirected_components",components=comps),
                         dict(rule="double_count_outdegrees_and_edges",ledger=ledger)],
                  result=dict(component_roots=singleton_roots))
    return wire(payload)==wire(expected)


def _f(v):
    if type(v) is int and v.bit_length()<=128:
        return Fraction(v)
    if (type(v) is list and len(v)==2 and all(type(a) is int and a.bit_length()<=128 for a in v)
        and v[1]>0):
        return Fraction(*v)
    raise ValueError("bounded rational")


def _dump(x):
    return x.numerator if x.denominator==1 else [x.numerator,x.denominator]


def _masses(variables,values,selected):
    weights={bit:Fraction(0) for bit in product((0,1),repeat=len(selected))}
    ix=[variables.index(v) for v in selected]
    for a,w in zip(product((0,1),repeat=len(variables)),values,strict=True):
        weights[tuple(a[i] for i in ix)]+=w
    return weights


def _wire_table(m):
    return [_dump(m[k]) for k in sorted(m)]


def _gluing_shape(d):
    # A separate exact check against this fixture, not the gluing generator.
    n=d["vertices"]; bags=d["bags"];es=d["tree"]
    if not 2<=len(bags)<=8 or not 1<=n<=10 or len(es)!=len(bags)-1:
        raise ValueError("finite tree shape")
    read=[]; adj=[set() for _ in bags]
    for u,v in es:
        if u==v or v in adj[u]:
            raise ValueError("tree edge")
        adj[u].add(v);adj[v].add(u)
    reached={0}; queue=[0]
    for u in queue:
        for v in sorted(adj[u]-reached):
            reached.add(v);queue.append(v)
    if len(reached)!=len(bags):
        raise ValueError("disconnected bag tree")
    for bag in bags:
        variables=bag["variables"];m=list(map(_f,bag["mass"]))
        if (not variables or len(set(variables))!=len(variables) or not set(variables)<=set(range(n))
            or len(m)!=2**len(variables) or min(m)<0 or sum(m)!=1):
            raise ValueError("finite bag law")
        read.append((variables,m))
    for var in range(n):
        support={j for j,(vs,_) in enumerate(read) if var in vs}
        if not support:
            raise ValueError("bag cover")
        got={min(support)};todo=list(got)
        for j in todo:
            for k in sorted((adj[j]&support)-got):
                got.add(k);todo.append(k)
        if got!=support:
            raise ValueError("running-intersection failure")
    sep=[]
    for a,b in sorted(es):
        u,M=read[a];v,N=read[b];common=sorted(set(u)&set(v))
        left,right=_masses(u,M,common),_masses(v,N,common)
        if left!=right:
            raise ValueError("separator laws disagree")
        sep.append(((a,b),common,left))
    return read,sep


def _gluing_ledger(d,joint):
    read,sep=_gluing_shape(d); n=d["vertices"]
    if type(joint) is not list or len(joint)!=2**n:
        raise ValueError("joint table size")
    values=list(map(_f,joint))
    if min(values)<0 or sum(values)!=1:
        raise ValueError("joint law not normalized")
    zeros=0
    for bits,w in zip(product((0,1),repeat=n),values,strict=True):
        numerator=Fraction(1); denominator=Fraction(1)
        for vars_,M in read:
            index=0
            for i in vars_:
                index=2*index+bits[i]
            numerator*=M[index]
        for _,vs,table in sep:
            denominator*=table[tuple(bits[i] for i in vs)]
        if not denominator:
            if w or numerator:
                raise ValueError("nonzero mass on a zero separator")
            zeros+=1
        elif w*denominator!=numerator:
            raise ValueError("tree product identity failed")
    marginals=[]
    for vs,M in read:
        got=_masses(list(range(n)),values,vs)
        if _wire_table(got)!=list(map(_dump,M)):
            raise ValueError("bag marginal mismatch")
        marginals.append(dict(variables=vs,mass=_wire_table(got)))
    return dict(steps=[dict(rule="validate_running_intersection",vertices=n,tree=d["tree"]),
                       dict(rule="match_separator_marginals",separators=[
                           dict(edge=list(e),variables=vs,mass=_wire_table(M)) for e,vs,M in sep
                       ]),
                       dict(rule="check_tree_product",full_assignments=len(values),
                            zero_separator_assignments=zeros),
                       dict(rule="replay_each_bag_marginal",marginals=marginals)],
                result=dict(joint=list(map(_dump,values)),mass=1))


def _inputs(t):
    return _forest() if t==T432 else _gluing()


def trajectory(trajectory_id):
    if type(trajectory_id) is not str or trajectory_id not in SOURCES_FOR:
        raise ValueError("trajectory not individually curated")
    s=source(SOURCES_FOR[trajectory_id]); d=_inputs(trajectory_id)
    if trajectory_id==T432:
        payload=_forest_generate(d)
    else:
        from .markov_gluing import solve
        constructive=solve(d)
        if constructive["status"]!="proved":
            raise AssertionError("no joint candidate for curated instance")
        payload=_gluing_ledger(d,constructive["certificate"]["joint"])
    cert=dict(schema=SCHEMA,trajectory_id=trajectory_id,source_id=SOURCES_FOR[trajectory_id],
              source_record_hash=s["reviewed_record_hash"],scope_hash=key(d),input=d,
              claim=_claim(trajectory_id),payload=payload)
    check=verify(cert)
    if check["status"]!="verified":
        raise AssertionError("curated trajectory failed replay")
    return dict(certificate=cert,replay=check)


def verify(cert):
    """Receives evidence, not caller assertions of tier, origin, or provenance."""
    try:
        want={"schema","trajectory_id","source_id","source_record_hash","scope_hash","input","claim","payload"}
        if type(cert) is not dict or set(cert)!=want or cert["schema"]!=SCHEMA:
            raise ValueError("certificate fields")
        t=cert["trajectory_id"]
        if type(t) is not str or t not in SOURCES_FOR or cert["source_id"]!=SOURCES_FOR[t]:
            raise ValueError("unreviewed source or trajectory")
        anchor=source(SOURCES_FOR[t])
        d=_inputs(t)
        if (cert["source_record_hash"]!=anchor["reviewed_record_hash"] or cert["scope_hash"]!=key(d)
            or wire(cert["input"])!=wire(d) or wire(cert["claim"])!=wire(_claim(t))):
            raise ValueError("source provenance or exact scope mismatch")
        if t==T432:
            if not _forest_replay(d,cert["payload"]):
                raise ValueError("forest count replay failed")
        else:
            payload=cert["payload"]
            audited=_gluing_ledger(d,payload["result"]["joint"])
            if wire(audited)!=wire(payload):
                raise ValueError("gluing ledger replay failed")
    except (ValueError,TypeError,KeyError,IndexError,RecursionError):
        return dict(status="rejected")
    return dict(status="verified",tier="new_curated_mechanically_replayed",
                verified_scope=_claim(t)["scope"],legacy_trace_join=None,
                admitted_legacy_trajectory=False,certificate_hash=key(cert))


def status():
    checked=[trajectory(t)["replay"] for t in sorted(SOURCES_FOR)]
    return dict(
        legacy=dict(structural_rows=24749,preliminary_grounded=4051,pending=20698,
                    proposed_chains=6566,expert_steps=6580,multiple_choice_steps=677,
                    source_revision="4243ed1338fcfd3ed9dfe6ccb8e8c457f3d432e5",
                    source_path="legacy/semantic/summary.json",
                    source_blob="e6877e8e0c163bc4d855b23a488214201708878b",
                    verified_proof_trajectories_admitted=0),
        tiers=[
            dict(tier="legacy_structural_only",count=24749,eligible_for_verified_proof_learning=False),
            dict(tier="source_reviewed_manuscript",count=len(_source_rows()),eligible_for_verified_proof_learning=False),
            dict(tier="new_curated_mechanically_replayed",count=sum(x["status"]=="verified" for x in checked),
                 eligible_for_verified_proof_learning="only the original finite verified scope"),
        ],
        blockers=["Missing immutable trace-ID to reviewed source-span links.",
                  "Missing sequent-level premise/conclusion typing and independent replay for legacy rows.",
                  "Existing source annotations identify a manuscript and method, not a historical proof trajectory."],
    )


def train(certificates,epochs=16):
    """Method-label supervision gated by exact finite replay, not proof rewards."""
    if type(certificates) is not list or len(certificates)!=len(SOURCES_FOR):
        raise ValueError("one verified receipt per reviewed method")
    checked={}
    for cert in certificates:
        receipt=verify(cert)
        if receipt["status"]!="verified" or cert["trajectory_id"] in checked:
            raise ValueError("unreplayed or repeated curated receipt")
        checked[cert["trajectory_id"]]=receipt["certificate_hash"]
    if checked.keys()!=SOURCES_FOR.keys():
        raise ValueError("both individually curated proof roles are required")
    from .semantic_paideia import train as fit
    anchors=_source_rows()
    model=fit([anchors[SOURCES_FOR[t]] for t in sorted(checked)],epochs)
    return dict(status="source_method_supervision_fit",model=model,model_hash=key(model),
                verified_new_finite_receipts=checked,reviewed_source_roles=len(checked),
                legacy_trajectories_admitted=0,evaluation=None,
                limit="Two source mechanism labels with verified finite controls; not proof-solving feedback.")


def dispatch(command,d):
    cmd=command.upper().removeprefix("FRONTIER ").removeprefix("LOGOS ")
    schema={"GROUNDING STATUS":set(),"GROUNDING SOURCE":{"source_id"},
            "GROUNDING TRAJECTORY":{"trajectory_id"},"GROUNDING VERIFY":{"certificate"},
            "GROUNDING TRAIN":{"certificates"}}
    if cmd not in schema or type(d) is not dict or set(d)!=schema[cmd] or len(wire(d))>256000:
        raise ValueError("grounding command scope")
    if cmd=="GROUNDING STATUS":
        return status()
    if cmd=="GROUNDING SOURCE":
        return source(d["source_id"])
    if cmd=="GROUNDING TRAJECTORY":
        return trajectory(d["trajectory_id"])
    if cmd=="GROUNDING TRAIN":
        return train(d["certificates"])
    return verify(d["certificate"])
