"""Exact residual-concept invention for compositional regular word specifications.

The learner sees answers to membership tests, builds an observation table,
and refines it with shortest disagreements. A separate replay checks a
finite inductive relation against the original component specification.
The synthesized fold implements its language on all finite words, not
only the prefixes considered during search.
"""
from collections import deque
from dataclasses import dataclass
from itertools import combinations
import re

from .morphe import key

MAX_ALPHABET = 8
MAX_COMPONENTS = 4
MAX_COMPONENT_STATES = 24
MAX_HYPOTHESIS_STATES = 32
MAX_RELATION = 4096
MAX_TABLE = 384
MAX_MEMBERSHIP = 8192
MAX_PREFIX_CACHE = 8192
MAX_WORD = 512     # evidence/search only; not the interpreter's word length
MAX_BUDGET = 200000
SCHEMA = "residual_invention_v1"


class _Limit(Exception):
    pass


class _Work:
    def __init__(self,n):
        if type(n) is not int or not 0 <= n <= MAX_BUDGET:
            raise ValueError("concept work budget must be 0..200000")
        self.n = n
        self.used = 0

    def take(self,n=1):
        if self.used + n > self.n:
            raise _Limit("work budget")
        self.used += n


def _index(x,n):
    return type(x) is int and 0 <= x < n


def _machine(raw, width, cap):
    if type(raw) is not dict or set(raw) != {"initial", "transitions", "accepting"}:
        raise ValueError("expected deterministic recognizer table")
    trans = raw["transitions"]
    if type(trans) is not list or not 1 <= len(trans) <= cap:
        raise ValueError("recognizer state bound")
    n=len(trans)
    if any(type(row) is not list or len(row) != width or
           not all(_index(a,n) for a in row) for row in trans):
        raise ValueError("invalid deterministic transition table")
    initial, accepting = raw["initial"], raw["accepting"]
    if (not _index(initial,n) or type(accepting) is not list or
            len(accepting) > n or not all(_index(a,n) for a in accepting)
            or len(set(accepting)) != len(accepting)):
        raise ValueError("invalid initial or accepting states")
    return initial, tuple(map(tuple,trans)), frozenset(accepting)


def _formula(x,n,depth=0):
    if _index(x,n):
        return x
    if depth >= 5 or type(x) is not list or not x or type(x[0]) is not str:
        raise ValueError("Boolean combination outside supported fragment")
    op,*args=x
    if (op == "not" and len(args)==1) or (op in {"and","or","xor"} and len(args)==2):
        return (op,*(_formula(a,n,depth+1) for a in args))
    raise ValueError("invalid Boolean operator")


def _eval(f,b):
    if type(f) is int:
        return b[f]
    op,*a=f
    if op=="not":
        return not _eval(a[0],b)
    x,y=(_eval(q,b) for q in a)
    if op=="and":
        return x and y
    if op=="or":
        return x or y
    return x != y


@dataclass(frozen=True)
class _Teacher:
    alphabet: tuple
    components: tuple
    formula: object

    @property
    def start(self):
        return tuple(i for i,_,_ in self.components)

    def step(self,p,a):
        return tuple(m[q][a] for q,(_,m,_) in zip(p,self.components))

    def output(self,p):
        return _eval(self.formula,tuple(q in a for q,(_,_,a) in zip(p,self.components)))

    def state(self,p):
        return (type(p) is list and len(p)==len(self.components)
                and all(_index(a,len(t)) for a,(_,t,_) in zip(p,self.components)))


def _teacher(spec):
    if type(spec) is not dict or set(spec) != {"alphabet","components","accept"}:
        raise ValueError("word specification expects alphabet, components and accept")
    sigma, parts = spec["alphabet"], spec["components"]
    if (type(sigma) is not list or not 1 <= len(sigma) <= MAX_ALPHABET
            or any(type(a) is not str or not re.fullmatch(r"[A-Za-z][A-Za-z0-9_]{0,23}",a) for a in sigma)
            or len(set(sigma)) != len(sigma)):
        raise ValueError("bounded named alphabet required")
    if type(parts) is not list or not 1 <= len(parts) <= MAX_COMPONENTS:
        raise ValueError("component count must be 1..4")
    return _Teacher(tuple(sigma),
                    tuple(_machine(p,len(sigma),MAX_COMPONENT_STATES) for p in parts),
                    _formula(spec["accept"],len(parts)))


