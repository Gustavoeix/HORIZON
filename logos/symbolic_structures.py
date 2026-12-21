"""Typed symbolic diagrams. Search proposes proof steps; replay checks each rule.

All asserted semantic properties are explicit premises. A symbolic certificate
is not an exhaustive finite model calculation or an imported theorem about a
user-supplied structure.
"""
from dataclasses import dataclass
from .morphe import key, nominal
from .structures import Work, WorkLimit

VERSION = "symbolic_diagram_v1"
SCOPE = "arbitrary declared objects and maps satisfying the explicit hypotheses"
FACETS = {"set", "monoid", "group", "ring", "poset", "lattice", "topology"}
REQUIRED = dict(
    monoid_hom="monoid", group_hom="group", ring_hom="ring", lattice_hom="lattice",
    monotone="poset", order_reflecting="poset", order_isomorphism="poset",
    continuous="topology", open_map="topology", homeomorphism="topology",
    continuous_injection="topology",
    injective="set", surjective="set", bijective="set",
)
JOINT = dict(
    bijective=("injective", "surjective"),
    order_isomorphism=("bijective", "monotone", "order_reflecting"),
    homeomorphism=("bijective", "continuous", "open_map"),
    continuous_injection=("continuous", "injective"),
)
PRESERVE = {
    "monoid_hom", "group_hom", "ring_hom", "lattice_hom", "monotone", "continuous"
}
PRODUCT = PRESERVE | {
    "open_map", "order_reflecting", "injective", "surjective", "bijective",
    "order_isomorphism", "homeomorphism", "continuous_injection",
}
STRONGER = {
    p: tuple(sorted({q for q, requires in JOINT.items() if p in requires}
                    | ({"group_hom"} if p == "monoid_hom" else set())
                    | ({"lattice_hom"} if p == "monotone" else set())))
    for p in REQUIRED
}
ALIASES = {"equal", *REQUIRED}
MAX_STEPS = 512
MAX_CLAIMS = 96


def fields(d, expected):
    if type(d) is not dict or set(d) != set(expected):
        raise ValueError("invalid symbolic diagram fields")


def show_obj(o):
    return o if type(o) is str else ["product",show_obj(o[1]),show_obj(o[2])]


@dataclass(frozen=True)
class Arrow:
    source: object
    target: object
    expr: tuple

    def show(self):
        op, *a = self.expr
        if op == "named":
            return a[0]
        if op == "id":
            return ["id",show_obj(self.source)]
        if op in {"fst","snd"}:
            return [op,show_obj(self.source)]
        if op == "compose":
            return [op,*(t.show() for t in reversed(a))]
        return [op,*(t.show() for t in a)]


def identity(o):
    return Arrow(o,o,("id",))


def path(a):
    if a.expr[0] == "id":
        return ()
    return a.expr[1:] if a.expr[0] == "compose" else (a,)


def compound_path(source, target, arrows):
    if not arrows:
        return identity(source)
    return arrows[0] if len(arrows)==1 else Arrow(source,target,("compose",*arrows))


def compose(arrows):
    """Check domain/codomain before normalizing identities/associations."""
    for a,b in zip(arrows, arrows[1:]):
        if a.target != b.source:
            raise ValueError("ill-typed composition")
    result=[]
    for outer in (t for a in arrows for t in path(a)):
        if (result and result[-1].expr[0] == "pair"
                and outer.expr[0] in {"fst", "snd"}):
            pair=result.pop()
            i=1 if outer.expr[0]=="fst" else 2
            result.extend(path(pair.expr[i]))
        else:
            result.append(outer)
        if len(result)>32:
            raise ValueError("normalized path limit")
    return compound_path(arrows[0].source,arrows[-1].target,tuple(result))


def show_claim(c):
    return [c[0],*(t.show() for t in c[1:])]


