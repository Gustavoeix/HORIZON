"""Synthesized boundary lemmas for bounded-width finite marginal problems.

A local lemma equates an eliminated bucket with a product (or sum) of
fresh, sometimes strictly lower-arity functions. These functions and their
dependencies are discovered from exact values. Their proof is local and
pointwise on every boundary assignment; distributivity lifts it to the
entire original query. No equation, independence, or scalar answer is
transported merely because a search order worked on another problem.
"""
from dataclasses import dataclass
from fractions import Fraction
from itertools import product
from math import prod
from .ir import digest


class Limit(Exception):
    pass


class Meter:
    def __init__(self, bound):
        if type(bound) is not int or not 0 <= bound <= 5_000_000:
            raise ValueError("invalid logical-work budget")
        self.left, self.used = bound, 0

    def spend(self, n=1):
        if n > self.left:
            raise Limit("logical-work budget exhausted")
        self.used += n
        self.left -= n


def exact(x, mode):
    if x is None and mode == "min_sum":
        return None
    if type(x) not in (int, str) or (isinstance(x, str) and (len(x) > 2500 or any(c not in "-0123456789/" for c in x))):
        raise ValueError("exact rational expected")
    q = check(Fraction(x))
    if mode == "sum_product" and q < 0:
        raise ValueError("negative weight")
    return q


def check(q):
    if q is not None and max(q.numerator.bit_length(), q.denominator.bit_length()) > 3072:
        raise Limit("exact scalar size limit")
    return q


def inds(scope, sizes):
    return product(*(range(sizes[v]) for v in scope))


@dataclass
class Table:
    scope: tuple
    data: dict

    def at(self, env):
        return self.data[tuple(env[v] for v in self.scope)]

    def wire(self, sizes):
        def emit(q):
            if q is None:
                return None
            return q.numerator if q.denominator == 1 else str(q)
        return {"scope":list(self.scope), "values":[emit(self.data[k]) for k in inds(self.scope, sizes)]}


def table(t, sizes, mode):
    if (type(t) is not dict or set(t) != {"scope","values"} or
        type(t["scope"]) is not list or type(t["values"]) is not list or
        any(type(v) is not str or v not in sizes for v in t["scope"])):
        raise ValueError("invalid finite factor")
    w = tuple(t["scope"])
    if len(w) != len(set(w)) or len(w) > 4:
        raise ValueError("factor scope must be distinct and of arity at most four")
    if len(t["values"]) != prod(sizes[v] for v in w):
        raise ValueError("incomplete factor table")
    return Table(w, dict(zip(inds(w, sizes), (exact(x,mode) for x in t["values"]))))


def unpack(p):
    if type(p) is not dict or set(p) != {"kind","mode","domains","retain","factors"} or p["kind"] != "separator_marginal":
        raise ValueError("expected separator_marginal contract")
    d,mode,k,F = p["domains"],p["mode"],p["retain"],p["factors"]
    if (mode not in ("sum_product","min_sum") or type(d) is not dict or
        len(d) > 80 or any(type(v) is not str or not 1 <= len(v) <= 48 or
            type(c) is not int or not 1 <= c <= 8 for v,c in d.items()) or
        type(k) is not list or len(k)>4 or any(type(v) is not str or v not in d for v in k) or
        len(set(k)) != len(k) or type(F) is not list or len(F)>160):
        raise ValueError("bounded finite factors/retained variables required")
    digest(p)
    return d,mode,tuple(k),[table(t,d,mode) for t in F]


def combine(a,b,mode):
    if mode == "sum_product":
        return check(a*b)
    return None if a is None or b is None else check(a+b)


def unit(mode):
    return Fraction(1 if mode == "sum_product" else 0)


def contract(nodes, var, boundary, sizes, mode, work):
    """Producer enumerates entire bags then accumulates by boundary key."""
    bag = tuple(boundary) + (var,)
    result = {}
    for key in inds(bag, sizes):
        work.spend(2+len(nodes))
        e=dict(zip(bag,key))
        val=unit(mode)
        for t in nodes:
            val=combine(val,t.at(e),mode)
        k=key[:-1]
        if mode == "sum_product":
            result[k]=check(result.get(k,0)+val)
        elif k not in result or (val is not None and (result[k] is None or val < result[k])):
            result[k]=val
    return Table(tuple(boundary),result)


