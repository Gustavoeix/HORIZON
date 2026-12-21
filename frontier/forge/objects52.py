"""Extensible finite mathematical objects and checked expression interpretation.

Matrix row/column axes are nominal finite carriers, not just dimensions.
A host can introduce records, type aliases and semantic refinements without
editing Python. A refinement is checked on each supplied value; it never
licenses a universal theorem. No evaluation of Python or external names.
"""
from __future__ import annotations

import copy
import re
from fractions import Fraction

from .ir import digest, wire


def _need(test, msg):
    if not test:
        raise ValueError(msg)


def _name(v):
    _need(type(v) is str and 0 < len(v) <= 128, "expected a bounded name")
    return v


def _frac(v):
    _need(type(v) is int or (type(v) is str and len(v) <= 300 and
          re.fullmatch(r"-?[0-9]+(?:/[1-9][0-9]*)?", v) is not None),
          "expected integer or exact fraction")
    f = Fraction(v)
    _need(max(f.numerator.bit_length(),f.denominator.bit_length()) <= 512,
          "rational coefficient limit")
    return f


def _num(f):
    _need(max(f.numerator.bit_length(),f.denominator.bit_length()) <= 512,
          "intermediate rational coefficient limit")
    return f.numerator if f.denominator == 1 else str(f)


def _fields(d, keys):
    _need(type(d) is dict and set(d) == set(keys.split()), "unexpected or missing fields")


def ax(k, s, t):
    return {"kind": k, "source": s, "target": t}


class _Fuel:
    def __init__(self, n):
        _need(type(n) is int and 0 <= n <= 1_000_000, "invalid operation budget")
        self.limit = self.left = n

    def spend(self, n=1):
        _need(0 <= n <= self.left, "object-calculus work budget exhausted")
        self.left -= n