class Diagram:
    def __init__(self, spec, work):
        fields(spec, ("kind","objects","maps","hypotheses","goal"))
        if spec["kind"] != "symbolic_diagram":
            raise ValueError("symbolic diagram kind")
        self.work = work
        self.objects = {}
        objects=spec["objects"]
        if type(objects) is not dict or not 1<=len(objects)<=20:
            raise ValueError("symbolic object declaration limit")
        for name, kinds in objects.items():
            nominal(name)
            if (type(kinds) is not list or not kinds
                    or any(type(k) is not str or k not in FACETS for k in kinds)
                    or len(set(kinds))!=len(kinds)):
                raise ValueError("invalid structure kinds")
            s={*kinds,"set"}
            if "group" in s:
                s.add("monoid")
            if "lattice" in s:
                s.add("poset")
            self.objects[name]=frozenset(s)
        self.maps={}
        maps=spec["maps"]
        if type(maps) is not dict or len(maps)>32:
            raise ValueError("symbolic map declaration limit")
        for n, data in maps.items():
            nominal(n)
            fields(data,("source","target"))
            self.maps[n]=Arrow(self.obj(data["source"]), self.obj(data["target"]), ("named",n))
        h=spec["hypotheses"]
        if type(h) is not list or len(h)>MAX_CLAIMS:
            raise ValueError("hypothesis limit")
        self.given=tuple(dict.fromkeys(self.claim(t) for t in h))
        self.eqns=tuple(r for r in self.given if r[0]=="equal")
        self.goal=self.claim(spec["goal"])

    def obj(self, t, depth=0):
        self.work.tick()
        if depth>8:
            raise ValueError("product nesting limit")
        if type(t) is str and t in self.objects:
            return t
        if isinstance(t,(list,tuple)) and len(t)==3 and t[0]=="product":
            return ("product",self.obj(t[1],depth+1),self.obj(t[2],depth+1))
        raise ValueError("unknown symbolic object")

    def kinds(self,o):
        if type(o) is str:
            return self.objects[o]
        # Products carry exactly the available common structure, componentwise.
        return self.kinds(o[1]) & self.kinds(o[2])

    def arrow(self,t,depth=0):
        self.work.tick()
        if depth>24:
            raise ValueError("symbolic map nesting limit")
        if type(t) is str and t in self.maps:
            return self.maps[t]
        if not isinstance(t,(list,tuple)) or not t or type(t[0]) is not str:
            raise ValueError("invalid symbolic map expression")
        op,*a=t
        if op in {"id","fst","snd"} and len(a)==1:
            o=self.obj(a[0])
            if op=="id":
                return identity(o)
            if type(o) is str:
                raise ValueError("projection needs the declared product")
            return Arrow(o,o[1 if op=="fst" else 2],(op,))
        if op in {"product_map","pair"} and len(a)==2:
            f,g=(self.arrow(x,depth+1) for x in a)
            source=("product",f.source,g.source)
            target=("product",f.target,g.target)
            if op=="pair":
                if f.source!=g.source:
                    raise ValueError("paired maps require the same domain")
                source=f.source
            if op=="product_map" and f.expr[0]==g.expr[0]=="id":
                return identity(source)
            if op=="pair" and f.expr==("fst",) and g.expr==("snd",):
                return identity(source)
            return Arrow(source,target,(op,f,g))
        if op=="compose" and 2<=len(a)<=32:
            return compose(tuple(self.arrow(x,depth+1) for x in reversed(a)))
        raise ValueError("invalid symbolic map operator or arity")

    def accepts(self,p,t):
        return REQUIRED[p] in self.kinds(t.source) & self.kinds(t.target)

    def claim(self,c):
        self.work.tick()
        if (not isinstance(c,(list,tuple)) or not c or type(c[0]) is not str
                or c[0] not in ALIASES):
            raise ValueError("invalid symbolic assertion")
        p,*a=c
        if p=="equal" and len(a)==2:
            f,g=(self.arrow(x) for x in a)
            if (f.source,f.target)!=(g.source,g.target):
                raise ValueError("map equality requires identical endpoints")
            return (p,f,g)
        if p in REQUIRED and len(a)==1:
            t=self.arrow(a[0])
            if not self.accepts(p,t):
                raise ValueError("map property not defined for declared structure kinds")
            return p,t
        raise ValueError("symbolic assertion arity")

    def moves(self,c):
        """Trusted mathematical rule relation. Every rule lists all premises."""
        self.work.tick()
        if c in self.given:
            yield "hypothesis",()
            return
        p,t,*extra=c
        if p=="equal":
            u=extra[0]
            if t==u:
                yield "definitional_equality",()
            for e in self.eqns:
                f,g=e[1:]
                if t==f:
                    yield "equal_left",(e,(p,g,u))
                if t==g:
                    yield "equal_left_symmetric",(e,(p,f,u))
            return
        k=t.expr[0]
        if k=="id":
            yield "identity",()
            return
        if k in {"fst","snd"} and p in PRESERVE | {"open_map"}:
            yield "projection",()
        if k in {"compose","product_map"} and p in PRODUCT:
            if all(self.accepts(p,x) for x in t.expr[1:]):
                yield k,tuple((p,x) for x in t.expr[1:])
        if k=="pair" and p in PRESERVE | {"injective","order_reflecting","continuous_injection"}:
            if all(self.accepts(p,x) for x in t.expr[1:]):
                yield k,tuple((p,x) for x in t.expr[1:])
        if p in JOINT:
            yield "combine",tuple((q,t) for q in JOINT[p])
        for e in self.eqns:
            f,g=e[1:]
            if t==f:
                yield "transport",(e,(p,g))
            if t==g:
                yield "transport_symmetric",(e,(p,f))
            if p not in {"injective","surjective"}:
                continue
            for lhs,rhs in ((f,g),(g,f)):
                a,b=path(lhs),path(t)
                if not b or len(a)<=len(b):
                    continue
                if p=="injective" and rhs==identity(t.source) and a[:len(b)]==b:
                    yield "left_inverse",(e,)
                if p=="surjective" and rhs==identity(t.target) and a[-len(b):]==b:
                    yield "right_inverse",(e,)
        for q in STRONGER[p]:
            if self.accepts(q,t):
                yield "forget:"+q,((q,t),)


