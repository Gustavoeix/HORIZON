"""ARITHMOS 4.1: reviewed feedback, contextual learning and bounded policy evolution.
No neural weights, arbitrary patch execution, proof authority or background scheduler.
Single-writer state files outside the immutable plugin package.
"""
import argparse
import json
import math
import os
import tempfile
from pathlib import Path
from collections import Counter
from fractions import Fraction
import discovery4 as d
import hermes

POLICY = {'prior_strength': 4, 'history_weight': 2, 'exploration': 1}
GRID = tuple(dict(prior_strength=p,history_weight=h,exploration=e) for p in (2,4,8) for h in (1,2,4) for e in (0,1))
OUTCOMES = {'reviewed_success':1, 'structural_failure':0, 'inconclusive':0}

def need(ok,msg):
    if not ok: raise ValueError(msg)

def read(path, default):
    p=Path(path)
    return json.loads(p.read_text(encoding='utf-8')) if p.exists() else default

def write(path,obj):
    p=Path(path); p.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.NamedTemporaryFile('w',encoding='utf-8',dir=p.parent,delete=False) as f:
        tmp=Path(f.name); json.dump(obj,f,ensure_ascii=False,indent=2); f.flush(); os.fsync(f.fileno())
    os.replace(tmp,p)

def text(v): return d.nonempty(v)

def verify_records(records):
    need(isinstance(records,list) and len(records)<=10000,'invalid record collection')
    seen=set()
    for r in records:
        need(isinstance(r,dict) and r.get('id')==hermes.digest({k:v for k,v in r.items() if k!='id'}),'record integrity failure')
        need(r['id'] not in seen,'duplicate record');seen.add(r['id'])
    return records

def seed():
    return verify_records(read(Path(__file__).resolve().parents[1]/'assets'/'experience-seed.json',[]))

def import_memory(path, records):
    old=verify_records(read(path,[])); seen={r['id'] for r in old}
    for r in verify_records(records):
        if r['id'] not in seen: old.append(r);seen.add(r['id'])
    verify_records(old);write(path,old);return {'entries':len(old),'scope':'attributed cases, not independent proof certification'}

def feedback(path,entry):
    fields=('mission','frontier','domain','mechanism','hypotheses','source','review','outcome','obstacle','cost','tokens','progress','elapsed_ms')
    need(set(entry)==set(fields),'feedback schema mismatch')
    need(all(text(entry[k]) for k in fields[:-4]),'missing attribution/context')
    need(entry['domain'] in d.MECHANISMS and entry['outcome'] in OUTCOMES,'invalid domain/outcome')
    need(all(type(entry[k]) is int and 0<=entry[k]<=10**9 for k in ('cost','tokens','progress','elapsed_ms')) and entry['cost']>0,'invalid metrics')
    need(entry['progress']<=100 and (entry['outcome']=='reviewed_success' or entry['progress']==0),'progress must be reviewed; failures cannot claim progress')
    records=verify_records(read(path,[])); r=dict(entry);r['id']=hermes.digest(r)
    if any(x['mission']==r['mission'] and x['frontier']==r['frontier'] and d.canonical(x['mechanism'])==d.canonical(r['mechanism']) for x in records):
        need(any(x['id']==r['id'] for x in records),'conflicting repeated trial; use unique frontier id');return r
    records.append(r);verify_records(records);write(path,records);return r

def policy_valid(p):
    need(p in GRID,'policy outside allowed parameter grid');return p

def estimate(records, domain, obstacle, mechanism, policy=None):
    p=policy_valid(policy or POLICY); q=d.words(obstacle); m=d.canonical(mechanism)
    a=b=Fraction(p['prior_strength'],2); count=0; expense=0; total_weight=0
    for r in records:
        if r.get('outcome') not in ('reviewed_success','structural_failure') or d.canonical(r['mechanism'])!=m:continue
        same=r['domain']==domain; overlap=len(q & d.words(r.get('obstacle',r.get('hypotheses',''))))
        w=1+(p['history_weight'] if same else 0)+min(overlap,3)
        count+=1; a+=w*OUTCOMES[r['outcome']]; b+=w*(1-OUTCOMES[r['outcome']]);expense+=w*r.get('tokens',0);total_weight+=w
    mean=a/(a+b)
    bonus=p['exploration']*.12/math.sqrt(1+count)
    return {'mean':float(mean),'score':float(mean)+bonus,'observations':count,'mean_tokens':expense/total_weight if total_weight else None}