class ObjectSpace:
    def __init__(self, spec, *, budget=200_000):
        wire(spec)
        _fields(spec, "types objects")
        self._spec = copy.deepcopy(spec)
        self._types, objs = self._spec["types"], self._spec["objects"]
        _need(type(self._types) is dict and len(self._types) <= 128 and
              type(objs) is dict and len(objs) <= 256, "schema or object limit")
        self._decl, self._axes, self._objs = {}, {}, {}
        self._fuel = _Fuel(budget)
        for name in self._types:
            self._resolve(name, set())
        # Expressions are separate from raw values. Resolve dependencies
        # topologically, independent of declaration order; never interpret a
        # canonical matrix as raw rows in the caller's original coordinate order.
        pending={}
        for name,o in objs.items():
            _name(name)
            if type(o) is dict and set(o)=={"expr"}:
                pending[name]=o["expr"]
            else:
                _fields(o,"type value");d=self._resolve(o["type"],set())
                self._objs[name]=(d,self._normalize(d,o["value"]))
        refs={n:self._refs(e) for n,e in pending.items()}
        while pending:
            ready=sorted(n for n in pending if refs[n]<=self._objs.keys())
            _need(ready,"unbound or cyclic derived objects")
            for n in ready:
                d,v=self._eval(pending.pop(n),self._fuel,None,0)
                wire(v);self._objs[n]=(d,v)
        self.compile_work = budget - self._fuel.left

    @staticmethod
    def _refs(expr):
        seen=set();stack=[expr]
        while stack:
            x=stack.pop()
            if type(x) is dict:
                if set(x)=={"ref"}:
                    seen.add(_name(x["ref"]))
                else:stack.extend(x.values())
            elif type(x) is list:stack.extend(x)
        return seen

    def extend(self,name,expr,*,budget=200_000):
        """Append a host-invented derived object; never overwrite an old claim.

        Persist space.export() and compile it again to replay every derivation.
        No in-memory value can be granted a nominal type by an unchecked cast.
        """
        _name(name);_need(name not in self._objs and len(self._objs)<256,"duplicate or too many objects")
        wire(expr)
        fuel=_Fuel(budget);d,v=self._eval(expr,fuel,None,0)
        trial=self.export(); trial["objects"][name]={"expr":copy.deepcopy(expr)}
        wire(trial)
        wire(v);self._objs[name]=(d,v);self._spec=trial
        return self._wrap(d,v)|{"work":budget-fuel.left}

    def export(self):
        return copy.deepcopy(self._spec)

    def _resolve(self, name, active):
        _name(name)
        _need(name in self._types, "unknown declared type")
        if name in self._decl:
            return self._decl[name]
        _need(name not in active and len(active) < 24, "recursive type unsupported")
        nxt = active | {name}
        get = lambda n: self._resolve(n,nxt)
        item = self._types[name]
        _need(type(item) is dict, "expected structural declaration")
        kind = item.get("kind")
        def carrier(n):
            a = get(n)
            _need(a.get("kind") == "axis", "expected finite carrier")
            return a["name"]
        if kind == "axis":
            _fields(item, "kind labels")
            labels = item["labels"]
            _need(type(labels) is list and 1 <= len(labels) <= 64 and
                  all(type(x) is str and 0 < len(x) <= 128 for x in labels)
                  and len(set(labels)) == len(labels), "invalid finite carrier")
            self._axes[name] = tuple(labels),tuple(sorted(labels))
            d = {"kind":"axis","name":name}
        elif kind == "set":
            _fields(item, "kind axis"); d={"kind":"set","axis":carrier(item["axis"])}
        elif kind in ("matrix","relation"):
            _fields(item, "kind source target"); d=ax(kind,carrier(item["source"]),carrier(item["target"]))
        elif kind in ("record","product"):
            _fields(item, "kind fields")
            fields = item["fields"]
            _need(type(fields) is dict and 0 < len(fields) <= 32, "record must have typed fields")
            # Keep type references: do not exponentially inline repeated children.
            for f, t in fields.items():
                _name(f); get(t)
            d={"kind":"record","fields":dict(sorted(fields.items()))}
        elif kind == "refine":
            _fields(item, "kind base predicate")
            get(item["base"])
            # The selected value is the only free variable of a refinement.
            self._check_predicate_syntax(item["predicate"])
            d={"kind":"refine","base":item["base"],"predicate":item["predicate"]}
        elif kind == "alias":
            _fields(item,"kind of"); d=get(item["of"])
        elif kind == "rational":
            _fields(item,"kind"); d={"kind":"rational"}
        else:
            raise ValueError("unsupported type constructor")
        self._decl[name] = d
        return d

    @staticmethod
    def _check_predicate_syntax(pred):
        def visit(expr, depth):
            _need(type(expr) is dict and depth < 20, "invalid refinement predicate")
            if expr == {"self":True} and expr.get("self") is True:
                return
            op = expr.get("op")
            arities={"eq":2,"le":2,"all":2,"not":1,"compose":2,"transpose":1,
                     "indicator":1,"support":1,"domain":1,"range":1,"card":1,
                     "add":2,"sub":2,"trace":1,"identity":1,"scale":2,"total":1}
            if op=="rational":
                _fields(expr,"op value"); _frac(expr["value"]); return
            _fields(expr,"op args")
            _need(type(op) is str and op in arities and type(expr["args"]) is list and
                  len(expr["args"])==arities[op], "invalid predicate operation or arity")
            for t in expr["args"]:
                visit(t,depth+1)
        visit(pred,0)

    def _base(self, d):
        while d["kind"]=="refine":
            d=self._decl[d["base"]]
        return d

    def _normalize(self,d,val):
        self._fuel.spend()
        k=d["kind"]
        if k=="refine":
            b=self._decl[d["base"]]; v=self._normalize(b,val)
            self._satisfies(d,v, self._fuel); return v
        if k=="record":
            _need(type(val) is dict and set(val)==set(d["fields"]), "record fields mismatch")
            return {f:self._normalize(self._decl[t],val[f]) for f,t in d["fields"].items()}
        if k=="rational":
            return _num(_frac(val))
        if k=="axis":
            _need(type(val) is str and val in self._axes[d["name"]][0], "unknown carrier element")
            return val
        if k=="set":
            ls=self._axes[d["axis"]][0]
            _need(type(val) is list and len(val)<=len(ls) and all(type(v) is str and v in ls for v in val)
                  and len(set(val))==len(val), "invalid subset")
            return sorted(val)
        (rows,rs),(cols,cs)=self._axes[d["source"]],self._axes[d["target"]]
        if k=="relation":
            _need(type(val) is list and len(val)<=len(rows)*len(cols), "relation size")
            out=set()
            for e in val:
                self._fuel.spend()
                _need(type(e) is list and len(e)==2 and e[0] in rows and e[1] in cols,
                      "invalid relation entry")
                out.add(tuple(e))
            return [list(e) for e in sorted(out)]
        _need(type(val) is list and len(val)==len(rows) and all(type(r) is list and
              len(r)==len(cols) for r in val),"wrong matrix dimensions")
        self._fuel.spend(len(rows)*len(cols))
        rmap,cmap={v:i for i,v in enumerate(rows)},{v:i for i,v in enumerate(cols)}
        return [[_num(_frac(val[rmap[r]][cmap[c]])) for c in cs] for r in rs]

    def _satisfies(self,d,v,fuel):
        t,res=self._eval(d["predicate"],fuel,(self._decl[d["base"]],v),0)
        _need(t=={"kind":"bool"} and res is True, "refinement not established")

    def _conf(self,d,seen=None):
        # Refer only to the carrier/type dependencies of this value, not the
        # entire module. Independent goal packets can share a checked value.
        seen=set() if seen is None else seen
        k=d["kind"]
        if k=="axis": names=[d["name"]]
        elif k=="set":names=[d["axis"]]
        elif k in ("matrix","relation"):names=[d["source"],d["target"]]
        elif k=="refine":names=[d["base"]]
        elif k=="record":names=list(d["fields"].values())
        else:names=[]
        for n in names:
            if n not in seen:
                seen.add(n);self._conf(self._decl[n],seen)
        return {n:({"kind":"axis","labels":list(self._axes[n][1])} if n in self._axes else self._decl[n]) for n in sorted(seen)}

    def _wrap(self,d,v):
        return {"type":copy.deepcopy(d),"value":copy.deepcopy(v),
                "fingerprint":digest([d,self._conf(d),v])}

    def value(self,name):
        return copy.deepcopy(self._objs[name][1])

    def schema(self,name):
        return copy.deepcopy(self._objs[name][0])

    def fingerprint(self,name):
        return self._wrap(*self._objs[name])["fingerprint"]

    def labels(self,axis):
        return list(self._axes[axis][1])

    def _eval(self,x,fuel,bound,depth):
        fuel.spend(); _need(type(x) is dict and depth<48,"invalid expression or excessive depth")
        E=lambda a:self._eval(a,fuel,bound,depth+1)
        if bound is not None and x.get("self") is True and set(x)=={"self"}: return bound
        if set(x)=={"ref"}:
            _need(bound is None and type(x["ref"]) is str and x["ref"] in self._objs,"unbound object")
            return self._objs[x["ref"]]
        op=x.get("op")
        if op=="rational":
            _fields(x,"op value");return {"kind":"rational"},_num(_frac(x["value"]))
        if op=="record":
            _fields(x,"op type fields"); d=self._decl[x["type"]]
            _need(d["kind"]=="record" and type(x["fields"]) is dict and set(x["fields"])==set(d["fields"]),"bad product construction")
            out={}
            for f,t in d["fields"].items():
                q,v=E(x["fields"][f]);_need(q==self._decl[t],"record type mismatch");out[f]=v
            return d,out
        if op=="field":
            _fields(x,"op arg name"); d,v=E(x["arg"]); d=self._base(d); f=x["name"]
            _need(d["kind"]=="record" and type(f) is str and f in d["fields"],"unknown field")
            return self._decl[d["fields"][f]],v[f]
        if op=="as":
            _fields(x,"op type arg"); d=self._decl[x["type"]]; old,v=E(x["arg"])
            _need(self._base(d)==self._base(old),"incompatible structural types")
            check=d
            while check["kind"]=="refine":
                self._satisfies(check,v,fuel);check=self._decl[check["base"]]
            return d,v
        _fields(x,"op args"); args=x["args"]
        arity={"eq":2,"le":2,"all":2,"not":1,"add":2,"sub":2,"compose":2,"transpose":1,
               "support":1,"indicator":1,"domain":1,"range":1,"card":1,"identity":1,
               "trace":1,"total":1,"scale":2,"reindex":3}
        _need(type(op) is str and op in arity and type(args) is list and len(args)==arity[op],"unknown primitive or arity")
        full=[E(z) for z in args]; vals=[v for _,v in full]; ds=[self._base(t) for t,_ in full]
        a=ds[0]; u=vals[0]; k=a["kind"]; boolean={"kind":"bool"}; rat={"kind":"rational"}
        if len(ds)>1:b=ds[1];w=vals[1]
        if op=="eq":
            _need(a==b,"incompatible equality");return boolean,u==w
        if op=="le":
            _need(a==b==rat,"expected rational comparison");return boolean,_frac(u)<=_frac(w)
        if op=="all":_need(a==b==boolean,"expected booleans");return boolean,u and w
        if op=="not":_need(a==boolean,"expected boolean");return boolean,not u
        if op=="card":
            _need(k in ("set","relation"),"expected a finite relation or set");return rat,len(u)
        if op in ("domain","range"):
            _need(k=="relation","expected a relation")
            n=0 if op=="domain" else 1
            return {"kind":"set","axis":a[("source","target")[n]]},sorted({e[n] for e in u})
        if op=="scale":
            _need(a==rat and b["kind"]=="matrix","expected scalar times matrix");fuel.spend(len(w)*len(w[0]))
            return b,[[_num(_frac(u)*_frac(v)) for v in row] for row in w]
        if k=="rational" and op in ("add","sub"):
            _need(a==b,"rational operands required");return rat,_num(_frac(u)+(_frac(w) if op=="add" else -_frac(w)))
        _need(k in ("matrix","relation"),"expected matrix or relation")
        s,t=a["source"],a["target"];rows,cols=self._axes[s][1],self._axes[t][1]
        if op=="identity":
            _need(s==t,"identity requires an endomorphism")
            fuel.spend(len(rows)**2)
            return (a,[[int(r==c) for c in cols] for r in rows]) if k=="matrix" else (a,[[v,v] for v in rows])
        if op=="transpose":
            fuel.spend(len(rows)*len(cols));return ax(k,t,s),([[*r] for r in zip(*u)] if k=="matrix" else sorted([v,q] for q,v in u))
        if op in ("support","indicator"):
            fuel.spend(len(rows)*len(cols))
            if op=="support":
                _need(k=="matrix","support requires matrix")
                return ax("relation",s,t),[[r,c] for i,r in enumerate(rows) for j,c in enumerate(cols) if u[i][j]!=0]
            _need(k=="relation","indicator requires relation");edges={tuple(e) for e in u}
            return ax("matrix",s,t),[[int((r,c) in edges) for c in cols] for r in rows]
        if op in ("trace","total"):
            _need(k=="matrix" and (op=="total" or s==t),"trace requires square endomorphism; total requires matrix")
            fuel.spend(len(rows)*len(cols));acc=0
            for i,row in enumerate(u):
                for j,q in enumerate(row):
                    if op=="total" or i==j:acc=_num(_frac(acc)+_frac(q))
            return rat,acc
        if op in ("add","sub"):
            _need(k=="matrix" and a==b,"matrix addition/subtraction needs identical axes")
            fuel.spend(len(rows)*len(cols))
            return a,[[_num(_frac(p)+(_frac(q) if op=="add" else -_frac(q))) for p,q in zip(v,z)] for v,z in zip(u,w)]
        if op=="compose":
            _need(b["kind"]==k and t==b["source"],"composition carrier mismatch")
            end=b["target"];es=self._axes[end][1]
            fuel.spend(len(rows)*len(cols)*len(es))
            if k=="relation":
                right={}
                for h,v in w:right.setdefault(h,set()).add(v)
                return ax(k,s,end),[list(e) for e in sorted({(q,v) for q,h in u for v in right.get(h,())})]
            v=[]
            for r in u:
                row=[]
                for col in zip(*w):
                    acc=0
                    for aa,bb in zip(r,col):acc=_num(_frac(acc)+_frac(aa)*_frac(bb))
                    row.append(acc)
                v.append(row)
            return ax(k,s,end),v
        _need(op=="reindex","unsupported operator")
        def bij(old,z,rel):
            _need(z["kind"]=="relation" and z["source"]==old,"reindex needs a typed bijection")
            dest=z["target"]
            _need(len(rel)==len(self._axes[old][1])==len(self._axes[dest][1])
                  and len({v[0] for v in rel})==len(rel)==len({v[1] for v in rel}),"not bijective")
            return dest,dict(rel)
        sn,f=bij(s,b,w);tn,g=bij(t,ds[2],vals[2]);fuel.spend(len(rows)*len(cols))
        if k=="relation":return ax(k,sn,tn),sorted([f[x],g[y]] for x,y in u)
        ri={f[l]:i for i,l in enumerate(rows)};ci={g[l]:i for i,l in enumerate(cols)}
        return ax(k,sn,tn),[[u[ri[r]][ci[c]] for c in self._axes[tn][1]] for r in self._axes[sn][1]]

    def evaluate(self,expr,*,budget=200_000):
        wire(expr);fuel=_Fuel(budget); d,v=self._eval(expr,fuel,None,0)
        return self._wrap(d,v) | {"work":budget-fuel.left}


