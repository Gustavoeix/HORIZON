"""LOGOS: bounded exact symbolic deduction with replayable certificates.

This is a mathematical computation layer, NOT an authority to certify a HERMES
mission. The host must prove that the encoded statement is the correct lemma
and that its lifting implication is sufficient for the original conjecture.
No expression evaluation, external model/API, network, or dynamic code loading.

Polynomial input: [[coefficient, [exponents...]], ...]. Empty list is zero.
Coefficients: JSON integer or exact rational string. All inequalities are affine
or explicitly unrestricted quadratic forms. All arithmetic uses Fraction.
"""
from __future__ import annotations

import argparse
from dataclasses import dataclass
from fractions import Fraction as Q
import hashlib
import heapq
import itertools
import json
import math
from pathlib import Path
import re
import sys
from typing import Iterable


class Exhausted(Exception):
    """A resource bound was reached, not a mathematical negative result."""


def require(condition, reason):
    if not condition:
        raise ValueError(reason)


MAX_WORK = 600_000
MAX_VARS = 8
MAX_AUX = 20
MAX_INPUT_TERMS = 128
MAX_INPUT_DEGREE = 16
MAX_TERMS = 4096
MAX_DEGREE = 96
MAX_BITS = 4096
MAX_INPUT_BYTES = 240_000
MAX_CERT_BYTES = 1_500_000
MAX_BASIS = 96
MAX_ROWS = 1600
MODULI = (2, 3, 5, 7, 11, 13, 16, 25, 27, 32, 49)
SCOPE = ('Exact result for the encoded mathematical statement only. '
         'The host must audit translation, hypotheses and sufficient lift. '
         'Not a HERMES proof-status transition.')


def json_bytes(value):
    return json.dumps(value, sort_keys=True, ensure_ascii=True, separators=(',', ':')).encode()


def digest(value):
    return hashlib.sha256(json_bytes(value)).hexdigest()


def q(value):
    require(type(value) is int or (isinstance(value, str) and len(value) <= 2 * 1240 + 2
            and re.fullmatch(r'-?\d+(?:/[1-9]\d*)?', value)), 'exact rational required')
    if type(value) is int:
        require(value.bit_length() <= MAX_BITS, 'coefficient too large')
    v = Q(value)
    require(v.numerator.bit_length() <= MAX_BITS and v.denominator.bit_length() <= MAX_BITS,
            'coefficient too large')
    return v


def qstr(v):
    return str(v)


@dataclass
class Budget:
    maximum: int
    used: int = 0

    def charge(self, n=1):
        if self.used + n > self.maximum:
            raise Exhausted('arithmetic work cap')
        self.used += n

    def coefficient(self, v):
        if v.numerator.bit_length() > MAX_BITS or v.denominator.bit_length() > MAX_BITS:
            raise Exhausted('intermediate coefficient cap')
        return v

    def report(self):
        return {'work_units': self.used, 'cap': self.maximum,
                'units': 'charged exact operations, not model tokens or checkpoints'}


class Ring:
    """Sparse polynomials over Q, graded lexicographic monomial order."""

    def __init__(self, n, budget):
        require(1 <= n <= MAX_AUX, 'invalid ring dimension')
        self.n = n
        self.budget = budget
        self.zero = (0,) * n

    def clean(self, p):
        self.budget.charge(len(p))
        if len(p) > MAX_TERMS:
            raise Exhausted('intermediate term cap')
        ans = {}
        for e, c in p.items():
            if c:
                if sum(e) > MAX_DEGREE:
                    raise Exhausted('intermediate degree cap')
                ans[e] = self.budget.coefficient(c)
        return ans

    def parse(self, rows, certificate=False):
        require(isinstance(rows, list) and len(rows) <= (MAX_TERMS if certificate else MAX_INPUT_TERMS),
                'bad polynomial term list')
        ans = {}
        for row in rows:
            require(isinstance(row, list) and len(row) == 2, 'term must be [coefficient, exponents]')
            c, e = row
            require(isinstance(e, list) and len(e) == self.n and all(type(v) is int and v >= 0 for v in e)
                    and sum(e) <= (MAX_DEGREE if certificate else MAX_INPUT_DEGREE), 'invalid exponents')
            e = tuple(e)
            ans[e] = ans.get(e, Q(0)) + q(c)
        return self.clean(ans)

    @staticmethod
    def order(e):
        return sum(e), e

    def leading(self, p):
        e = max(p, key=self.order)
        return e, p[e]

    def const(self, c):
        c = Q(c)
        return {self.zero: c} if c else {}

    def var(self, k):
        e = tuple(int(i == k) for i in range(self.n))
        return {e: Q(1)}

    def add(self, a, b, factor=Q(1)):
        self.budget.charge(len(a) + len(b))
        p = dict(a)
        for e, c in b.items():
            p[e] = p.get(e, Q(0)) + factor*c
        return self.clean(p)

    def monomial(self, a, e, c):
        self.budget.charge(len(a))
        if not c:
            return {}
        return self.clean({tuple(i+j for i, j in zip(e, f)): c*v for f, v in a.items()})

    def mul(self, a, b):
        self.budget.charge(len(a)*len(b))
        p = {}
        for e, c in a.items():
            for f, d in b.items():
                g = tuple(i+j for i, j in zip(e, f))
                if sum(g) > MAX_DEGREE:
                    raise Exhausted('product degree cap')
                p[g] = self.budget.coefficient(p.get(g, Q(0)) + c*d)
                if len(p) > 2*MAX_TERMS:
                    raise Exhausted('product term cap')
        return self.clean(p)

    def expand(self, p):
        return [[qstr(p[e]), list(e)] for e in sorted(p, key=self.order, reverse=True)]

    def lift(self, p):
        return {e+(0,)*(self.n-len(e)): c for e,c in p.items()}

    def eval(self, p, values):
        s = Q(0)
        for e,c in p.items():
            self.budget.charge(1+sum(e)+len(e))
            v = c
            for x,k in zip(values,e):
                v = self.budget.coefficient(v*x**k)
            s = self.budget.coefficient(s+v)
        return s


