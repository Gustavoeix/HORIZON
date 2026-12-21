"""Fixed numeric routines, executed only in the resource-limited worker."""
import json, sys

def execute(d,b):
    op=d["operation"]
    if op=="polynomial_gcd":
        a,c=d["a"],d["b"]
        if b=="sympy":
            import sympy as s
            x=s.Symbol("x")
            g=s.gcd(s.Poly.from_list(a[::-1],x,domain=s.QQ),s.Poly.from_list(c[::-1],x,domain=s.QQ))
            return [str(i) for i in g.all_coeffs()[::-1]]
        if b=="flint":
            from flint import fmpq_poly
            return [str(i) for i in fmpq_poly(a).gcd(fmpq_poly(c)).coeffs()]
        if b=="sage":
            from sage.all import QQ, PolynomialRing
            R=PolynomialRing(QQ,"x")
            return [str(i) for i in R(a).gcd(R(c)).list()]
    if op=="graph_distance":
        import networkx as n
        g=n.Graph();g.add_nodes_from(range(d["vertices"]));g.add_edges_from(d["edges"])
        try: return n.shortest_path(g,d["source"],d["target"])
        except n.NetworkXNoPath: return None
    if op=="independent_set":
        import numpy as np
        from scipy.optimize import Bounds,LinearConstraint,milp
        n=d["vertices"]
        if not d["edges"]: return list(range(n))
        A=np.zeros((len(d["edges"]),n))
        for i,(a,b) in enumerate(d["edges"]): A[i,[a,b]]=1
        r=milp(-np.ones(n),integrality=np.ones(n),bounds=Bounds(0,1),
               constraints=LinearConstraint(A,-np.inf,1),options={"time_limit":2.0})
        return None if r.x is None else [i for i,z in enumerate(r.x) if z>.5]
    if op=="bounded_linear_witness":
        n=len(d["lower"])
        if b=="z3":
            import z3 as z
            x=[z.Int("v"+str(i)) for i in range(n)]
            s=z.Solver();s.set(timeout=1800)
            for t,l,h in zip(x,d["lower"],d["upper"]): s.add(t>=l,t<=h)
            for tag,cs,v in d["rows"]:
                a=sum(c*t for c,t in zip(cs,x));s.add(a==v if tag=="eq" else a<=v)
            check=s.check()
            return [s.model().eval(t,model_completion=True).as_long() for t in x] if check==z.sat else str(check)
        if b=="cvc5":
            import cvc5 as c
            s=c.Solver();K=c.Kind;s.setLogic("QF_LIA");s.setOption("produce-models","true");s.setOption("tlimit-per","1800")
            x=[s.mkConst(s.getIntegerSort(),"v"+str(i)) for i in range(n)]
            I=s.mkInteger;T=s.mkTerm
            for t,l,h in zip(x,d["lower"],d["upper"]):
                s.assertFormula(T(K.LEQ,I(l),t));s.assertFormula(T(K.LEQ,t,I(h)))
            for tag,cs,v in d["rows"]:
                terms=[T(K.MULT,I(k),t) for k,t in zip(cs,x)]
                a=terms[0] if n==1 else T(K.ADD,*terms)
                s.assertFormula(T(K.EQUAL if tag=="eq" else K.LEQ,a,I(v)))
            r=s.checkSat()
            return [int(s.getValue(t).getIntegerValue()) for t in x] if r.isSat() else str(r)
    raise ValueError("unsupported worker operation")

if __name__=="__main__":
    try: print(json.dumps({"ok":True,"result":execute(json.load(sys.stdin),sys.argv[1])},allow_nan=False))
    except ImportError: print('{"ok":false,"status":"unavailable"}')
    except Exception as e: print(json.dumps({"ok":False,"status":"unverified","diagnostic":type(e).__name__}))