def _word(xs,n):
    return type(xs) is list and len(xs)<=MAX_WORD and all(_index(a,n) for a in xs)


def _equivalence(teacher,hypothesis,work):
    """Exact teacher objection or a finite inductive relation for replay."""
    initial, transition, accepting=_machine(hypothesis,len(teacher.alphabet),MAX_HYPOTHESIS_STATES)
    r=(teacher.start,initial)
    todo=deque([r]); paths={r:None}
    while todo:
        p,q=todo.popleft()
        work.take(1+len(teacher.alphabet))
        if teacher.output(p)!=(q in accepting):
            letters=[]
            k=(p,q)
            while paths[k] is not None:
                k,a=paths[k]
                letters.append(a)
            if len(letters)>MAX_WORD:
                raise _Limit("counterexample length")
            return tuple(reversed(letters)),None
        for a in range(len(teacher.alphabet)):
            z=(teacher.step(p,a),transition[q][a])
            if z not in paths:
                if len(paths)>=MAX_RELATION:
                    raise _Limit("equivalence relation bound")
                paths[z]=((p,q),a)
                todo.append(z)
    return None,[[list(p),q] for p,q in paths]


def invent_recognizer(spec,budget=30000):
    """Learn a fold from exact teacher counterexamples; search/replay each capped."""
    t=_teacher(spec); W=_Work(budget); width=len(t.alphabet)
    P=[()]; S=[()]; P_seen={()}; S_seen={()}
    prefixes={():t.start}; answers={}
    counterexamples=[]
    hyp=None

    def query(w):
        W.take()
        if len(w)>MAX_WORD:
            raise _Limit("membership word bound")
        if w not in answers:
            if len(answers)>=MAX_MEMBERSHIP:
                raise _Limit("membership cache bound")
            base=w
            while base not in prefixes:
                W.take()
                base=base[:-1]
            p=prefixes[base]
            for i,a in enumerate(w[len(base):],len(base)+1):
                W.take()
                p=t.step(p,a)
                if len(prefixes) < MAX_PREFIX_CACHE:
                    prefixes[w[:i]]=p
            answers[w]=t.output(p)
        return answers[w]

    def row(p):
        return tuple(query(p+s) for s in S)

    def append(xs, seen, value):
        if value not in seen:
            if len(xs)>=MAX_TABLE:
                raise _Limit("observation table bound")
            xs.append(value); seen.add(value)

    try:
        while True:
            r={p:row(p) for p in P}
            rows=set(r.values())
            r_extended={(p,a):row(p+(a,)) for p in P for a in range(width)}
            missing=next(((p,a) for p,a in r_extended if r_extended[p,a] not in rows),None)
            if missing is not None:
                p,a=missing
                append(P,P_seen,p+(a,))
                continue
            reps={}
            split=None
            for p in P:
                W.take()
                q=reps.setdefault(r[p],p)
                for a in range(width):
                    W.take()
                    u,v=r_extended[p,a],r_extended[q,a]
                    if u!=v:
                        idx=next(i for i,(x,y) in enumerate(zip(u,v)) if x!=y)
                        split=(a,)+S[idx]
                        break
                if split is not None:
                    break
            if split is not None:
                append(S,S_seen,split)
                continue
            if len(reps)>MAX_HYPOTHESIS_STATES:
                raise _Limit("recognizer state bound")
            rep_list=list(reps.values())
            ids={r[p]:i for i,p in enumerate(rep_list)}
            hyp={
                "initial":ids[r[()]],
                "accepting":[i for i,p in enumerate(rep_list) if r[p][0]],
                "transitions":[[ids[r_extended[p,a]] for a in range(width)] for p in rep_list],
            }
            disagreement, relation = _equivalence(t,hyp,W)
            if disagreement is not None:
                counterexamples.append([t.alphabet[a] for a in disagreement])
                new_prefixes=[disagreement[:i] for i in range(len(disagreement)+1)
                              if disagreement[:i] not in P_seen]
                if not new_prefixes:
                    raise RuntimeError("closed consistent table must agree on its prefixes")
                for p in new_prefixes:
                    append(P,P_seen,p)
                continue
            distinguishers=[]
            try:
                for i,j in combinations(range(len(rep_list)),2):
                    v,w=r[rep_list[i]],r[rep_list[j]]
                    W.take(len(S))
                    e=next(s for s,x,y in zip(S,v,w) if x!=y)
                    distinguishers.append([i,j,list(e)])
            except _Limit:
                # An exact equivalence proof does not require minimality.
                distinguishers=None
            cert={
                "schema":SCHEMA,"specification":key(spec),"machine":hyp,
                "relation":relation,"distinguishers":distinguishers,
            }
            audit=verify_recognizer(spec,cert,budget)
            if not audit["valid"]:
                return dict(status="open",reason=audit["reason"],audit=audit,
                            search_work=W.used,counterexamples=counterexamples)
            return dict(status="proved",certificate=cert,audit=audit,
                        search_work=W.used,counterexamples=counterexamples,
                        concepts=len(reps),queries=len(answers),
                        residuals=[
                            {"state":i,"representative":[t.alphabet[a] for a in p],
                             "observations":list(r[p])}
                            for i,p in enumerate(rep_list)
                        ],
                        distinguishing_experiments=[[t.alphabet[a] for a in w] for w in S])
    except _Limit as exc:
        return dict(status="open",reason=str(exc),search_work=W.used,
                    counterexamples=counterexamples)