def compile_objects(spec, *, budget=200_000):
    return ObjectSpace(spec,budget=budget)


def replay(spec,expr,receipt,*,budget=200_000):
    """Replay equality of a finite expression and submitted result, not an induction."""
    try:
        expected=compile_objects(spec,budget=budget).evaluate(expr,budget=budget)
        keys={"type","value","fingerprint","work"}
        return type(receipt) is dict and set(receipt)==keys and wire(receipt)==wire(expected)
    except (ValueError,KeyError,TypeError,IndexError,ArithmeticError,RecursionError):
        return False


def prove_path_identity(space,left,right,*,budget=200_000):
    """A universal identity in finite relation/positive path-count semantics.

    Relational composition means existence of a path; matrix multiplication
    over indicators counts paths. Numeric groups retain their existential
    boundaries (indicator(R;S) need not equal indicator(R)·indicator(S)).
    Only support may erase the boundary because every factor is nonnegative.
    Failure to achieve a common normal form means UNKNOWN, not inequality.
    """
    wire([left,right])
    fuel=_Fuel(budget);variables={}
    def normalize(term,depth=0):
        fuel.spend();_need(depth<40 and type(term) is dict,"bad path expression")
        if set(term)=={"ref"}:
            n=_name(term["ref"]);t=space._base(space.schema(n))
            _need(t["kind"]=="relation","only free relation indeterminates admitted")
            variables[n]=dict(t)
            return "relation",t["source"],t["target"],((n,1),)
        _fields(term,"op args")
        op=term["op"]; args=term["args"]
        _need(type(args) is list and op in ("compose","transpose","indicator","support","identity") and
              len(args)==(2 if op=="compose" else 1),"outside universal path fragment")
        k,s,t,path=normalize(args[0],depth+1)
        if op=="compose":
            kind,src,dst,tail=normalize(args[1],depth+1)
            _need(kind==k and src==t,"bad typed composition")
            return k,s,dst,path+tail
        if op=="identity":
            _need(s==t,"identity of non-endomorphism")
            return k,s,t,()
        if op=="indicator":
            _need(k=="relation","indicator requires a relation")
            return "matrix",s,t,(path,) if path else ()
        if op=="support":
            _need(k=="matrix","expected positive path count")
            return "relation",s,t,tuple(x for group in path for x in group)
        rev=lambda w:tuple((n,-sgn) for n,sgn in reversed(w))
        return k,t,s,(rev(path) if k=="relation" else tuple(rev(w) for w in reversed(path)))
    try:
        a=normalize(left);b=normalize(right)
        if a!=b:
            return {"status":"open","work":budget-fuel.left,"reason":"no common typed path diagram"}
        import json
        out={"kind":"universal-finite-path-identity/v1","variables":variables,
             "statement":digest([left,right]),"normal":json.loads(wire(a))}
        return {"status":"verified","certificate":out,"work":budget-fuel.left,
                "scope":"all finite carriers of any size and arbitrary relations of the recorded signatures"}
    except (ValueError, KeyError, TypeError, IndexError, RecursionError) as exc:
        return {"status":"open","work":budget-fuel.left,"reason":str(exc)[:160]}