def divides(a,b):
    return all(x <= y for x,y in zip(a,b))


def quotient(a,b):
    return tuple(x-y for x,y in zip(a,b))


def vec_add(ring, a, b, factor=Q(1)):
    """Sparse vector of polynomials indexed by ORIGINAL generator number."""
    ans = dict(a)
    for k, p in b.items():
        v = ring.add(ans.get(k, {}), p, factor)
        if v:
            ans[k] = v
        else:
            ans.pop(k, None)
    return ans


def vec_monomial(ring, a, e, c):
    return {k: ring.monomial(p,e,c) for k,p in a.items() if p and c}


@dataclass
class BasisRow:
    polynomial: dict
    combination: dict
    leading: tuple
    serial: int


class IdealSearch:
    """Proof-producing Buchberger search.

    Every basis row stores a representation in terms of original generators.
    Reductions preserve this representation. A successful result is an identity
    target = sum(multiplier_i * generator_i), not a trusted solver verdict.
    """

    def __init__(self, ring, generators):
        self.ring = ring
        self.generators = generators
        self.basis = []
        self.queue = []
        self.pairs = 0
        self.skipped_coprime = 0
        self.reductions = 0

    def divide(self, polynomial):
        r = self.ring
        p, rem, used = dict(polynomial), {}, {}
        # More specific divisors first tends to keep proof multipliers compact.
        ordered = sorted(self.basis, key=lambda row:(-sum(row.leading), row.serial))
        while p:
            r.budget.charge(1+len(ordered))
            e,c = r.leading(p)
            row = next((x for x in ordered if divides(x.leading,e)), None)
            if row is None:
                rem[e] = c
                del p[e]
                continue
            m = quotient(e,row.leading)
            # All basis polynomials are monic.
            p = r.add(p,r.monomial(row.polynomial,m,c),Q(-1))
            used = vec_add(r,used,vec_monomial(r,row.combination,m,c))
            self.reductions += 1
        return r.clean(rem),used

    def insert(self, p, combination):
        r = self.ring
        rem, used = self.divide(p)
        if not rem:
            return None
        combo = vec_add(r,combination,used,Q(-1))
        e,c = r.leading(rem)
        rem = r.monomial(rem,r.zero,1/c)
        combo = vec_monomial(r,combo,r.zero,1/c)
        if len(self.basis) >= MAX_BASIS:
            raise Exhausted('basis size cap')
        i = len(self.basis)
        row = BasisRow(rem,combo,e,i)
        for j,b in enumerate(self.basis):
            lcm = tuple(max(x,y) for x,y in zip(e,b.leading))
            # Buchberger's product criterion: coprime leading monomials.
            if all(min(x,y)==0 for x,y in zip(e,b.leading)):
                self.skipped_coprime += 1
                continue
            heapq.heappush(self.queue,(sum(lcm),lcm,j,i))
        self.basis.append(row)
        return row

    def solve(self, target):
        r = self.ring
        if not target:
            return {}
        for i,g in enumerate(self.generators):
            if g:
                self.insert(g,{i:r.const(1)})
            rem,comb = self.divide(target)
            if not rem:
                return comb
        while self.queue:
            r.budget.charge()
            _,lcm,i,j = heapq.heappop(self.queue)
            a,b = self.basis[i],self.basis[j]
            u,v = quotient(lcm,a.leading),quotient(lcm,b.leading)
            s = r.add(r.monomial(a.polynomial,u,Q(1)),r.monomial(b.polynomial,v,Q(1)),Q(-1))
            comb = vec_add(r,vec_monomial(r,a.combination,u,Q(1)),vec_monomial(r,b.combination,v,Q(1)),Q(-1))
            self.pairs += 1
            row = self.insert(s,comb)
            if row is not None:
                rem,rep = self.divide(target)
                if not rem:
                    return rep
        return None

    def metrics(self):
        return {'basis_rows':len(self.basis),'critical_pairs':self.pairs,
                'coprime_pairs_skipped':self.skipped_coprime,'reductions':self.reductions,
                **self.ring.budget.report()}