def verify_recognizer(spec,cert,budget=30000):
    """Replay all-word equivalence, optionally minimality; no learner calls."""
    t=_teacher(spec); W=_Work(budget); width=len(t.alphabet)
    try:
        if (type(cert) is not dict or set(cert) !=
            {"schema","specification","machine","relation","distinguishers"}
            or cert["schema"]!=SCHEMA or cert["specification"]!=key(spec)):
            raise ValueError("certificate scope")
        init,step,accept=_machine(cert["machine"],width,MAX_HYPOTHESIS_STATES)
        n=len(step); rel=cert["relation"]
        if type(rel) is not list or not 1 <= len(rel) <= MAX_RELATION:
            raise ValueError("relation bound")
        pairs=set()
        for row in rel:
            W.take()
            if (type(row) is not list or len(row)!=2 or not t.state(row[0])
                    or not _index(row[1],n)):
                raise ValueError("typed relation pair")
            p,q=row
            if (tuple(p),q) in pairs:
                raise ValueError("duplicate pair")
            pairs.add((tuple(p),q))
        if (t.start,init) not in pairs:
            raise ValueError("initial pair omitted")
        for p,q in sorted(pairs):
            W.take(1+width)
            if t.output(p)!=(q in accept) or any(
                (t.step(p,a),step[q][a]) not in pairs for a in range(width)
            ):
                raise ValueError("inductive relation fails")
        distinct=cert["distinguishers"]
        minimal="open"
        if distinct is not None:
            if type(distinct) is not list or len(distinct)!=n*(n-1)//2:
                raise ValueError("distinguishing witness count")
            live={init}; todo=[init]
            while todo:
                q=todo.pop()
                W.take(width)
                for z in step[q]:
                    if z not in live:
                        live.add(z); todo.append(z)
            if len(live)!=n:
                raise ValueError("unreachable candidate state")
            seen=set()
            for entry in distinct:
                if type(entry) is not list or len(entry)!=3:
                    raise ValueError("distinguishing witness format")
                i,j,s=entry
                if (not _index(i,n) or not _index(j,n) or i>=j or (i,j) in seen
                        or not _word(s,width)):
                    raise ValueError("typed distinguishing suffix")
                seen.add((i,j))
                W.take(1+2*len(s))
                for a in s:
                    i,j=step[i][a],step[j][a]
                if (i in accept)==(j in accept):
                    raise ValueError("suffix does not distinguish")
            minimal="proved"
        return dict(valid=True,equivalence="proved",minimality=minimal,
                    reachable_relation_pairs=len(pairs),work=W.used)
    except _Limit:
        return dict(valid=False,equivalence="open",minimality="open",
                    reason="replay budget",work=W.used)
    except (TypeError,ValueError,KeyError):
        return dict(valid=False,equivalence="open",minimality="open",
                    reason="invalid scoped certificate",work=W.used)


def compile_recognizer(spec,cert,budget=30000):
    """Compile a verified left fold with no fixed word-length cap."""
    if not verify_recognizer(spec,cert,budget)["valid"]:
        raise ValueError("verified equivalence required")
    mapping={s:i for i,s in enumerate(spec["alphabet"])}
    initial,step,accept=_machine(cert["machine"],len(mapping),MAX_HYPOTHESIS_STATES)

    def run(word):
        q=initial
        for s in word:
            if type(s) is not str or s not in mapping:
                raise ValueError("word symbol outside the certified alphabet")
            q=step[q][mapping[s]]
        return q in accept

    return run
