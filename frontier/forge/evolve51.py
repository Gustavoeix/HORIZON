"""Obstruction-driven invention of exact, order-sensitive ranking programs.

The DSL composes letters into patterns and adds/scales their scattered-occurrence
counts. Features are proposed dynamically. Word contexts are unbounded. Only
a context coefficient proof (reconstructed independently) closes termination.
No trained model, corpus, host call, dynamic code execution or network access.
"""
from collections import Counter, deque
from functools import lru_cache
from math import gcd

from .creative import _word_source

MAX_PATTERN = 12             # DSL/replay resource ceiling, not proof horizon
MAX_TERMS = 12
MAX_BUDGET = 8192
TAG = "contextual_subsequence_descent.v1"
_ERRORS = (ValueError, TypeError, KeyError, IndexError, RecursionError)
EMPTY = ((), ())


def _must(b):
    if not b:
        raise ValueError("outside contextual ranking contract")


def _parse(p):
    _must(type(p) is dict and type(p.get("target")) is dict and
          type(p.get("objects")) is dict and type(p.get("target", {}).get("on")) is str)
    name, alphabet, pairs = _word_source(p)
    _must(set(p["objects"]) == {name})
    return tuple(alphabet), tuple((tuple(a), tuple(b)) for a,b in pairs)


def _compile(ast, alphabet):
    # Type separation: a sequence pattern is not a numerical rank.
    nodes = 0
    def visit(e, kind, depth):
        nonlocal nodes
        nodes += 1
        _must(nodes <= 512 and depth <= 48 and type(e) is dict)
        op=e.get("op")
        if kind == "pattern":
            if op == "letter":
                _must(set(e)=={"op","symbol"} and type(e["symbol"]) is str and e["symbol"] in alphabet)
                return (e["symbol"],)
            _must(op == "then" and set(e)=={"op","left","right"})
            w=visit(e["left"],kind,depth+1)+visit(e["right"],kind,depth+1)
            _must(len(w)<=MAX_PATTERN)
            return w
        if op == "occurrences":
            _must(set(e)=={"op","pattern"})
            return Counter({visit(e["pattern"],"pattern",depth+1):1})
        if op == "sum":
            _must(set(e)=={"op","left","right"})
            f=visit(e["left"],kind,depth+1)+visit(e["right"],kind,depth+1)
        else:
            _must(op=="scale" and set(e)=={"op","coefficient","value"} and
                  type(e["coefficient"]) is int and 1<=e["coefficient"]<=4096)
            f=Counter({p:k*e["coefficient"] for p,k in visit(e["value"],kind,depth+1).items()})
        _must(len(f)<=MAX_TERMS and max(f.values())<=4096)
        return f
    return visit(ast,"rank",0)


def _ast(coeffs):
    def word(w):
        if len(w)==1:
            return {"op":"letter","symbol":w[0]}
        j=len(w)//2
        return {"op":"then","left":word(w[:j]),"right":word(w[j:])}
    exprs=[]
    for w,k in sorted(coeffs.items()):
        e={"op":"occurrences","pattern":word(w)}
        exprs.append(e if k==1 else {"op":"scale","coefficient":k,"value":e})
    e=exprs[0]
    for t in exprs[1:]:
        e={"op":"sum","left":e,"right":t}
    return e


def _segments(pattern, word):
    # Matrix of the embedding automaton: entry i,j counts subsequences
    # spelling pattern[i:j]. Each next letter right-multiplies by I+N_c.
    d=len(pattern)+1
    mat=[[int(i==j) for j in range(d)] for i in range(d)]
    for c in word:
        for j in range(d-1,0,-1):
            if pattern[j-1]==c:
                for i in range(j):
                    mat[i][j]+=mat[i][j-1]
    return mat


