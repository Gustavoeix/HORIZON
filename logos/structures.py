"""Exact, bounded finite models for algebra, order, topology and typed functions."""
from itertools import combinations_with_replacement, product
from math import prod

from .exact import OPS
from .morphe import free, key, nominal, read

VERSION = "finite_structures_v1"
RESERVED = {"Z", "N", "Q", "R", "Bool"}
LOGIC = {"true", "false", "not", "and", "or", "implies", "eq", "if", "forall", "exists"}
MIR_RESERVED = LOGIC | OPS.keys() | {"add", "sub", "mul", "le", "lt"}


class WorkLimit(Exception):
    pass


class Work:
    def __init__(self, budget):
        if type(budget) is not int or not 1 <= budget <= 100000:
            raise ValueError("structure budget must be an integer in 1..100000")
        self.budget = budget
        self.spent = 0

    def tick(self, n=1):
        if self.spent + n > self.budget:
            raise WorkLimit()
        self.spent += n


def _fields(x, required, optional=()):
    if type(x) is not dict or not set(required) <= set(x) <= set(required) | set(optional):
        raise ValueError("unexpected or missing structure fields")
    return x


def _mapping(x, cap):
    if type(x) is not dict or len(x) > cap:
        raise ValueError("structure declaration limit")
    for k in x:
        nominal(k)
    return x


def _subset(values, carrier):
    if type(values) is not list or len(values) > len(carrier):
        raise ValueError("invalid finite subset")
    if any(type(x) is not str or x not in carrier for x in values):
        raise ValueError("subset contains a value outside its carrier")
    if len(set(values)) != len(values):
        raise ValueError("duplicate subset member")
    return frozenset(values)


def _known(mapping, name):
    if type(name) is not str or name not in mapping:
        raise ValueError("unknown structure declaration")
    return mapping[name]


def _yes(**scope):
    return {"status": "proved", "evidence": scope}


def _no(law, witness):
    return {"status": "refuted", "evidence": {"failed_law": law, "witness": witness}}


def _invalid_premise(law, witness):
    # E.g. a map on a collection not proved to be a topology cannot refute
    # continuity of maps between topological spaces.
    return {"status":"rejected", "reason":"required structure axiom failed",
            "evidence":{"failed_law": law,"witness": witness}}