def variable_names(task):
    v=task.get('variables')
    require(isinstance(v,list) and 1<=len(v)<=MAX_VARS and len(v)==len(set(v))
            and all(isinstance(x,str) and re.fullmatch(r'[A-Za-z][A-Za-z0-9_]{0,31}',x) for x in v),
            'unique variable names required')
    return v


def check_keys(task, allowed, mandatory):
    require(isinstance(task,dict) and set(task)<=set(allowed) and set(mandatory)<=set(task), 'unknown or missing task fields')


def read_algebra(task,budget):
    check_keys(task,('kind','variables','domain','equalities','nonzero','goal'),
               ('kind','variables','domain','equalities','goal'))
    names=variable_names(task)
    require(task['domain'] in ('Q','R','Z','C'),'unsupported algebra domain')
    r=Ring(len(names),budget)
    eq,ne=task['equalities'],task.get('nonzero',[])
    require(isinstance(eq,list) and isinstance(ne,list) and len(eq)+len(ne)<=12 and len(ne)<=6,'too many hypotheses')
    goal=task['goal'];require(isinstance(goal,dict) and goal.get('relation') in ('eq','neq','inconsistent'),'bad algebraic goal')
    relation=goal['relation']
    check_keys(goal,('relation',) if relation=='inconsistent' else ('relation','poly'),('relation',) if relation=='inconsistent' else ('relation','poly'))
    return r,[r.parse(p) for p in eq],[r.parse(p) for p in ne],relation,r.parse(goal['poly']) if relation!='inconsistent' else {}


def algebra_system(task,route,budget):
    """Rebuild the generators from the statement, not from untrusted certificate data.
    1 - t*h encodes h != 0 in a field. For integer points the extension t=1/h
    lives in Q, so an identity over Q still proves the integer implication.
    """
    base,eq,ne,relation,goal=read_algebra(task,budget)
    allowed={'eq':('membership','radical'),'neq':('nonzero',),'inconsistent':('inconsistent',)}[relation]
    require(route in allowed,'route not valid for the goal')
    if route=='radical':ne=ne+[goal]
    if route=='nonzero':eq=eq+[goal]
    r=Ring(base.n+len(ne),budget)
    generators=[r.lift(p) for p in eq]
    for i,p in enumerate(ne):
        generators.append(r.add(r.const(1),r.mul(r.var(base.n+i),r.lift(p)),Q(-1)))
    target=r.lift(goal) if route=='membership' else r.const(1)
    return r,generators,target


def encode_combination(r,comb):
    return [[i,r.expand(p)] for i,p in sorted(comb.items())]


def verify_ideal(task,cert,budget):
    check_keys(cert,('type','route','combination'),('type','route','combination'))
    r,generators,target=algebra_system(task,cert['route'],budget)
    rows=cert['combination'];require(isinstance(rows,list) and len(rows)<=len(generators),'bad ideal certificate')
    total={};seen=set()
    for row in rows:
        require(isinstance(row,list) and len(row)==2,'bad multiplier')
        i,p=row
        require(type(i) is int and 0<=i<len(generators) and i not in seen,'bad multiplier index')
        seen.add(i)
        total=r.add(total,r.mul(r.parse(p,certificate=True),generators[i]))
    return total==target


def algebra_witness(task,point,budget):
    r,eq,ne,relation,goal=read_algebra(task,budget)
    require(isinstance(point,list) and len(point)==r.n,'wrong witness dimension')
    xs=[q(x) for x in point]
    if task['domain']=='Z' and any(x.denominator!=1 for x in xs):return False
    if any(r.eval(p,xs)!=0 for p in eq) or any(r.eval(p,xs)==0 for p in ne):return False
    v=r.eval(goal,xs)
    return relation=='inconsistent' or (v!=0 if relation=='eq' else v==0)


