"""Feature-aware preregistered local exact controls; no host/API calls, no fitting."""
from __future__ import annotations
import argparse, copy, hashlib, itertools, json, random, subprocess, sys, time
from fractions import Fraction as Q
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
LOCK=ROOT/'benchmarks'/'architecture51_independent_lock.json'
LOCK_SHA='4d116834e741e7f645ee90e49a745af75f338d5d19bf5747873b8dd564621f0b'

def locked():
    raw=LOCK.read_bytes()
    if hashlib.sha256(raw).hexdigest()!=LOCK_SHA: raise ValueError('predeclared inputs changed')
    return json.loads(raw)

def mat(x):return [[Q(a) for a in row] for row in x]
def dot(x,y):return sum((a*b for a,b in zip(x,y,strict=True)),Q(0))
def mv(A,x):return [dot(row,x) for row in A]
def mm(A,B):return [[dot(row,c) for c in zip(*B)] for row in A]

def det(A):
    # Independent tiny oracle: alternating Leibniz sum rather than elimination.
    n=len(A)
    if n==0:return Q(1)
    return sum(((-1 if j%2 else 1)*A[0][j]*det([r[:j]+r[j+1:] for r in A[1:]]) for j in range(n)),Q(0))

def rank(A):
    if not A:return 0
    for k in range(min(len(A),len(A[0])),0,-1):
        for ii in itertools.combinations(range(len(A)),k):
            for jj in itertools.combinations(range(len(A[0])),k):
                if det([[A[i][j] for j in jj] for i in ii]):return k
    return 0

def truth(matrix,seed,observe,ann,dim):
    A=mat(matrix); x=list(map(Q,seed)); H=mat(observe); p=list(map(Q,ann)); n=len(x)
    orbit=[x]; rowsets=[H]
    for _ in range(max(n,20)):
        orbit.append(mv(A,orbit[-1]))
    for _ in range(n-1):rowsets.append(mm(rowsets[-1],A))
    assert p[-1]==1 and all(dot(p,col)==0 for col in zip(*orbit[:len(p)]))
    assert rank(orbit[:len(p)-1])==len(p)-1
    assert rank([r for rows in rowsets for r in rows])==dim
    return A,orbit,H

def oracle_case(r):
    return truth(r['matrix'],r['seed'],r['observe'],r['seed_annihilator'],r['quotient_dimension'])

def call(repo,command,payload):
    start=time.perf_counter_ns()
    p=subprocess.run([sys.executable,'-B','-m','frontier.harness','FRONTIER '+command,'-'],cwd=repo,input=json.dumps(payload),text=True,capture_output=True,timeout=45)
    elapsed=time.perf_counter_ns()-start
    if p.returncode:
        return {'status':'unsupported','detail':p.stderr.splitlines()[-1][:200] if p.stderr else 'unsupported'},elapsed
    return json.loads(p.stdout),elapsed

def packets(r):
    return [{'kind':'linear_recurrence','matrix':r['matrix'],'seed':r['seed']},
            {'kind':'observable_quotient','matrix':r['matrix'],'initial':r['seed'],'observables':r['observe']}]

def matching_control(repo):
    p={'objects':{'S':{'type':'finite_carrier','states':['a','g','f']}},
       'relations':[{'on':'S','type':'weighted_arcs','arcs':[['a','a',2],['a','g',1],['a','f',1],['g','g',1],['f','f',1]]}],
       'target':{'type':'first_hit_sequence','on':'S','success':['g'],'failure':['f']}}
    out,ns=call(repo,'RESEARCH',{'forge':p,'budget':10000,'evaluation':True})
    # Exact closed form for each horizon: p_a(t)=1/2*(1-2^-t).
    a=out.get('result') or {}
    ok=out.get('status')=='verified' and a.get('coefficients')==['-1/2','3/2'] and a.get('initial',{}).get('a')==['0','1/4']
    return {'matching_old_interface':bool(ok),'wall_ns':ns,'logical_work':out.get('work')}

