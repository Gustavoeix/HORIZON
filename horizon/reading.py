"""Read universal homogeneous quadratic statements in bounded display math.

A document is never code. Even an extracted claim is proved again over R.
"""
import ast
import re
from fractions import Fraction as F
from itertools import combinations, permutations
from math import gcd

from frontier.forge import engine
from frontier.forge.ir import digest
from frontier.forge.quadratic import KIND, matrix, sharpen, need


def polynomial(text):
    """Parse integer polynomial notation without evaluation or a symbolic parser."""
    need(len(text) <= 1500)
    text = text.replace(r"\,", " ").replace(r"\!", "").replace(r"\displaystyle", "")
    text = re.sub(r"_\{([a-zA-Z0-9]+)\}",r"_\1",text)
    text = text.replace("^","**").replace(r"\cdot","*").replace(r"\times","*")
    text = text.replace(r"\left","").replace(r"\right","").replace("{","(").replace("}",")")
    text = re.sub(r"(?<=[0-9)])(?=[a-zA-Z(])","*",text)
    need(re.fullmatch(r"[A-Za-z0-9_()+*\s-]+",text))
    tree = ast.parse(text.strip(),mode="eval")
    need(sum(1 for _ in ast.walk(tree)) <= 250)

    def product(a,b):
        out = {}
        for x,c in a.items():
            for y,d in b.items():
                need(len(x)+len(y)<=2)
                key = tuple(sorted(x+y))
                out[key] = out.get(key,0)+c*d
        return out

    def visit(t):
        if isinstance(t,ast.Name):
            need(re.fullmatch("[A-Za-z][A-Za-z_0-9]{0,23}",t.id))
            return {(t.id,):1}
        if isinstance(t,ast.Constant):
            need(type(t.value) is int and abs(t.value)<=10**6)
            return {():t.value}
        if isinstance(t,ast.UnaryOp) and isinstance(t.op,ast.USub):
            return {m:-v for m,v in visit(t.operand).items()}
        need(isinstance(t,ast.BinOp))
        a = visit(t.left)
        if isinstance(t.op,ast.Pow):
            need(isinstance(t.right,ast.Constant) and type(t.right.value) is int and t.right.value==2)
            return product(a,a)
        b = visit(t.right)
        if isinstance(t.op,ast.Mult):
            return product(a,b)
        need(isinstance(t.op,(ast.Add,ast.Sub)))
        for k,v in b.items():
            a[k] = a.get(k,0) + (v if isinstance(t.op,ast.Add) else -v)
        return a

    return {k:v for k,v in visit(tree.body).items() if v}