def verify_path_identity(space,left,right,certificate,*,budget=200_000):
    try:
        proof=prove_path_identity(space,left,right,budget=budget)
        return (proof["status"]=="verified" and type(certificate) is dict and
                wire(certificate)==wire(proof["certificate"]))
    except (TypeError,KeyError,ValueError,IndexError,RecursionError):
        return False


def _path_problem(space,left,right,fuel):
    terms=[]; variables={}
    for expr in (left,right):
        one=prove_path_identity(space,expr,expr,budget=fuel.left)
        fuel.spend(one["work"])
        _need(one["status"]=="verified","unsupported or exhausted relation expression")
        variables.update(one["certificate"]["variables"])
        terms.append(one["certificate"]["normal"])
    (k,s,t,p),(k2,s2,t2,q)=terms
    _need((k,s,t)==("relation",s2,t2) and k2=="relation",
          "inclusion requires two relation expressions with the same endpoints")
    return tuple(tuple(x) for x in p),tuple(tuple(x) for x in q),variables


def _pattern_adjacency(p,fuel):
    # The canonical witnessing path has one fresh vertex per position and
    # only these oriented labelled edges. Additional carriers, if needed,
    # may have an isolated point. They cannot create an extra labelled edge.
    adj={}
    for i,(n,d) in enumerate(p):
        fuel.spend()
        adj.setdefault((n,d,i),[]).append(i+1)
        adj.setdefault((n,-d,i+1),[]).append(i)
    return adj