def _replay(p, certificate):
    alphabet,rules=_parse(p)
    _must(type(certificate) is dict and set(certificate)=={"kind","program"} and certificate["kind"]==TAG)
    terms=_compile(certificate["program"],alphabet)
    for left,right in rules:
        # For u -> v, consider arbitrary x_u and y_v. Aggregate BEFORE the
        # positivity test: contributions from different patterns can cancel.
        delta=Counter()
        for pat,k in terms.items():
            A,B=_segments(pat,left),_segments(pat,right)
            for i in range(len(pat)):
                for j in range(i+1,len(pat)+1):
                    delta[(pat[:i],pat[j:])]+=k*(A[i][j]-B[i][j])
        if delta[EMPTY]<1 or any(x<0 for x in delta.values()):
            return False
    return True


def verify(packet, certificate):
    """Replay against the complete original rules; guesses do not certify."""
    try:
        return _replay(packet,certificate)
    except _ERRORS:
        return False


def run_program(packet, program):
    certificate={"kind":TAG,"program":program}
    ok=verify(packet,certificate)
    return {"verified":ok,"status":"proved" if ok else "open","certificate":certificate if ok else None}


def _occ(pat, word):
    dp=[1]+[0]*len(pat)
    for c in word:
        for i in range(len(pat),0,-1):
            if pat[i-1]==c: dp[i]+=dp[i-1]
    return dp[-1]


def value(program, word, alphabet):
    """Execute a typed rank program, not Python from a proof packet."""
    _must(type(alphabet) in (list,tuple) and 1<=len(alphabet)<=5 and
          all(type(c) is str and 0<len(c)<=100 for c in alphabet) and len(set(alphabet))==len(alphabet))
    _must(type(word) in (tuple,list) and len(word)<=8192 and all(c in alphabet for c in word))
    return sum(k*_occ(pat,word) for pat,k in _compile(program,tuple(alphabet)).items())


def _witness(w, index, part, rules):
    """Finite counterexample when found; failure of the sufficient test is
    otherwise only an unresolved symbolic obligation."""
    a,b=rules[index]
    pre,post=part
    for factor in (0,1,2):
        x=pre*factor; y=post*factor
        d=sum(k*(_occ(pat,x+a+y)-_occ(pat,x+b+y)) for pat,k in w)
        if d<=0:
            return {"rule":index,"left_context":list(x),"right_context":list(y),"drop":d}
    return None