def _node_id(c):
    return key(show_claim(c))


def discover(d):
    nodes={}
    active=set()

    def solve(c,depth):
        d.work.tick()
        if depth>48 or len(nodes)>=MAX_STEPS:
            return None
        n=_node_id(c)
        if n in nodes:
            return n
        if n in active:
            return None
        active.add(n)
        try:
            for rule,children in d.moves(c):
                refs=[]
                for x in children:
                    r=solve(x,depth+1)
                    if r is None:
                        break
                    refs.append(r)
                else:
                    nodes[n]=dict(claim=show_claim(c),rule=rule,premises=refs)
                    return n
            return None
        finally:
            active.remove(n)
    root=solve(d.goal,0)
    if root is None:
        return None
    included={}
    todo=[root]
    while todo:
        n=todo.pop()
        if n not in included:
            included[n]=nodes[n]
            todo.extend(nodes[n]["premises"])
    return dict(root=root,nodes=included)


def replay(d, proof):
    """The proof supplies only rule names/references, never a verified flag."""
    fields(proof,("root","nodes"))
    nodes=proof["nodes"]
    if type(nodes) is not dict or len(nodes)>MAX_STEPS or proof["root"]!=_node_id(d.goal):
        return False
    done=set()
    active=set()

    def check(c,depth):
        d.work.tick()
        n=_node_id(c)
        if n in done:
            return True
        if depth>48 or n in active or n not in nodes:
            return False
        row=nodes[n]
        fields(row,("claim","rule","premises"))
        if key(row["claim"])!=key(show_claim(c)) or type(row["premises"]) is not list:
            return False
        active.add(n)
        try:
            for rule, children in d.moves(c):
                if row["rule"]!=rule or row["premises"]!=[_node_id(x) for x in children]:
                    continue
                if all(check(x,depth+1) for x in children):
                    done.add(n)
                    return True
            return False
        finally:
            active.remove(n)
    return check(d.goal,0) and done==set(nodes)


def analyze_symbolic(spec,budget=10000,certificate=None):
    d=None
    work=Work(budget)
    digest=key(spec)
    verifying=certificate is not None
    if verifying and (
        type(certificate) is not dict or set(certificate)!={"version","spec","proof"}
        or certificate["version"]!=VERSION or certificate["spec"]!=digest
    ):
        return dict(status="rejected",reason="certificate version or scope mismatch",scope=SCOPE)
    try:
        d=Diagram(spec,work)
        if verifying:
            try:
                valid=replay(d,certificate["proof"])
            except (TypeError,ValueError,KeyError,IndexError,RecursionError):
                valid=False
            if not valid:
                return dict(status="rejected",reason="symbolic proof replay failed",scope=SCOPE)
            proof=certificate["proof"]
        else:
            proof=discover(d)
            if proof is None:
                return dict(status="open",reason="no derivation in the bounded symbolic calculus",
                            goal=show_claim(d.goal),spent=work.spent,scope=SCOPE)
            if not replay(d,proof):
                raise AssertionError("generated diagram proof did not replay")
    except WorkLimit:
        return dict(status="open",reason="symbolic structure work cap",spent=work.spent,scope=SCOPE)
    return dict(status="proved",scope=SCOPE,goal=show_claim(d.goal),
                hypotheses=[show_claim(x) for x in d.given],
                spent=work.spent,certificate=dict(version=VERSION,spec=digest,proof=proof))