def exact_outputs(r):
    from frontier.forge import invent52 as inv,transport52 as tr
    A,orb,H=oracle_case(r); T=r['matrix']; x=r['seed']; O=r['observe']
    d=inv.discover(T,x,budget=10000); q=tr.discover_transport(T,x,O,budget=10000)
    c=d.get('certificate'); z=q.get('certificate')
    if not (c and z):return {'both_verified':False,'first_status':d.get('status'),'second_status':q.get('status')}
    indep_ann=[-Q(v) for v in c['coefficients']]+[Q(1)]==list(map(Q,r['seed_annihilator']))
    P=mat(z['P']);U=mat(z['U']);C=mat(z['C']);y=list(map(Q,z['y0']))
    indep_min=(rank(P)==len(P)==r['quotient_dimension'] and mm(U,P)==mm(P,A) and mm(C,P)==H and mv(P,orb[0])==y)
    horizons=0
    for n,v in enumerate(orb[:20]):
        if mv(H,v)==mv(C,y) and list(map(Q,inv.term(T,x,c,n)))==v:horizons+=1
        y=mv(U,y)
    bad=copy.deepcopy(c);bad['coefficients'][0]=str(Q(bad['coefficients'][0])+1)
    # Change the AST as well, so rejection must not rely on an outdated AST.
    bad['program']=inv.instruction(tuple(map(Q,bad['coefficients'])))
    falses=[not inv.verify(T,x,bad)]
    tamper=copy.deepcopy(z);tamper['U'][0][0]=str(Q(tamper['U'][0][0])+1)
    falses.append(not tr.verify_transport(T,x,O,tamper))
    changed=copy.deepcopy(T); changed[0][0]=str(Q(changed[0][0])+1)
    falses.extend([not inv.verify(changed,x,c),not tr.verify_transport(changed,x,O,z)])
    no_fuel=[inv.discover(T,x,budget=0),tr.discover_transport(T,x,O,budget=0)]
    return dict(both_verified=(indep_ann and indep_min and horizons==20 and all(falses)),
                annihilator_matches=indep_ann,quotient_matches=indep_min,quotient_dimension=len(P),
                source_dimension=len(T),iteration_checks=horizons,tamper_rejections=sum(falses),
                budget_declines=sum(z.get('certificate') is None and z.get('status')!='verified' for z in no_fuel),
                logical_discovery_work=[d['work'],q['work']])

def public_rows(repo,r):
    out=[]
    for p in packets(r):
        result,ns=call(repo,'RESEARCH',{'forge':p,'budget':10000,'evaluation':True})
        c=result.get('certificate'); state=result.get('status')
        ok=False
        if c:ok=call(repo,'VERIFY',{'forge':p,'certificate':c})[0].get('accepted') is True
        out.append(dict(kind=p['kind'],status=state,replayed=ok,logical_work=result.get('work'),wall_ns=ns))
    return out

def main():
    ap=argparse.ArgumentParser()
    ap.add_argument('--baseline',type=Path,required=True)
    ap.add_argument('--output',type=Path)
    args=ap.parse_args()
    if str(ROOT) not in sys.path:sys.path.insert(0,str(ROOT))
    s=locked();rows=[]
    for r in s['cases']:
        rows.append({'id':r['id'],'oracle':exact_outputs(r),'candidate':public_rows(ROOT,r),
                     'old_interface':public_rows(args.baseline,r)})
    summary={'lock_sha':LOCK_SHA,'baseline_commit':s['baseline'],'cases':rows,
             'legacy_matched_control':{'candidate':matching_control(ROOT),'baseline':matching_control(args.baseline)},
             'scientific_scope':'Five feature-aware finite linear cases. Old unsupported interface is not general mathematical failure. Three mathematical readings sharing a Q-linear representation are not three unrelated algebraic domains. No genuine per-host token or paired superiority claim.',
             'matched_host_runs':0,'host_tokens':None}
    j=json.dumps(summary,indent=2,sort_keys=True)+'\n'
    if args.output:args.output.write_text(j)
    else:print(j,end='')

if __name__=='__main__':main()