def split_lemma(T, sizes, mode, work):
    """Synthesize inessential variables and exact separability equations."""
    if not T.scope:
        return [T]
    for i,v in enumerate(T.scope):
        cut=T.scope[:i]+T.scope[i+1:]
        rowkeys=list(inds(cut,sizes))
        rows=[[T.data[k[:i]+(j,)+k[i:]] for k in rowkeys] for j in range(sizes[v])]
        work.spend(len(rows)*len(rowkeys))
        if all(row==rows[0] for row in rows[1:]):
            return split_lemma(Table(cut,dict(zip(rowkeys,rows[0]))),sizes,mode,work)
        if not cut:
            continue
        # Same normalized row is a stronger relation than mere variable occurrence.
        # Product: normalize by first positive entry. Tropical: translate by first finite entry.
        scales=[]; shape=None; ok=True
        for row in rows:
            work.spend(len(row))
            if mode=="sum_product":
                scale=next((a for a in row if a),Fraction(0))
                scales.append(scale)
                if not scale:
                    continue
                norm=tuple(check(x/scale) for x in row)
            else:
                scale=next((a for a in row if a is not None),None)
                scales.append(scale)
                if scale is None:
                    continue
                norm=tuple(None if x is None else check(x-scale) for x in row)
            if shape is None:
                shape=norm
            elif shape!=norm:
                ok=False; break
        if ok and shape is not None:
            unary=Table((v,),{(j,):s for j,s in enumerate(scales)})
            rest=Table(cut,dict(zip(rowkeys,shape)))
            return [unary]+split_lemma(rest,sizes,mode,work)
    return [T]


def result_table(nodes,keep,sizes,mode,work):
    vals={}
    for key in inds(keep,sizes):
        env=dict(zip(keep,key)); val=unit(mode)
        work.spend(1+len(nodes))
        for t in nodes:
            val=combine(val,t.at(env),mode)
        vals[key]=val
    return Table(keep,vals)


def scope_at(nodes,v):
    return {x for t in nodes if v in t.scope for x in t.scope} | {v}


def _solve_tables(problem,budget,*,order=None,factorize=True):
    """Return a certified table or OPEN. Work includes search and local proof replay."""
    m=None
    try:
        m=Meter(budget)
        sizes,mode,keep,nodes=unpack(problem)
        if type(factorize) is not bool:
            raise ValueError("expected boolean factorize")
        hidden=set(sizes)-set(keep)
        if order is not None and (type(order) not in (list,tuple) or
            len(order)!=len(hidden) or any(type(v) is not str for v in order) or set(order)!=hidden):
            raise ValueError("transported order must eliminate exactly the hidden variables")
        steps=[]; peak=0
        while hidden:
            if order is None:
                m.spend(len(hidden)*max(1,len(nodes)))
                def rating(v):
                    bag=scope_at(nodes,v)
                    return (len(bag)>4,prod(sizes[x] for x in bag),len(bag),v)
                v=min(hidden,key=rating)
            else:
                v=order[len(steps)]
            bag=scope_at(nodes,v)
            if len(bag)>4:
                raise Limit("no permitted width-four step in this order")
            peak=max(peak,len(bag))
            boundary=sorted(bag-{v})
            consumed=[t for t in nodes if v in t.scope]
            T=contract(consumed,v,boundary,sizes,mode,m)
            pieces=split_lemma(T,sizes,mode,m) if factorize else [T]
            steps.append({"eliminate":v,"boundary":boundary,"lemmas":[a.wire(sizes) for a in pieces]})
            nodes=[t for t in nodes if v not in t.scope]+pieces
            hidden.remove(v)
        ans=result_table(nodes,keep,sizes,mode,m).wire(sizes)
        cert={"kind":"boundary_lemma_chain","contract":digest(problem),"steps":steps,"result":ans}
        # Reconstruct from original factors before returning a claim.
        if not replay(problem,cert,m):
            raise ValueError("produced certificate failed independent replay")
        return {"status":"proved","certificate":cert,"result":ans,"work":m.used,
                "peak_bag":peak,"order":[s["eliminate"] for s in steps]}
    except Limit as exc:
        return {"status":"open","reason":str(exc),"work":0 if m is None else m.used}
    except (ValueError,KeyError,TypeError,OverflowError,ZeroDivisionError) as exc:
        return {"status":"invalid","reason":str(exc)[:200],"work":0 if m is None else m.used}