def integer_polynomials(task,budget):
    r,eq,ne,relation,goal=read_algebra(task,budget)
    require(task['domain']=='Z','modular obstruction valid only for integer domain')
    if relation=='neq':eq=eq+[goal]
    # Nonzero hypotheses are NOT imposed modulo m: a nonzero integer can vanish mod m.
    out=[]
    for p in eq:
        den=math.lcm(*(v.denominator for v in p.values())) if p else 1
        if den.bit_length()>MAX_BITS:raise Exhausted('modular denominator cap')
        out.append({e:int(c*den) for e,c in p.items()})
    return r.n,out


def modular_residue_count(task,modulus,budget,stop_first=False):
    require(type(modulus) is int and modulus in MODULI,'unsupported modulus')
    n,polys=integer_polynomials(task,budget)
    if modulus**n>budget.maximum-budget.used:raise Exhausted('residue space cap')
    count=0;visited=0
    for xs in itertools.product(range(modulus),repeat=n):
        budget.charge();visited+=1
        admissible=True
        for p in polys:
            value=0
            for e,c in p.items():
                budget.charge(1+len(e))
                t=c%modulus
                for x,k in zip(xs,e):t=t*pow(x,k,modulus)%modulus
                value=(value+t)%modulus
            if value:
                admissible=False;break
        if admissible:
            count+=1
            if stop_first:return count,visited
    return count,visited


def verify_modular(task,cert,budget):
    check_keys(cert,('type','modulus','checked'),('type','modulus','checked'))
    n,_=integer_polynomials(task,budget)
    require(type(cert['checked']) is int and cert['checked']==cert['modulus']**n,'incorrect residue coverage')
    count,visited=modular_residue_count(task,cert['modulus'],budget)
    return count==0 and visited==cert['checked']


# Affine constraints a*x + b >= 0, > 0, or = 0. Exact Fourier-Motzkin.
# Each eliminated row retains a NONNEGATIVE combination of original rows.
# Strictness survives precisely if a positively weighted input row is strict.
@dataclass
class LinearRow:
    vector: tuple
    strict: bool
    weights: dict


def read_linear(task):
    check_keys(task,('kind','variables','constraints','goal'),('kind','variables','constraints','goal'))
    n=len(variable_names(task));cs=task['constraints'];g=task['goal']
    require(isinstance(cs,list) and len(cs)<=32,'too many linear constraints')
    def parse(row,allow_inconsistent=False):
        require(isinstance(row,dict),'bad linear row')
        rel=row.get('relation')
        if allow_inconsistent and rel=='inconsistent':
            check_keys(row,('relation',),('relation',));return rel,None
        check_keys(row,('relation','coefficients'),('relation','coefficients'))
        require(rel in ('ge','gt','eq') and isinstance(row['coefficients'],list) and len(row['coefficients'])==n+1,'bad affine constraint')
        return rel,tuple(q(x) for x in row['coefficients'])
    return n,[parse(x) for x in cs],parse(g,True)


def linear_branches(task):
    n,cs,(rel,g)=read_linear(task)
    rows=[]
    for op,v in cs:
        rows.append((v,op=='gt'))
        if op=='eq':rows.append((tuple(-x for x in v),False))
    if rel=='inconsistent':return {'inconsistent':rows}
    neg=tuple(-x for x in g)
    if rel=='ge':return {'negative':rows+[(neg,True)]}
    if rel=='gt':return {'nonpositive':rows+[(neg,False)]}
    return {'negative':rows+[(neg,True)],'positive':rows+[(g,True)]}


def contradiction(row):
    return not any(row.vector[:-1]) and (row.vector[-1]<0 or (row.vector[-1]==0 and row.strict))


def normalize_row(row,budget):
    first=next((abs(x) for x in row.vector if x),Q(1))
    budget.charge(len(row.vector)+len(row.weights))
    return LinearRow(tuple(budget.coefficient(x/first) for x in row.vector),row.strict,
                     {k:budget.coefficient(v/first) for k,v in row.weights.items() if v})


def combine_rows(a,b,j,budget):
    # a[j]>0, b[j]<0. Both multipliers positive.
    u,v=-b.vector[j],a.vector[j]
    budget.charge(len(a.vector)+len(a.weights)+len(b.weights))
    vec=tuple(budget.coefficient(u*x+v*y) for x,y in zip(a.vector,b.vector))
    weights={k:budget.coefficient(u*a.weights.get(k,Q(0))+v*b.weights.get(k,Q(0))) for k in a.weights.keys()|b.weights.keys()}
    return normalize_row(LinearRow(vec,a.strict or b.strict,weights),budget)