def recall(memory,domain,obstacle,limit=5):
    q=d.words(obstacle); records=verify_records(read(memory,[])) if memory else seed()
    need(type(limit) is int and 1<=limit<=20,'invalid recall limit')
    return sorted(records,key=lambda r:(-(3*(r['domain']==domain)+len(q & d.words(r['mechanism']+' '+r['hypotheses']+' '+r['argument']))),r['outcome']!='reviewed_success',r['id']))[:limit]

BRIDGES={
'arithmetic':[('algebra','finite field or ring','reduce modulo a specified modulus','prove an integer witness must survive reduction'),('combinatorics','finite state orbit','encode residues and transitions','prove state coverage or periodicity lifts to the original sequence')],
'algebra':[('arithmetic','specialization','evaluate at admissible scalars','show specialization detects the target obstruction'),('combinatorics','coefficient extraction','encode coefficients as a generating function','justify coefficientwise equality and convergence if needed')],
'graphs':[('algebra','spectral representation','encode adjacency or Laplacian','prove the spectral inequality implies the original graph bound')],
'geometry':[('algebra','Gram matrix','encode inner products','verify realizability and rank constraints')],
'analysis':[('algebra','polynomial certificate','transform the inequality on a specified domain','prove sign preservation and control approximation error')],
'combinatorics':[('algebra','generating function','encode counted objects as coefficients','establish bijective or coefficientwise interpretation')],
}
def eureka(domain,obstacle):
    need(domain in BRIDGES and text(obstacle),'invalid insight request')
    return [dict(source_domain=domain,target_domain=t,mechanism=m,map=mp,lift=l,obstacle=obstacle,status='hypothesis; require explicit assumptions, loss and discriminating pilot') for t,m,mp,l in BRIDGES[domain]]

def has_reviewed_progress(record):
    # Legacy progress=0 may mean unmeasured coverage, not a failed lemma.
    return record.get('outcome') == 'reviewed_success'

def diagnose(records,domain,obstacle):
    recent=[r for r in records if r['domain']==domain][-6:]; issues=[]
    if len(recent)>=3 and not any(has_reviewed_progress(r) for r in recent[-3:]):issues.append('three consecutive trials without reviewed progress: change representation or attempt direct proof')
    repeats=Counter(d.canonical(r['mechanism']) for r in recent if r['outcome']=='structural_failure')
    if any(n>=2 for n in repeats.values()):issues.append('repeated structural failure: retire mechanism on this frontier')
    if len(recent)>=3 and sum(r['tokens'] for r in recent)>0 and not any(has_reviewed_progress(r) for r in recent):issues.append('token expenditure without reviewed progress: reduce pilots and focus on sufficient lift')
    return {'issues':issues,'retired_suggestions':[k for k,v in repeats.items() if v>=2],'literature_trigger':bool(issues),'insights':eureka(domain,obstacle) if issues else [],'scope':'diagnostic, not proof or automatic global ban'}

def rank(domain, obstacle, proposals, remaining, blocked=(), records=(), policy=None):
    base=d.agon(proposals,remaining,blocked); by={x['id']:x for x in proposals}; scores={}
    evidence={'hypothesis':0,'exact_pilot':1,'reviewed_lemma':2,'complete_candidate':3}
    for k in base['ranking']:scores[k]=estimate(records,domain,obstacle,by[k]['mechanism'],policy)
    # Learning is a tie-breaker within evidence and declared residual; cannot bypass gates.
    ordered=sorted(base['ranking'],key=lambda k:(-evidence[by[k]['evidence']],by[k]['residual'], -scores[k]['score'],by[k]['cost'],k))
    base.update(ranking=ordered,selected=by[ordered[0]] if ordered else None,learning=scores,status='advisory; reviewed feedback only')
    return base

def brier(records,policy):
    # Chronological prequential scoring, no look-ahead. Only labeled trials count.
    hist=[]; losses=[]
    for r in records:
        if r['outcome'] in ('reviewed_success','structural_failure'):
            y=OUTCOMES[r['outcome']]; p=estimate(hist,r['domain'],r['obstacle'],r['mechanism'],policy)['mean']; losses.append((p-y)**2)
        hist.append(r)
    return losses