def checked_value(nodes,env,mode):
    """Audit evaluates each local conjunction directly, independent of producer combine/accumulator."""
    xs=[t.at(env) for t in nodes]
    if mode=="sum_product":
        value=Fraction(1)
        for x in xs:
            value=check(value*x)
        return value
    return None if None in xs else check(sum(xs,Fraction(0)))


def replay(problem,cert,work):
    d,mode,k,F=unpack(problem)
    if type(cert) is not dict or set(cert)!={"kind","contract","steps","result"} or cert["kind"]!="boundary_lemma_chain" or cert["contract"]!=digest(problem):
        return False
    hidden=set(d)-set(k)
    digest(cert)
    if type(cert["steps"]) is not list or len(cert["steps"])!=len(hidden):
        return False
    for step in cert["steps"]:
        if type(step) is not dict or set(step)!={"eliminate","boundary","lemmas"}:
            return False
        v=step["eliminate"]
        if type(v) is not str or v not in hidden:
            return False
        old=[t for t in F if v in t.scope]
        boundary=sorted(set().union(*(t.scope for t in old))-{v})
        if (len(boundary)>3 or step["boundary"]!=boundary or type(step["lemmas"]) is not list
                or not 1<=len(step["lemmas"])<=4):
            return False
        new=[table(t,d,mode) for t in step["lemmas"]]
        if any(not set(t.scope)<=set(boundary) for t in new):
            return False
        # Quantify over the original (uncompressed) separator, even if the
        # certificate claims independence of some of its coordinates.
        for key in inds(boundary,d):
            e=dict(zip(boundary,key)); vals=[]
            work.spend(1+len(new)+d[v]*(1+len(old)))
            for a in range(d[v]):
                e[v]=a
                vals.append(checked_value(old,e,mode))
            if mode=="sum_product":
                wanted=check(sum(vals,Fraction(0)))
            else:
                wanted=min((a for a in vals if a is not None),default=None)
            if checked_value(new,e,mode)!=wanted:
                return False
        F=[t for t in F if v not in t.scope]+new
        hidden.remove(v)
    expected=table(cert["result"],d,mode)
    if hidden or expected.scope!=k:
        return False
    for key in inds(k,d):
        work.spend(1+len(F))
        if checked_value(F,dict(zip(k,key)),mode)!=expected.data[key]:
            return False
    return True


def _verify_tables(problem,certificate,budget):
    try:
        return replay(problem,certificate,Meter(budget)) is True
    except (Limit,ValueError,KeyError,TypeError,IndexError,OverflowError,ZeroDivisionError):
        return False


def thermal_projections(p):
    """Two images of a positive polynomial factor network. Zero terms have no finite cost."""
    if (type(p) is not dict or set(p)!={"kind","domains","retain","factors"}
            or p["kind"]!="partition_leading_term" or type(p["factors"]) is not list
            or len(p["factors"])>160):
        raise ValueError("expected partition_leading_term contract")
    digest(p)
    E=[]; W=[]
    for f in p["factors"]:
        if (type(f) is not dict or set(f)!={"scope","costs","weights"} or
            type(f["costs"]) is not list or type(f["weights"]) is not list or
            len(f["costs"])!=len(f["weights"]) or len(f["costs"])>4096):
            raise ValueError("local monomial needs a cost and a weight per assignment")
        es=[]; ws=[]
        for c,a in zip(f["costs"],f["weights"]):
            if type(c) is not int or c<0:
                raise ValueError("polynomial exponents are nonnegative integers")
            mass=exact(a,"sum_product")
            es.append(c if mass else None)
            ws.append(a)
        E.append({"scope":f["scope"],"values":es}); W.append({"scope":f["scope"],"values":ws})
    q={"kind":"separator_marginal","domains":p["domains"],"retain":p["retain"]}
    e=dict(q,mode="min_sum",factors=E); w=dict(q,mode="sum_product",factors=W)
    unpack(e); unpack(w)
    return e,w