def compact_rows(rows,budget):
    seen={}
    for row in rows:
        budget.charge()
        if contradiction(row):return row,[]
        if not any(row.vector[:-1]):continue  # tautological constant
        key=row.vector
        if key not in seen or (row.strict and not seen[key].strict):seen[key]=row
        if len(seen)>MAX_ROWS:raise Exhausted('linear elimination row cap')
    return None,list(seen.values())


def affine_point(history, n, original, budget):
    """Reconstruct a rational feasible point in reverse elimination order.

    Unlike small-grid sampling, this can find a witness outside any fixed grid.
    The input rows are checked again before returning it.
    """
    xs=[Q(0)]*n
    for j,rows in reversed(history):
        lo=hi=None;lo_strict=hi_strict=False
        for row in rows:
            a=row.vector[j]
            if not a:continue
            budget.charge(n+1)
            v=budget.coefficient(-(row.vector[-1]+sum(row.vector[k]*xs[k] for k in range(n) if k!=j))/a)
            if a>0:
                if lo is None or v>lo:lo,lo_strict=v,row.strict
                elif v==lo:lo_strict |= row.strict
            else:
                if hi is None or v<hi:hi,hi_strict=v,row.strict
                elif v==hi:hi_strict |= row.strict
        if lo is None and hi is None:x=Q(0)
        elif lo is None:x=hi-1
        elif hi is None:x=lo+1
        elif lo<hi:x=(lo+hi)/2
        elif lo==hi and not (lo_strict or hi_strict):x=lo
        else:raise ValueError('inconsistent reconstructed linear bounds')
        xs[j]=budget.coefficient(x)
    for v,strict in original:
        budget.charge(n+1);value=budget.coefficient(v[-1]+sum(a*x for a,x in zip(v[:-1],xs)))
        require(value>0 if strict else value>=0,'reconstructed affine point failed exact replay')
    return xs


def eliminate(rows,n,budget):
    work=[normalize_row(LinearRow(v,s,{i:Q(1)}),budget) for i,(v,s) in enumerate(rows)]
    gone,work=compact_rows(work,budget)
    if gone:return gone,[],None
    todo=set(range(n));order=[];history=[]
    while todo:
        # Min-fill style ordering minimizes cross-product blow-up.
        def cost(j):
            pos=sum(row.vector[j]>0 for row in work)
            neg=sum(row.vector[j]<0 for row in work)
            return pos*neg,pos+neg,j
        budget.charge(len(todo)*len(work)*2)
        j=min(todo,key=cost);todo.remove(j);order.append(j);history.append((j,work))
        pos=[r for r in work if r.vector[j]>0];neg=[r for r in work if r.vector[j]<0];flat=[r for r in work if not r.vector[j]]
        # Discard one-sided constraints after elimination: existentially valid over R/Q.
        if len(pos)*len(neg)>MAX_ROWS*8:raise Exhausted('linear pair cap')
        new=[]
        for a in pos:
            for b in neg:
                row=combine_rows(a,b,j,budget)
                if contradiction(row):return row,order,None
                new.append(row)
        gone,work=compact_rows(itertools.chain(flat,new),budget)
        if gone:return gone,order,None
    return None,order,affine_point(history,n,rows,budget)


def verify_linear(task,cert,budget):
    check_keys(cert,('type','branches'),('type','branches'))
    branches=linear_branches(task)
    rows=cert['branches'];require(isinstance(rows,dict) and set(rows)==set(branches),'all complement branches required')
    for name,weights in rows.items():
        source=branches[name];n=len(task['variables'])+1;total=[Q(0)]*n;strict=False;seen=set()
        require(isinstance(weights,list) and len(weights)<=len(source),'bad linear multipliers')
        for pair in weights:
            require(isinstance(pair,list) and len(pair)==2,'bad linear multiplier')
            i,w=pair;w=q(w)
            require(type(i) is int and 0<=i<len(source) and i not in seen and w>=0,'nonnegative distinct multiplier required')
            seen.add(i);v,s=source[i]
            budget.charge(n)
            total=[budget.coefficient(x+w*y) for x,y in zip(total,v)]
            strict |= bool(w and s)
        if not contradiction(LinearRow(tuple(total),strict,{})):return False
    return True