def path_inclusion(space,left,right,*,budget=200_000):
    """Complete bounded-work test for positive binary path query containment.

    Testing whether Q holds at the endpoints of the canonical P instance is
    sufficient *and* necessary for P <= Q for all finite interpretations.
    A successful map composes with any P witness. A failure is refuted by
    the canonical instance itself. Never reduce numerical matrix <= this way.
    """
    fuel=_Fuel(budget)
    try:
        p,q,var=_path_problem(space,left,right,fuel);adj=_pattern_adjacency(p,fuel)
        reach={0}; layers=[]
        for n,d in q:
            prev={}
            for u in sorted(reach):
                fuel.spend()
                for v in adj.get((n,d,u),()):prev.setdefault(v,u)
            layers.append(prev);reach=set(prev)
            if not reach: break
        c={"kind":"universal-finite-path-inclusion/v1","variables":var,
           "statement":digest([left,right])}
        if len(p) in reach and len(layers)==len(q):
            route=[len(p)]
            for prev in reversed(layers):route.append(prev[route[-1]])
            c["map"]=list(reversed(route));status="verified"
        else:
            c["counterinterpretation"]={"canonical_left":True,"path":[list(e) for e in p],
                                        "endpoints":[0,len(p)]}
            status="refuted"
        return {"status":status,"work":budget-fuel.left,"certificate":c,
                "scope":"positive binary path containment on arbitrary finite carriers"}
    except (ValueError,KeyError,TypeError,IndexError,RecursionError) as exc:
        return {"status":"open","work":budget-fuel.left,"reason":str(exc)[:160]}