def tight_support(energy,weights,ec,work):
    """Compile equality cases of local min-sum lemmas into ordinary indicator factors."""
    d,_,_,live=unpack(energy)
    factors=list(weights["factors"])
    for s in ec["steps"]:
        x=s["eliminate"]
        old=[f for f in live if x in f.scope]
        new=[table(t,d,"min_sum") for t in s["lemmas"]]
        scope=tuple(s["boundary"])+(x,)
        if len(scope)>4 or len(factors)>=160:
            raise Limit("tightness lift exceeds factor interface")
        vals=[]
        for k in inds(scope,d):
            work.spend(2+len(old)+len(new))
            env=dict(zip(scope,k)); a=checked_value(old,env,"min_sum"); b=checked_value(new,env,"min_sum")
            # Every finite local cost must be >= the certified minimum. Equality
            # telescopes over steps, and each slack is nonnegative.
            if a is not None and (b is None or a < b):
                raise ValueError("invalid local energy bound")
            vals.append(int(a is not None and a==b))
        factors.append({"scope":list(scope),"values":vals})
        live=[f for f in live if x not in f.scope]+new
    return dict(weights,factors=factors)


def pair_terms(energy_answer,mass_answer):
    if energy_answer["scope"] != mass_answer["scope"]:
        raise ValueError("different retained variables")
    for e,w in zip(energy_answer["values"],mass_answer["values"]):
        if (e is None)!=(exact(w,"sum_product")==0):
            raise ValueError("support contradiction")
    return {"scope":energy_answer["scope"], "exponents":energy_answer["values"],
            "coefficients":mass_answer["values"]}


def solve(problem,budget=100000,*,order=None,factorize=True):
    if type(problem) is not dict or problem.get("kind")!="partition_leading_term":
        return _solve_tables(problem,budget,order=order,factorize=factorize)
    m=None
    try:
        m=Meter(budget)
        e,w=thermal_projections(problem)
        a=_solve_tables(e,m.left,order=order,factorize=False); m.spend(a["work"])
        if a["status"]!="proved":
            return {**a,"work":m.used}
        w=tight_support(e,w,a["certificate"],m)
        b=_solve_tables(w,m.left,order=a["order"],factorize=factorize); m.spend(b["work"])
        if b["status"]!="proved":
            return {**b,"work":m.used}
        result=pair_terms(a["result"],b["result"])
        cert={"kind":"lowest_partition_terms","contract":digest(problem),
              "energy":a["certificate"],"tight_mass":b["certificate"],"result":result}
        return {"status":"proved","result":result,"work":m.used,"certificate":cert,
                "order":a["order"],"peak_bag":max(a["peak_bag"],b["peak_bag"])}
    except Limit as exc:
        return {"status":"open","work":m.used if m else 0,"reason":str(exc)}
    except (ValueError,TypeError,KeyError,OverflowError,ZeroDivisionError) as exc:
        return {"status":"invalid","work":m.used if m else 0,"reason":str(exc)[:200]}


def verify(problem,certificate,budget=5_000_000):
    if type(problem) is not dict or problem.get("kind")!="partition_leading_term":
        return _verify_tables(problem,certificate,budget)
    try:
        m=Meter(budget)
        e,w=thermal_projections(problem)
        c=certificate
        if (type(c) is not dict or set(c)!={"kind","contract","energy","tight_mass","result"}
            or c["kind"]!="lowest_partition_terms" or c["contract"]!=digest(problem)):
            return False
        digest(c)
        if not replay(e,c["energy"],m):
            return False
        w=tight_support(e,w,c["energy"],m)
        return (replay(w,c["tight_mass"],m) and
                digest(c["result"])==digest(pair_terms(c["energy"]["result"],c["tight_mass"]["result"])))
    except (Limit,ValueError,KeyError,TypeError,IndexError,OverflowError,ZeroDivisionError):
        return False