def linear_witness(task,point,budget):
    n,cs,(rel,g)=read_linear(task)
    require(isinstance(point,list) and len(point)==n,'wrong affine witness dimension')
    xs=[q(x) for x in point]+[Q(1)]
    def holds(op,v):
        budget.charge(len(xs))
        value=sum(x*y for x,y in zip(xs,v))
        return {'ge':value>=0,'gt':value>0,'eq':value==0}[op]
    return all(holds(op,v) for op,v in cs) and (rel=='inconsistent' or not holds(rel,g))


# Global quadratic inequality over R: exact completing squares in augmented
# coordinates (x_1,...,x_n,1). No numerical eigensolver or PSD tolerance.
def quadratic_matrix(task,budget):
    check_keys(task,('kind','variables','poly'),('kind','variables','poly'))
    n=len(variable_names(task));r=Ring(n,budget);p=r.parse(task['poly'])
    require(all(sum(e)<=2 for e in p),'quadratic polynomial required')
    m=n+1;A=[[Q(0)]*m for _ in range(m)]
    for e,c in p.items():
        ids=[i for i,k in enumerate(e) for _ in range(k)]
        ids += [n]*(2-len(ids));i,j=ids
        if i==j:A[i][i]+=c
        else:A[i][j]+=c/2;A[j][i]+=c/2
    return r,p,A


def quadratic_search(task,budget):
    r,p,A=quadratic_matrix(task,budget)
    n=len(A);M=[row[:] for row in A];active=set(range(n));terms=[];direction=None
    while active:
        budget.charge(len(active)**2)
        negative=next((i for i in sorted(active) if M[i][i]<0),None)
        if negative is not None:
            direction=[Q(int(i==negative)) for i in range(n)];break
        pivot=next((i for i in sorted(active) if M[i][i]>0),None)
        if pivot is None:
            edge=next(((i,j) for i in sorted(active) for j in sorted(active) if M[i][j]),None)
            if edge is None:break
            i,j=edge;direction=[Q(0)]*n;direction[i]=1;direction[j]=Q(-1 if M[i][j]>0 else 1);break
        c=M[pivot][pivot];v=[budget.coefficient(M[pivot][j]/c) if j in active else Q(0) for j in range(n)]
        terms.append((pivot,c,v))
        for i in active:
            for j in active:M[i][j]=budget.coefficient(M[i][j]-c*v[i]*v[j])
        active.remove(pivot)
    if direction is None:
        return 'proved',{'type':'squares','terms':[[qstr(c),[qstr(x) for x in v]] for _,c,v in terms]}
    for pivot,_,v in reversed(terms):
        direction[pivot]=budget.coefficient(-sum(v[j]*direction[j] for j in range(n) if j!=pivot))
    # If last homogeneous coordinate is zero, choose an explicit rational
    # perturbation. D<0 and 0<eps<=1, eps(2|B|+|C|)<|D|/2 imply negativity.
    if not direction[-1]:
        budget.charge(n*n)
        D=budget.coefficient(sum(direction[i]*A[i][j]*direction[j] for i in range(n) for j in range(n)))
        B=budget.coefficient(sum(direction[i]*A[i][-1] for i in range(n)));C=A[-1][-1]
        require(D<0,'negative direction failed exact replay')
        direction[-1]=budget.coefficient(min(Q(1),(-D)/(4*abs(B)+2*abs(C)+1)))
    xs=[budget.coefficient(x/direction[-1]) for x in direction[:-1]]
    if r.eval(p,xs)<0:return 'refuted',{'type':'point','values':[qstr(x) for x in xs]}
    return 'unknown',None


def verify_squares(task,cert,budget):
    check_keys(cert,('type','terms'),('type','terms'))
    _,_,A=quadratic_matrix(task,budget);n=len(A)
    terms=cert['terms'];require(isinstance(terms,list) and len(terms)<=n,'bad square certificate')
    B=[[Q(0)]*n for _ in range(n)]
    for row in terms:
        require(isinstance(row,list) and len(row)==2,'bad square term')
        c,v=row;c=q(c);require(c>=0 and isinstance(v,list) and len(v)==n,'nonnegative square weight required')
        v=[q(x) for x in v];budget.charge(n*n)
        for i in range(n):
            for j in range(n):B[i][j]=budget.coefficient(B[i][j]+c*v[i]*v[j])
    return A==B


def quadratic_witness(task,point,budget):
    r,p,_=quadratic_matrix(task,budget)
    require(isinstance(point,list) and len(point)==r.n,'wrong quadratic witness dimension')
    return r.eval(p,[q(x) for x in point])<0