def gram(form):
    need(form and all(len(m)==2 and abs(c)<=10**8 for m,c in form.items()))
    names = sorted({x for m in form for x in m})
    need(1 <= len(names) <= 12)
    a = [[0]*len(names) for _ in names]
    for (x,y),v in form.items():
        i,j = names.index(x),names.index(y)
        a[i][j] += v
        a[j][i] += v
    g = gcd(*(x for row in a for x in row))
    return names, [[x//g for x in row] for row in a]


def displays(paper):
    text = paper["text"]
    for block in re.finditer(r"\$\$(.{1,1500}?)\$\$|\\\[(.{1,1500}?)\\\]",text,re.S):
        yield block.start(), (block[1] or block[2]).strip()


def extract(expr):
    # For equality chains the common form is a candidate for independent
    # positivity testing. Any broken coefficient identity rejects the chain.
    expr = expr.rstrip(".,; ").replace("≥",">=").replace(r"\geq",">=").replace(r"\ge",">=")
    expr = expr.replace("≤","<=").replace(r"\leq","<=").replace(r"\le","<=")
    parts = re.split(r"(>=|<=)",expr)
    need(len(parts) in (1,3))
    def chain(s):
        polys = [polynomial(x) for x in s.split("=")]
        need(all(p == polys[0] for p in polys))
        return polys[0]
    a = chain(parts[0])
    if len(parts)==1:
        need("=" in expr)
    else:
        b = chain(parts[2])
        if parts[1]=="<=":
            a,b = b,a
        a = {k:a.get(k,0)-b.get(k,0) for k in a.keys() | b.keys()}
    return gram({k:v for k,v in a.items() if v})


def signature(a):
    """Exact equivalence under renaming for small forms, without title overlap."""
    n = len(a)
    orders = permutations(range(n)) if n <= 5 else [range(n)]
    return min(tuple(a[i][j] for i in p for j in p) for p in orders)


def representations(a, sources, limit):
    """Find a positive combination of embedded operators by exact elimination."""
    n = len(a)
    keys = [(i,j) for i in range(n) for j in range(i,n)]
    basis, mappings = {}, {}
    residual = {k:F(a[k[0]][k[1]]) for k in keys if a[k[0]][k[1]]}
    solution = {}
    seen = set()
    work = 0

    def add(out, vector, scale):
        for k,c in vector.items():
            out[k] = out.get(k,0)+scale*c
            if not out[k]:
                del out[k]

    for sid,b in sources:
        for ids in permutations(range(n),len(b)):
            if work >= limit:
                return [],work
            work += 1
            col = {tuple(sorted((i,j))):F(b[u][v]) for u,i in enumerate(ids)
                   for v,j in enumerate(ids) if i<=j and b[u][v]}
            frozen = frozenset(col.items())
            if frozen in seen:
                continue
            seen.add(frozen)
            mappings[work] = (sid,ids)
            combo = {work:F(1)}
            for k,(v,w) in basis.items():
                scale = -col.get(k,0)
                if scale:
                    add(col,v,scale)
                    add(combo,w,scale)
            if not col:
                continue
            k = min(col)
            scale = col[k]
            for v in (col,combo):
                for j in v:
                    v[j] /= scale
            basis[k] = col,combo
            t = residual.get(k,0)
            if t:
                add(residual,col,-t)
                add(solution,combo,t)
            if not residual:
                if all(t>0 for t in solution.values()):
                    return [dict(operator=mappings[i][0], embedding=list(mappings[i][1]),
                                 weight=[t.numerator,t.denominator]) for i,t in solution.items()],work
                break
    return [],work


def read(papers, target, allowance, keep):
    need(type(papers) is list and len(papers)<=128)
    spent, rejected, parsed = 0,0,0
    operators, groups, links = {},{},[]

    def solve(p):
        nonlocal spent
        if allowance-spent < 3:
            return None
        out = engine.research(p,budget=allowance-spent-2,evaluation=True)
        spent += out["work"]+2
        cert = out.get("certificate")
        if cert and engine.verify(p,cert).get("accepted") is True:
            return cert
        return None
    for paper in papers:
        need(type(paper) is dict and set(paper)=={"source","domain","text"})
        need(all(type(v) is str and v.strip() for v in paper.values()))
        for offset,formula in displays(paper):
            if spent >= allowance or parsed >= 512:
                break
            parsed += 1
            spent += 1
            try:
                names,a = extract(formula)
            except (SyntaxError,ValueError,TypeError,RecursionError,OverflowError):
                rejected += 1
                continue
            p = dict(kind=KIND,matrix=a)
            key = digest(p)
            origin = dict(source=paper["source"],domain=paper["domain"],offset=offset,
                          formula=formula,variables=names)
            if key not in operators:
                cert = solve(p)
                if not cert:
                    continue
                operators[key] = dict(problem=p,certificate=cert,origins=[],
                                      status="refuted" if "counterexample" in cert["receipt"] else "proved")
            op = operators[key]
            if op["status"]=="proved":
                group = groups.setdefault(signature(a),[])
                if group and group[0]["domain"]!=origin["domain"] and group[0]["source"]!=origin["source"]:
                    links.append(dict(left=group[0],right=origin,relation="equal normalized coefficient form up to permutation"))
                group.append(origin)
            op["origins"].append(origin)
    report = dict(displays=parsed,rejected=rejected,operators=operators,connections=links,
                  synthesis=[],lemmas=[],obstacles=[],spent=spent,
                  scope="Universal real forms extracted from displays only. Prose and source attribution remain unchecked.")
    if not target and keep and spent<allowance:
        # Compose two independently validated operators, sharing one coordinate.
        # This invents an auxiliary model. No equivalence with the prose is assumed.
        pair = next(((left,right) for left,right in combinations(
            [(k,origin) for k,op in operators.items() if op["status"]=="proved"
             and 2<=len(op["problem"]["matrix"])<=6 for origin in op["origins"]],2)
             if left[1]["domain"]!=right[1]["domain"] and left[1]["source"]!=right[1]["source"]),None)
        if pair:
            x,y = [operators[k]["problem"]["matrix"] for k,_ in pair]
            n = len(x)+len(y)-1
            joined = [[0]*n for _ in range(n)]
            for offset,block in ((0,x),(len(x)-1,y)):
                for i,row in enumerate(block):
                    for j,t in enumerate(row):
                        joined[offset+i][offset+j] += t
            target = dict(kind=KIND,matrix=joined)
            report["auxiliary_model"] = dict(problem=target, shared=len(x)-1,
                sources=[origin["source"] for _,origin in pair], scope="invented coordinate identification only")
            spent += 1
    if not target or target.get("kind") not in (KIND,"quadratic_sharp") or spent>=allowance:
        report["spent"] = spent
        return report
    a = matrix(dict(kind=KIND,matrix=target["matrix"]))
    n = len(a)
    sources = [(k,o["problem"]["matrix"]) for k,o in operators.items() if o["status"]=="proved"]
    if n<=12 and sources:
        route,work = representations(a,sources,min(256,(allowance-spent)//3))
        spent += work
        report["synthesis"] = route
        if route:
            # Instantiate the checked source squares and replay against the full matrix.
            terms = []
            for step in route:
                rows = operators[step["operator"]]["certificate"]["receipt"]["squares"]
                for u,v,w in rows:
                    r = F(u,v)*F(*step["weight"])
                    vector = [0]*n
                    for i,t in zip(step["embedding"],w):
                        vector[i] = t
                    terms.append([r.numerator,r.denominator,vector])
            p = dict(kind=KIND,matrix=a)
            cert = dict(kind=engine.EXPLORE_TAG,problem=digest(p),receipt=dict(
                contract=digest(p),squares=terms,pivots=[]))
            if spent<allowance:
                spent += 1
                if engine.verify(p,cert)["accepted"]:
                    report["composed"] = cert
    # Generate directions from the problem alone, including contrasts absent in all sources.
    if keep and spent < allowance:
        base = solve(dict(kind=KIND,matrix=a))
        if base and "squares" in base["receipt"]:
            candidates = []
            for i,j in list(combinations(range(n),2))+[(i,None) for i in range(n)]:
                if spent >= allowance-2*n-4:
                    break
                d = [int(k==i)-int(k==j) for k in range(n)]
                if d == target.get("direction"):
                    continue
                spent += 1
                b,frac,x = sharpen(a,base["receipt"]["squares"],d)
                if any(abs(t)>10**9 for row in b for t in row):
                    continue
                # Prefer directions joining coordinates with no direct coupling.
                score = (j is not None and a[i][j]==0, bool(frac[0]), F(*frac))
                candidates.append((score,d))
            report["directions_tested"] = len(candidates)
            report["equality_equations"] = [v for _,_,v in base["receipt"]["squares"]]
            report["compressed"] = base
            report["rank"] = len(base["receipt"]["squares"])
            for _,d in sorted(candidates,reverse=True)[:keep]:
                p = dict(kind="quadratic_sharp",matrix=a,direction=d)
                cert = solve(p)
                if cert:
                    key = "lemmas" if cert["receipt"]["coefficient"][0] else "obstacles"
                    report[key].append(dict(problem=p,certificate=cert))
        elif base:
            report["obstacles"].append(dict(problem=dict(kind=KIND,matrix=a),certificate=base))
    report["spent"] = spent
    return report