def check_path_inclusion(space,left,right,cert,*,budget=200_000):
    """Validate an explicit map, or propagate exact reachability in its model.

    The checker does not invoke the searcher nor trust its status or a missing
    search path. A refutation can never serve as a lemma.
    """
    try:
        wire(cert);fuel=_Fuel(budget);p,q,var=_path_problem(space,left,right,fuel)
        _need(type(cert) is dict and cert.get("kind")=="universal-finite-path-inclusion/v1"
              and cert.get("variables")==var and cert.get("statement")==digest([left,right]),
              "wrong signatures or statement")
        keys={"kind","variables","statement"};adj=_pattern_adjacency(p,fuel)
        if set(cert)==keys|{"map"}:
            path=cert["map"]
            _need(type(path) is list and len(path)==len(q)+1 and
                  all(type(i) is int and 0<=i<=len(p) for i in path) and path[0]==0 and path[-1]==len(p),
                  "incorrect endpoint-preserving map")
            for (n,d),a,b in zip(q,path,path[1:]):
                fuel.spend();_need(b in adj.get((n,d,a),()),"map does not preserve edge")
            return {"accepted":True,"polarity":"proof"}
        _need(set(cert)==keys|{"counterinterpretation"} and wire(cert["counterinterpretation"])==wire({
            "canonical_left":True,"path":[list(e) for e in p],"endpoints":[0,len(p)]}),
            "incorrect finite counterinterpretation")
        reach={0}
        for n,d in q:
            nxt=set()
            for u in reach:
                fuel.spend();nxt.update(adj.get((n,d,u),()))
            reach=nxt
            if not reach:break
        _need(len(p) not in reach,"target realized in purported counterinterpretation")
        return {"accepted":True,"polarity":"refutation"}
    except (ValueError,KeyError,TypeError,IndexError,RecursionError) as exc:
        return {"accepted":False,"reason":str(exc)[:160]}