def verify(task,certificate,work=MAX_WORK):
    """Independent certificate replay: no Gröbner search, no branch selection.

    A bounded verifier may say false for a malformed or oversized certificate;
    that is never a verdict that the mathematical proposition is false.
    """
    try:
        require(type(work) is int and 1<=work<=MAX_WORK,'invalid verification work')
        require(isinstance(task,dict) and len(json_bytes(task))<=MAX_INPUT_BYTES,'task too large')
        require(isinstance(certificate,dict) and len(json_bytes(certificate))<=MAX_CERT_BYTES,'bad certificate size')
        check_keys(certificate,('statement','claim','evidence'),('statement','claim','evidence'))
        require(certificate['statement']==digest(task),'statement binding mismatch')
        claim,evidence=certificate['claim'],certificate['evidence']
        require(claim in ('proved','refuted') and isinstance(evidence,dict),'bad certificate claim')
        t=task['kind'];mode=evidence.get('type');budget=Budget(work)
        if claim=='refuted':
            check_keys(evidence,('type','values'),('type','values'))
            require(mode=='point','refutation requires exact point')
            verifier={'algebra':algebra_witness,'linear':linear_witness,'quadratic':quadratic_witness}[t]
            ok=verifier(task,evidence['values'],budget)
        elif t=='algebra' and mode=='ideal':ok=verify_ideal(task,evidence,budget)
        elif t=='algebra' and mode=='modular':ok=verify_modular(task,evidence,budget)
        elif t=='linear' and mode=='linear_combination':ok=verify_linear(task,evidence,budget)
        elif t=='quadratic' and mode=='squares':ok=verify_squares(task,evidence,budget)
        else:ok=False
        return {'valid':bool(ok),'work':budget.report(),'scope':SCOPE}
    except (ValueError,KeyError,TypeError,IndexError,OverflowError,ZeroDivisionError,Exhausted) as exc:
        return {'valid':False,'reason':str(exc),'scope':SCOPE}


def grid_witness(task,budget):
    n=len(variable_names(task));values=[Q(0),Q(1),Q(-1),Q(2),Q(-2)]
    if task.get('domain')!='Z':values += [Q(1,2),Q(-1,2),Q(3),Q(-3)]
    check=algebra_witness if task['kind']=='algebra' else linear_witness
    # Small exact witness search only; never infer truth from no witness.
    for xs in itertools.islice(itertools.product(values,repeat=n),5000):
        budget.charge()
        point=[qstr(x) for x in xs]
        if check(task,point,budget):return point
    return None