def evaluate(records,current,used=()):
    usable=[r for r in records if r['outcome']!='inconclusive']; missions={r['mission'] for r in usable}
    # Separate chronological missions: train/calibrate on earlier missions, test once on later ones.
    # Split by first appearance; do not let the same mission enter both partitions.
    order=list(dict.fromkeys(r['mission'] for r in usable))
    if len(usable)<30 or len(missions)<6:return {'status':'insufficient real feedback','labeled':len(usable),'missions':len(missions)}
    cut=max(4, len(order)*2//3); train_ids=set(order[:cut]);train=[r for r in usable if r['mission'] in train_ids]; hold=[r for r in usable if r['mission'] not in train_ids]
    if len(hold)<8 or len(train)<20:return {'status':'insufficient holdout','labeled':len(usable)}
    if usable!=train+hold:return {'status':'interleaved missions; no chronological split'}
    if set(used)&{r['id'] for r in hold}:return {'status':'holdout already tested; require fresh missions'}
    # Fix exploration: logged outcomes cannot evaluate an alternative action policy counterfactually.
    choices=[p for p in GRID if p['exploration']==current['exploration']]
    def mean(xs):return sum(xs)/len(xs)
    candidate=min(choices,key=lambda p:(mean(brier(train,p)),p['prior_strength'],p['history_weight']))
    def held(p):return mean(brier(train+hold,p)[-len(hold):])
    old,new=held(current),held(candidate)
    return {'status':'candidate improves held-out calibration' if candidate!=current and new+0.01<old else 'retain current policy','candidate':candidate,'current_brier':old,'candidate_brier':new,'holdout':len(hold),'train':len(train),'holdout_ids':[r['id'] for r in hold],'scope':'observational calibration, not causal improvement or conjecture-solving benchmark'}

def state(path):
    s=read(path,{'policy':dict(POLICY),'history':[],'used_holdout':[]});policy_valid(s['policy']);return s

def evolve(feedback_path,policy_path,auto=True):
    records=verify_records(read(feedback_path,[]));s=state(policy_path);report=evaluate(records,s['policy'],s['used_holdout']);report['applied']=False
    if auto and 'holdout_ids' in report:
        s['used_holdout']+=report['holdout_ids']
        s.setdefault('evaluations',[]).append(dict(report))
        if report['status']=='candidate improves held-out calibration':
            s['history'].append({'before':s['policy'],'after':report['candidate'],'evidence':report});s['policy']=report['candidate'];report=dict(report,applied=True)
        write(policy_path,s)
    return report

def rollback(path):
    s=state(path);need(bool(s['history']),'nothing to roll back');last=s['history'].pop();s['policy']=last['before'];s.setdefault('rollbacks',[]).append(last);write(path,s);return s['policy']

def budget(proposals,remaining):
    need(type(remaining) is int and remaining>=0,'invalid remaining budget')
    # Reserve one checkpoint for review; suggest pilots only, no consumption.
    available=max(0,remaining-1); allocation=[]
    for p in proposals:
        if available==0:break
        need(type(p['cost']) is int and p['cost']>0,'invalid cost')
        if p['cost']<=available:allocation.append({'id':p['id'],'cap':p['cost']});available-=p['cost']
    return {'pilots':allocation,'review_reserve':min(1,remaining),'unallocated':available}

def publication_gate(review):
    fields=('statement_locked','all_lifts_reviewed','dependencies_disclosed','novelty_checked','source_verified')
    missing=[x for x in fields if review.get(x) is not True]
    if review.get('gaps')!=[]:missing.append('open or unspecified gaps')
    return {'eligible_for_host_review':not missing,'missing':missing,'formal_status':'not inferred; inspect actual formal receipt','scope':'checklist only; not proof or publication authorization'}

def main():
    p=argparse.ArgumentParser();p.add_argument('operation',choices=['seed','import_memory','feedback','recall','eureka','diagnose','rank','evolve','rollback','budget','publication_gate']);p.add_argument('input');a=p.parse_args();t=read(a.input,None);need(isinstance(t,dict),'JSON object required');ops={'seed':seed,'import_memory':import_memory,'feedback':feedback,'recall':recall,'eureka':eureka,'diagnose':diagnose,'rank':rank,'evolve':evolve,'rollback':rollback,'budget':budget,'publication_gate':publication_gate};print(json.dumps(ops[a.operation](**t),ensure_ascii=False))
if __name__=='__main__':main()