def discover(packet,budget=256,*,ablate=()):
    """Generate concepts by pattern mutation and deficit-directed recombination.
    'order' removes noncommutative features; 'recombine' disables crossover.
    All input quantities are exact, and exhaustion means OPEN. Work is one
    scored candidate, not tokens/time; generated and expanded objects are bounded.
    """
    out={"status":"open","verified":False,"work_used":0,"program":None,"certificate":None,
         "archive":{"evaluated":0,"mutations":0,"crossovers":0,"diverse_signatures":0,
                    "rejects_explained_by_prior_witness":0,"counterexamples":[],"events":[]}}
    try:
        alphabet,rules=_parse(packet)
        _must(type(budget) is int and 0<=budget<=MAX_BUDGET and type(ablate) in (tuple,list,set)
              and set(ablate)<= {"order","recombine"})
    except _ERRORS:
        out["reason"]="unsupported input or resource contract"
        return out
    if not budget:
        out["reason"]="budget exhausted"
        return out
    n=len(rules)
    arc=out["archive"]
    # Count table is mission-local: discarded on return and bounded even when
    # candidates grow. Key is a subword of an actually proposed program.
    occ=lru_cache(maxsize=4096)(_occ)
    @lru_cache(maxsize=128)
    def column(pat):
        ret=Counter()
        for i in range(len(pat)):
            for j in range(i+1,len(pat)+1):
                p,m,s=pat[:i],pat[i:j],pat[j:]
                for h,(l,r) in enumerate(rules):
                    d=occ(m,l)-occ(m,r)
                    if d:ret[(h,p,s)]+=d
        return ret
    # Each occurrence pattern is generated as a child of a *present* prefix
    # (even if that prefix had zero drift). This preserves stepping stones.
    seeds=deque((((a,),1),) for a in alphabet)
    cross=deque()
    seen=set()
    reserved=set(seeds)
    # MAP-style archive keyed by the actual uncovered mathematical obligations.
    # For a given signature keep the shortest (lowest description cost) term.
    archive={}
    evidence=[]
    def offer(q, dest):
        if q not in reserved and len(reserved) < len(alphabet)+budget*(len(alphabet)+4):
            dest.append(q);reserved.add(q)
    def witness_value(q,wi):
        h,x,y=wi
        a,b=rules[h]
        return sum(k*(occ(w,x+a+y)-occ(w,x+b+y)) for w,k in q)
    while (seeds or cross) and out["work_used"]<budget:
        # Reserve alternating opportunities for deeper mutation and repairing
        # known deficits. Unlike population-only selection, an inconclusive
        # stepping stone can still be extended.
        choose_cross=bool(cross and (not seeds or out["work_used"]%2==1))
        q=(cross if choose_cross else seeds).popleft()
        if q in seen:continue
        seen.add(q)
        out["work_used"]+=1;arc["evaluated"]+=1
        if choose_cross:arc["crossovers"]+=1
        else:
            w=q[0][0]
            if len(w)>1:arc["mutations"]+=1
            if "order" not in ablate and len(w)<MAX_PATTERN:
                for c in alphabet:
                    w2=w+(c,)
                    if any(occ(w2,left)>0 for left,_ in rules):
                        offer(((w2,1),),seeds)
        d=Counter()
        for w,k in q:
            for key,v in column(w).items(): d[key]+=k*v
        # Deficits below 0 refer to an undecided symbolic-coefficient
        # obligation, not automatically to an actual refuting word/context.
        deficits={(j,(),()):1-d[j,(),()] for j in range(n) if d[j,(),()]<1}
        deficits.update({key:-v for key,v in d.items() if key[1:]!=EMPTY and v<0})
        if not deficits:
            prog=_ast(dict(q))
            checked=run_program(packet,prog)
            if checked["verified"]:
                out.update(checked,program=prog,reason="all contextual coefficients rechecked")
                arc["events"].append({"operation":"close","terms":len(q),"longest":max(map(lambda x:len(x[0]),q))})
                break
            raise AssertionError("candidate search and independent checker disagree")
        key=min(deficits,key=lambda t:(len(t[1])+len(t[2]),t))
        prior=next((wi for wi in evidence if witness_value(q,wi)<=0),None)
        if prior is not None:arc["rejects_explained_by_prior_witness"]+=1
        elif len(evidence)<12:
            wi=_witness(q,key[0],key[1:],rules)
            if wi:
                witness=(wi["rule"],tuple(wi["left_context"]),tuple(wi["right_context"]))
                if witness not in evidence:
                    evidence.append(witness)
                    arc["counterexamples"].append({**wi,"program":_ast(dict(q))})
        sig=frozenset(deficits)
        size=sum(k*len(w) for w,k in q)
        if "recombine" not in ablate:
            # Repair a specific failed obligation with a complementary parent.
            # Try both a simple sum and the exact smallest coefficient clearing
            # the parent's observed deficit. Independent global replay follows.
            fixes=[]
            for sig2,(q2,d2,size2) in archive.items():
                if sig2==sig:continue
                a=next((t for t in sorted(deficits) if d2[t]>0),None)
                b=next((t for t in sorted(sig2) if d[t]>0),None)
                if a is None or b is None: continue
                fixes.append((len(sig & sig2),len(sig2),size2,q2,a,d2[a]))
            for _,__,___,q2,col,gain in sorted(fixes)[:2]:
                for k in sorted({1,(deficits[col]+gain-1)//gain}):
                    s=Counter(dict(q))
                    for pat,i in q2:s[pat]+=k*i
                    g=gcd(*s.values())
                    s={w:v//g for w,v in s.items()}
                    if len(s)<=MAX_TERMS and max(s.values())<=4096:offer(tuple(sorted(s.items())),cross)
        if sig in archive:
            if size < archive[sig][2]:archive[sig]=(q,d,size)
        elif len(archive)<64:
            archive[sig]=(q,d,size)
        arc["diverse_signatures"]=len(archive)
    else:
        out["reason"]="budget exhausted" if (seeds or cross) else "search exhausted in the explored grammar"
    return out