def search(task,work=180_000):
    """Autonomously execute a portfolio of exact algorithms on ONE typed lemma.
    No host-authored proof or pilot is required. Search is bounded and returns
    an explicit residual when it cannot decide. No output modifies a mission.
    """
    require(isinstance(task,dict) and len(json_bytes(task))<=MAX_INPUT_BYTES,'task too large')
    require(type(work) is int and 100<=work<=MAX_WORK,'invalid search work budget')
    kind=task.get('kind');require(kind in ('algebra','linear','quadratic'),'unsupported LOGOS task')
    # Validate the input before running branches; invalid syntax is not UNKNOWN.
    validation=Budget(MAX_WORK)
    if kind=='algebra':read_algebra(task,validation)
    elif kind=='linear':read_linear(task)
    else:quadratic_matrix(task,validation)
    attempts=[];left=work
    def attempt(name,allocation,fn):
        nonlocal left
        cap=min(left,max(1,allocation));b=Budget(cap)
        if left<=0:return None
        try:
            outcome,evidence,details=fn(b)
            attempts.append({'route':name,'outcome':outcome,'detail':details,'work':b.report()})
        except Exhausted as exc:
            outcome,evidence='unknown',None
            attempts.append({'route':name,'outcome':'resource_limit','detail':str(exc),'work':b.report()})
        left-=b.used
        if evidence is None:return None
        cert={'statement':digest(task),'claim':outcome,'evidence':evidence}
        replay=verify(task,cert)
        if not replay['valid']:
            attempts.append({'route':name,'outcome':'certificate_rejected','detail':replay})
            return None
        return {'status':outcome,'certificate':cert,'verification':replay,'attempts':attempts,
                'work':{'search_used':work-left,'search_cap':work},'scope':SCOPE}
    def witness_route(b):
        point=grid_witness(task,b)
        return ('refuted',{'type':'point','values':point},'exact rational point') if point is not None else ('unknown',None,'bounded grid exhausted; not evidence of proof')
    if kind=='algebra':
        rel=task['goal']['relation'];routes={'eq':['membership','radical'],'neq':['nonzero'],'inconsistent':['inconsistent']}[rel]
        # Cheap exact modular obstruction for integer hypotheses. A proof can be
        # obtained even when rational/complex ideal reasoning cannot decide.
        if task['domain']=='Z':
            def modular(b):
                tried=[]
                for modulus in MODULI:
                    try:count,visited=modular_residue_count(task,modulus,b,True)
                    except Exhausted:break
                    tried.append([modulus,count,visited])
                    if count==0:return 'proved',{'type':'modular','modulus':modulus,'checked':visited},tried
                return 'unknown',None,tried
            ans=attempt('finite_congruence_obstruction',max(100,work//5),modular)
            if ans:return ans
        for idx,route in enumerate(routes):
            def algebra(b,route=route):
                r,gs,target=algebra_system(task,route,b);engine=IdealSearch(r,gs);rep=engine.solve(target)
                return ('proved',{'type':'ideal','route':route,'combination':encode_combination(r,rep)},engine.metrics()) if rep is not None else ('unknown',None,engine.metrics())
            ans=attempt(route,max(1,left//(len(routes)-idx+1)),algebra)
            if ans:return ans
        ans=attempt('exact_witness_grid',left,witness_route)
        if ans:return ans
    elif kind=='linear':
        def linear(b):
            n=len(task['variables']);cert={};details={}
            for name,rows in linear_branches(task).items():
                conflict,order,point=eliminate(rows,n,b);details[name]={'elimination_order':order,'contradiction':conflict is not None}
                if conflict is None:return 'refuted',{'type':'point','values':[qstr(x) for x in point]},details
                cert[name]=[[i,qstr(v)] for i,v in sorted(conflict.weights.items()) if v]
            return 'proved',{'type':'linear_combination','branches':cert},details
        ans=attempt('fourier_motzkin',max(1,3*left//4),linear)
        if ans:return ans
        ans=attempt('exact_witness_grid',left,witness_route)
        if ans:return ans
    else:
        def quadratic(b):
            status,cert=quadratic_search(task,b);return status,cert,'exact rational symmetric elimination'
        ans=attempt('quadratic_squares_or_negative_direction',left,quadratic)
        if ans:return ans
    return {'status':'unknown','certificate':None,'attempts':attempts,
            'work':{'search_used':work-left,'search_cap':work},
            'residual':'No checked certificate was found within these representations and bounds. Change representation or derive a stronger lemma; do not treat this as a counterexample or proof.',
            'scope':SCOPE}


def review_evidence(records,parent,proposal_ids):
    """Bind checked sublemma certificates to the live frontier and proposal.

    This checks only the encoded mathematical claim. Translation and lifting
    text are supplied by the host and MUST still be audited. No automatic
    upgrades of declared evidence classes, proof statuses, or action budgets.
    """
    require(isinstance(records,list) and len(records)<=3,'at most three LOGOS sublemmas per plan')
    require(len(json_bytes(records))<=2_000_000,'LOGOS evidence packet too large')
    checked=[];seen=set()
    for row in records:
        check_keys(row,('parent','proposal_id','task','certificate','translation','lift'),
                   ('parent','proposal_id','task','certificate','translation','lift'))
        require(row['parent']==parent,'stale LOGOS certificate context')
        require(row['proposal_id'] in proposal_ids,'unknown LOGOS proposal')
        for field in ('translation','lift'):
            require(isinstance(row[field],str) and 0<len(row[field].strip())<=8000,'explicit LOGOS '+field+' required')
        result=verify(row['task'],row['certificate'])
        require(result['valid'],'LOGOS certificate did not replay: '+str(result.get('reason','invalid identity or witness')))
        key=(row['proposal_id'],digest(row['task']),digest(row['certificate']))
        require(key not in seen,'duplicate LOGOS certificate');seen.add(key)
        checked.append({'proposal_id':row['proposal_id'],'parent':parent,
                        'statement':key[1],'certificate_hash':key[2],
                        'claim':row['certificate']['claim'],'task':row['task'],
                        'translation':row['translation'],'lift':row['lift'],
                        'verification':result,
                        'status':'encoded claim checked; original translation and lift require host audit'})
    return checked


def main():
    parser=argparse.ArgumentParser();parser.add_argument('operation',choices=['search','verify']);parser.add_argument('input');args=parser.parse_args()
    path=Path(args.input)
    require(path.stat().st_size<=MAX_INPUT_BYTES+MAX_CERT_BYTES,'input file too large')
    data=json.loads(path.read_text());out=search(**data) if args.operation=='search' else verify(**data)
    print(json.dumps(out,ensure_ascii=False))


if __name__=='__main__':
    main()