class Model:
    def __init__(self, spec, work):
        self.work = work
        _fields(spec, ("carriers", "query"), ("operations", "orders", "topologies"))
        self.u = {"Bool": (False, True)}
        carriers = _mapping(spec["carriers"], 8)
        if not carriers:
            raise ValueError("declare at least one nonempty finite carrier")
        for name, values in carriers.items():
            if name in RESERVED or type(values) is not list or not 1 <= len(values) <= 16:
                raise ValueError("invalid finite carrier")
            if any(type(v) is not str or not 1 <= len(v) <= 64 for v in values):
                raise ValueError("invalid finite carrier labels")
            if len(set(values)) != len(values):
                raise ValueError("duplicate finite carrier label")
            self.u[name] = tuple(values)
        self.ops = {}
        self.sig = {}
        for name, desc in _mapping(spec.get("operations", {}), 16).items():
            _fields(desc, ("args", "result", "values"))
            args, target, entries = desc["args"], desc["result"], desc["values"]
            if name in MIR_RESERVED or type(args) is not list or len(args) > 4:
                raise ValueError("invalid finite operation symbol or arity")
            axes = [_known(self.u, s) for s in args]
            output = _known(self.u, target)
            cells = prod(map(len, axes))
            if cells > 4096 or type(entries) is not list or len(entries) != cells:
                raise ValueError("operation must specify exactly one output on each tuple")
            if any(type(v) is not type(output[0]) or v not in output for v in entries):
                raise ValueError("operation output not in its declared sort")
            work.tick(cells)
            self.ops[name] = dict(zip(product(*axes), entries, strict=True))
            self.sig[name] = args + [target]
        self.orders = {}
        for name, desc in _mapping(spec.get("orders", {}), 8).items():
            _fields(desc, ("sort", "pairs"))
            domain = desc["sort"]
            if domain == "Bool":
                raise ValueError("declare a named order carrier")
            carrier = _known(self.u, domain)
            pairs = desc["pairs"]
            if type(pairs) is not list or len(pairs) > len(carrier)**2:
                raise ValueError("invalid order relation")
            if any(type(p) is not list or len(p) != 2 or any(
                type(v) is not str or v not in carrier for v in p
            ) for p in pairs):
                raise ValueError("relation endpoints outside carrier")
            rel = frozenset(map(tuple, pairs))
            if len(rel) != len(pairs):
                raise ValueError("duplicate order relation pair")
            work.tick(len(rel))
            self.orders[name] = (domain, rel)
        self.tops = {}
        for name, desc in _mapping(spec.get("topologies", {}), 8).items():
            _fields(desc, ("sort", "opens"))
            domain = desc["sort"]
            if domain == "Bool":
                raise ValueError("declare a named topology carrier")
            carrier = _known(self.u, domain)
            opens = desc["opens"]
            if type(opens) is not list or len(opens) > min(256, 2**len(carrier)):
                raise ValueError("invalid finite collection of opens")
            fam = tuple(_subset(v, carrier) for v in opens)
            if len(set(fam)) != len(fam):
                raise ValueError("duplicate open set")
            work.tick(len(fam))
            self.tops[name] = (domain, fam, frozenset(fam))

    def apply(self, name, *values):
        self.work.tick()
        return self.ops[name][values]

    def binary(self, name):
        sig = _known(self.sig, name)
        if len(sig) != 3 or len(set(sig)) != 1:
            raise ValueError("expected a homogeneous binary operation")
        return sig[0]

    def map(self, name, a, b):
        if _known(self.sig, name) != [a, b]:
            raise ValueError("map signature does not match the two structures")

    def members(self, s, subset):
        return [x for x in self.u[s] if x in subset]

    def monoid_obstruction(self, op, identity):
        s = self.binary(op)
        u = self.u[s]
        if type(identity) is not type(u[0]) or identity not in u:
            raise ValueError("identity is outside operation carrier")
        for a in u:
            if self.apply(op, identity, a) != a or self.apply(op, a, identity) != a:
                return "identity", [a]
        for a, b, c in product(u, repeat=3):
            if self.apply(op, self.apply(op, a, b), c) != self.apply(op, a, self.apply(op, b, c)):
                return "associativity", [a, b, c]
        return None

    def group_obstruction(self, op, identity, commutative=False):
        obstruction = self.monoid_obstruction(op, identity)
        if obstruction:
            return obstruction
        u = self.u[self.binary(op)]
        for a in u:
            if not any(self.apply(op,a,b) == identity and self.apply(op,b,a) == identity for b in u):
                return "inverse", [a]
        if commutative:
            for a,b in product(u, repeat=2):
                if self.apply(op,a,b) != self.apply(op,b,a):
                    return "commutativity", [a,b]
        return None

    def order_obstruction(self, s, r):
        u = self.u[s]
        for a in u:
            self.work.tick()
            if (a, a) not in r:
                return "reflexivity", [a]
        for a, b in sorted(r):
            self.work.tick()
            if a != b and (b, a) in r:
                return "antisymmetry", [a, b]
        for a, b, c in product(u, repeat=3):
            self.work.tick()
            if (a,b) in r and (b,c) in r and (a,c) not in r:
                return "transitivity", [a,b,c]
        return None

    def greatest_lower_and_least_upper(self, s, r, a, b):
        u = self.u[s]
        lower, upper = [], []
        for x in u:
            self.work.tick()
            if (x,a) in r and (x,b) in r:
                lower.append(x)
            if (a,x) in r and (b,x) in r:
                upper.append(x)
        glb, lub = [], []
        for points, out, reverse in ((lower,glb,False), (upper,lub,True)):
            for x in points:
                for y in points:
                    self.work.tick()
                    if ((x,y) if reverse else (y,x)) not in r:
                        break
                else:
                    out.append(x)
        return glb, lub

    def topology_obstruction(self, s, opens, fam):
        subset = frozenset(self.u[s])
        if frozenset() not in fam or subset not in fam:
            return "empty_and_total_open", []
        for a,b in combinations_with_replacement(opens,2):
            self.work.tick()
            for op, result in (("binary_intersection",a&b),("binary_union",a|b)):
                if result not in fam:
                    return op, [self.members(s,a),self.members(s,b)]
        return None

    def evaluate(self, t, env):
        self.work.tick()
        if type(t) is str:
            return env[t]
        op, *a = t
        if op in ("forall","exists"):
            v, s, body = a
            f = all if op == "forall" else any
            return f(self.evaluate(body,{**env,v:x}) for x in self.u[s])
        if op in self.ops:
            return self.apply(op,*(self.evaluate(x,env) for x in a))
        if op == "true":
            return True
        if op == "false":
            return False
        x = self.evaluate(a[0],env)
        if op == "not":
            return not x
        if op == "if":
            return self.evaluate(a[1] if x else a[2],env)
        if op == "and":
            return x and self.evaluate(a[1],env)
        if op == "or":
            return x or self.evaluate(a[1],env)
        if op == "implies":
            return (not x) or self.evaluate(a[1],env)
        if op == "eq":
            return x == self.evaluate(a[1],env)
        raise ValueError("unsupported finite formula term")

    def formula(self, q):
        d = dict(goal=q["goal"], context=q.get("context",[]), objects=q.get("objects",{}),
                 signature=self.sig, domains={k:list(v) for k,v in self.u.items() if k != "Bool"})
        state = read(d)
        for s in d["objects"].values():
            _known(self.u,s)

        def contract(t):
            if type(t) is str:
                return
            if not isinstance(t,tuple) or t[0] not in {*LOGIC,*self.ops}:
                raise ValueError("non-finite MIR operator")
            if t[0] in ("forall","exists"):
                _known(self.u,t[2])
                contract(t[3])
                return
            for child in t[1:]:
                contract(child)

        for t in state.gamma + state.G:
            contract(t)
        names = sorted(set().union(*(free(t) for t in state.gamma + state.G)))
        premise_models = 0
        verdicts = 0
        for values in product(*(self.u[d["objects"][n]] for n in names)):
            self.work.tick()
            verdicts += 1
            env = dict(zip(names, values, strict=True))
            if not all(self.evaluate(t,env) for t in state.gamma):
                continue
            premise_models += 1
            if not self.evaluate(state.G[0],env):
                return _no("formula entailment in the supplied finite model", env)
        return _yes(assignments_checked=verdicts, premises_satisfied=premise_models)

    def query(self, q):
        if type(q) is not dict or type(q.get("kind")) is not str:
            raise ValueError("one explicit structure query required")
        kind = q["kind"]
        if kind == "formula":
            _fields(q, ("kind","goal"), ("objects","context"))
            return self.formula(q)
        if kind in {"monoid","group","commutative_group"}:
            _fields(q, ("kind","operation","identity"))
            op, e = q["operation"], q["identity"]
            if kind == "monoid":
                obstruction = self.monoid_obstruction(op,e)
            else:
                obstruction = self.group_obstruction(op,e,kind == "commutative_group")
            return _no(*obstruction) if obstruction else _yes(algebra=kind,operation=op)
        if kind == "ring":
            _fields(q, ("kind","addition","multiplication","zero","one"))
            a, m, zero, one = q["addition"], q["multiplication"], q["zero"], q["one"]
            s = self.binary(a)
            if self.binary(m) != s:
                raise ValueError("ring operations have different carriers")
            obstruction = self.group_obstruction(a,zero,True)
            if obstruction:
                return _no("addition "+obstruction[0],obstruction[1])
            obstruction = self.monoid_obstruction(m,one)
            if obstruction:
                return _no("multiplication "+obstruction[0],obstruction[1])
            for x,y,z in product(self.u[s],repeat=3):
                if self.apply(m,x,self.apply(a,y,z)) != self.apply(a,self.apply(m,x,y),self.apply(m,x,z)):
                    return _no("left distributivity", [x,y,z])
                if self.apply(m,self.apply(a,x,y),z) != self.apply(a,self.apply(m,x,z),self.apply(m,y,z)):
                    return _no("right distributivity", [x,y,z])
            return _yes(algebra="unital ring",carrier=s)
        if kind in {"partial_order","lattice","meet_join"}:
            _fields(q, ("kind","order",*(("left","right") if kind == "meet_join" else ())))
            s, r = _known(self.orders,q["order"])
            obstruction = self.order_obstruction(s,r)
            if obstruction:
                return (_invalid_premise if kind == "meet_join" else _no)(*obstruction)
            if kind == "partial_order":
                return _yes(carrier=s)
            u = self.u[s]
            pairs = product(u,repeat=2)
            if kind == "meet_join":
                x, y = q["left"],q["right"]
                if type(x) is not str or type(y) is not str or x not in u or y not in u:
                    raise ValueError("meet/join operands outside carrier")
                pairs = [(x,y)]
            for x, y in pairs:
                glb,lub = self.greatest_lower_and_least_upper(s,r,x,y)
                if len(glb)!=1 or len(lub)!=1:
                    return _no("binary meet and join existence", [x,y])
                if kind == "meet_join":
                    return {"status":"computed","evidence":{"meet":glb[0],"join":lub[0]}}
            return _yes(carrier=s,binary_pairs=len(u)**2)
        if kind == "monotone":
            _fields(q, ("kind","source","target","function"))
            s, r = _known(self.orders,q["source"])
            t, v = _known(self.orders,q["target"])
            self.map(q["function"],s,t)
            for side,srt,rel in (("source",s,r),("target",t,v)):
                obstruction = self.order_obstruction(srt,rel)
                if obstruction:
                    return _invalid_premise(side+" "+obstruction[0],obstruction[1])
            for a,b in sorted(r):
                if (self.apply(q["function"],a), self.apply(q["function"],b)) not in v:
                    return _no("monotonicity",[a,b])
            return _yes(ordered_pairs=len(r))
        if kind in {"topology","interior","closure"}:
            _fields(q, ("kind","topology",*(("subset",) if kind != "topology" else ())))
            s, opens, fam = _known(self.tops,q["topology"])
            obstacle = self.topology_obstruction(s,opens,fam)
            if obstacle:
                return (_no if kind == "topology" else _invalid_premise)(*obstacle)
            if kind == "topology":
                return _yes(carrier=s,opens=len(fam))
            subset = _subset(q["subset"],self.u[s])
            u = frozenset(self.u[s])
            target = subset if kind == "interior" else u-subset
            inside = frozenset().union(*(p for p in opens if p <= target))
            result = inside if kind == "interior" else u-inside
            return {"status":"computed","evidence":{kind:self.members(s,result)}}
        if kind in {"continuous","homeomorphism"}:
            _fields(q, ("kind","source","target","function"))
            s, a, a_set = _known(self.tops,q["source"])
            t, b, b_set = _known(self.tops,q["target"])
            f = q["function"]
            self.map(f,s,t)
            for name,srt,opn,fam in (("source",s,a,a_set),("target",t,b,b_set)):
                obstacle = self.topology_obstruction(srt,opn,fam)
                if obstacle:
                    return _invalid_premise(name+" "+obstacle[0],obstacle[1])
            img = {x:self.apply(f,x) for x in self.u[s]}
            for subset in b:
                self.work.tick(len(img))
                preimage = frozenset(x for x,y in img.items() if y in subset)
                if preimage not in a_set:
                    return _no("continuity", {"open":self.members(t,subset),
                                               "nonopen_preimage":self.members(s,preimage)})
            if kind == "homeomorphism":
                if len(set(img.values())) != len(img) or set(img.values()) != set(self.u[t]):
                    return _no("bijection", dict(img))
                for subset in a:
                    self.work.tick(len(subset))
                    image = frozenset(img[x] for x in subset)
                    if image not in b_set:
                        return _no("inverse continuity", {"open":self.members(s,subset),
                                                           "nonopen_image":self.members(t,image)})
            return _yes(source=s,target=t,target_opens=len(b))
        raise ValueError("unsupported structure query")


def analyze(spec, budget=10000, certificate=None):
    """A terminal certificate binds the input and exact replayed evidence."""
    if type(spec) is dict and spec.get("kind") == "symbolic_diagram":
        from .symbolic_structures import analyze_symbolic

        return analyze_symbolic(spec,budget,certificate)
    work = Work(budget)
    digest = key(spec)
    if certificate is not None and (
        type(certificate) is not dict or certificate.get("version") != VERSION
        or certificate.get("spec") != digest
    ):
        return {"status":"rejected","reason":"certificate version or scope mismatch"}
    try:
        result = Model(spec,work).query(spec["query"])
    except WorkLimit:
        return {"status":"open","reason":"finite structure work cap",
                "spent":work.spent,"scope":"submitted finite structure only"}
    cert = {"version":VERSION,"spec":digest,"outcome":result}
    if certificate is not None and key(certificate) != key(cert):
        return {"status":"rejected","reason":"replayed structure evidence differs"}
    return {**result,"certificate":cert,"spent":work.spent,
            "scope":"submitted finite structure only"}
