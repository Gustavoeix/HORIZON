"""Content-addressed mathematical evidence with explicit provenance and scope.

Bibliography, methods and analogies are descriptive; none is an inference rule.
Verified sequents may be reused only under declared weakening, after replay.
"""
from pathlib import Path
from tempfile import TemporaryDirectory
from urllib.parse import urlsplit

from logos.morphe import alpha, key, read, wire
from .memory import connect

MIR=frozenset(("objects","signature","domains","context","goal"))
KINDS=frozenset(("theorem","proof","definition","method","analogy","episode"))
RELATIONS=frozenset(("depends_on","cites","uses_method","instance_of","analogy_of","proves"))


def _schema(value, allowed, mandatory=()):
    if type(value) is not dict or set(value)-set(allowed) or set(mandatory)-set(value):
        raise ValueError("invalid knowledge record")
    if len(wire(value))>240000:
        raise ValueError("record exceeds limit")
    return value


def _text(x,n):
    if type(x) is not str or not 1 <= len(x) <= n:
        raise ValueError("missing or oversized text")
    return x


def _opts(d):
    return _schema(d,{"request","budget","evaluation","record","limit","id","kinds","tag"})


def _provenance(p):
    _schema(p,{"title","citation","url","locator"},{"title","citation"})
    q={"title":_text(p["title"],250),"citation":_text(p["citation"],1000)}
    if "locator" in p:q["locator"]=_text(p["locator"],250)
    if "url" in p:
        url=_text(p["url"],1000); u=urlsplit(url)
        if u.scheme!="https" or not u.hostname or u.username or u.password:
            raise ValueError("provenance URL must be a plain HTTPS citation")
        q["url"]=url
    return q


def _typed(raw):
    d=_schema(raw,MIR,{"goal"})
    return d,read(d)


def _replay(invoke, request, certificate, budget):
    if type(certificate) is not dict or "action" not in certificate:
        return False
    with TemporaryDirectory() as clean:
        try:
            ans=invoke("VERIFY",dict(request,certificate=certificate,operators=[certificate["action"]],
                              budget=budget,evaluation=True,refresh=True),clean)
        except (ValueError,KeyError,TypeError,PermissionError):
            return False
    return ans.get("status")=="proved"


def _graphroot(root):
    return Path(root)/"knowledge-v1"


def _samedomain(s):
    return key([s.O,alpha(s.G[0])])


def _premises(s):
    return {key(alpha(x)) for x in s.gamma}


def _query(db,kind,pattern):
    return db.query(kind,pattern)


def _node(db,h):
    if type(h) is not str or len(h)!=64 or any(c not in "0123456789abcdef" for c in h):
        raise ValueError("invalid node id")
    q=db.load(h)
    if type(q) is not dict or q.get("schema")!="knowledge-v1":
        raise ValueError("not a knowledge node")
    return q


def _budget(d):
    b=d.get("budget",512)
    if type(b) is not int or not 1<=b<=4096:
        raise ValueError("bounded proof replay budget required")
    return b


def store(d,root,invoke):
    r=_schema(d["record"],{"kind","title","provenance","statement","certificate","tags","links"},
              {"kind","title","provenance"})
    kind=r["kind"]
    if kind not in KINDS:
        raise ValueError("unknown knowledge kind")
    node=dict(schema="knowledge-v1",kind=kind,title=_text(r["title"],250),
              provenance=_provenance(r["provenance"]),authority="reference")
    if "statement" in r:
        request,s=_typed(r["statement"])
        node["statement"]=request
    if kind in ("theorem","proof"):
        if "statement" not in node or not _replay(invoke,request,r.get("certificate"),_budget(d)):
            raise ValueError("theorem requires a verified certificate on the exact sequent")
        node["certificate"]=r["certificate"]
        node["authority"]="verified"
    elif "certificate" in r:
        raise ValueError("non-proof records cannot carry proof authority")
    tags=r.get("tags",[]); links=r.get("links",[])
    if type(tags) is not list or len(tags)>16 or type(links) is not list or len(links)>32:
        raise ValueError("record fanout")
    node["tags"]=sorted({_text(x,60).casefold() for x in tags})
    edges=set()
    with connect(_graphroot(root)) as db:
        for link in links:
            _schema(link,{"relation","id"},{"relation","id"})
            target=_node(db,link["id"])
            relation=link["relation"]
            if relation not in RELATIONS:
                raise ValueError("unknown edge")
            if relation=="proves" and (kind!="proof" or target["kind"]!="theorem"
                  or key(target.get("statement"))!=key(node.get("statement"))):
                raise ValueError("proof edge requires the same exact verified statement")
            if relation=="uses_method" and target["kind"]!="method":
                raise ValueError("method edge must target a method")
            edges.add((relation,link["id"]))
        node["links"]=[dict(relation=k,id=v) for k,v in sorted(edges)]
        h=db.put(node)
        indexes=[("type",kind),*(("tag",tag) for tag in node["tags"])]
        if "statement" in node:
            indexes.extend([("sequent",_samedomain(s)),*(("hypothesis",p) for p in _premises(s))])
        for dtype,pattern in indexes:
            db.db.execute("insert or ignore into idx values(?,?,?)",(dtype,pattern,h))
    return dict(status="stored",id=h,authority=node["authority"])


def query(d,root):
    rows=[]; limit=d.get("limit",8)
    if type(limit) is not int or not 1<=limit<=20:
        raise ValueError("query limit")
    kinds=d.get("kinds",list(KINDS))
    if type(kinds) is not list or not set(kinds)<=KINDS:
        raise ValueError("unknown record filter")
    with connect(_graphroot(root)) as db:
        if "request" in d:
            _,s=_typed(d["request"])
            ids=_query(db,"sequent",_samedomain(s))
        elif "tag" in d:
            ids=_query(db,"tag",_text(d["tag"],60).casefold())
        else:
            ids=[h for kind in sorted(set(kinds)) for h in _query(db,"type",kind)]
        for h in dict.fromkeys(ids):
            node=_node(db,h)
            if node["kind"] in kinds:
                rows.append({k:v for k,v in node.items() if k not in ("statement","certificate","schema")} | {"id":h})
                if len(rows)==limit:
                    break
    return dict(status="metadata",result=rows,proof_required=True)


def weaken(d,root,invoke):
    request,s=_typed(d["request"])
    budget=_budget(d)
    if not s.G:
        raise ValueError("no goal")
    with connect(_graphroot(root)) as db:
        ids=[d["id"]] if "id" in d else _query(db,"sequent",_samedomain(s))[:6]
        candidates=[(h,_node(db,h)) for h in ids]
    for h,node in candidates:
        if node["authority"]!="verified":
            continue
        src,p=_typed(node["statement"])
        if _samedomain(p)!=_samedomain(s) or not _premises(p)<=_premises(s):
            continue
        if _replay(invoke,src,node["certificate"],budget):
            return dict(status="proved",kind="checked-weakening-v1",proof=h,
                target=key(request),dependencies=sorted(_premises(p)),
                additional_hypotheses=len(_premises(s)-_premises(p)),certificate=node["certificate"],
                rule="Replay original proof; add hypotheses without changing any declaration or conclusion.")
    return dict(status="miss" if "id" not in d else "rejected")


def dispatch(command,d,root,invoke):
    _opts(d)
    if d.get("evaluation"):
        return dict(status="disabled",reason="knowledge isolation for evaluation")
    if command=="KG STORE":
        return store(d,root,invoke)
    if command=="KG QUERY":
        return query(d,root)
    return weaken(d,root,invoke)
