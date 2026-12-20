"""Executable advisory research layer. No model calls or proof authority."""
import argparse, json, math, re, itertools, hashlib
from pathlib import Path
from fractions import Fraction
import discovery4 as d
import evolution as e

ROOT=Path(__file__).resolve().parents[1]
FAMILIES={
 'modular':('modular','residue','congruence','period','orbit','divisibility','repunit','concatenation','prime-cycle'),
 'valuation':('valuation','prime power','factorization','divisor','factorial truncation','multiplicative partition','sieve'),
 'algebraic':('polynomial','identity','interpolation','coefficient','generating function','formal series','recurrence','nim','spectral expansion'),
 'extremal':('extremal','minimum','maximum','bound','inequality','monotonic','asymptotic','leading digit'),
 'combinatorial':('counting','bijection','injection','graph','distance','cover','permutation','cycle action','configuration'),
 'constructive':('construction','witness','counterexample','finite enumeration','exhaustive','search','scaling'),
 'analytic':('analytic','integral','spectral','fourier','bessel','limit','character sum'),
 'reduction':('reduction','equivalence','descent','invariant','representation','transformation','classification'),
}
TRACKS=('deductive','structural','adversarial','analogical','generative')
DEFAULT={'family_weight':2,'domain_weight':1,'prior':4}
GRID=[dict(family_weight=f,domain_weight=g,prior=p) for f in (1,2,4) for g in (0,1,2) for p in (2,4,8)]
def need(ok,msg):
 if not ok: raise ValueError(msg)
def digest(x):return hashlib.sha256(json.dumps(x,sort_keys=True,separators=(',',':'),ensure_ascii=False).encode()).hexdigest()
def tags(text):
 s=' '+d.canonical(text)+' '
 return sorted(k for k,words in FAMILIES.items() if any(' '+d.canonical(w)+' ' in s for w in words))
def policy():
 p=json.loads((ROOT/'assets'/'adaptive-policy.json').read_text());need(p in GRID,'invalid policy');return p

def history():
 data=json.loads((ROOT/'assets'/'historical-experience.json').read_text());e.verify_records(data['experience']);e.verify_records(data['feedback']);return data

def estimate(records,domain,mechanism,p):
 need(p in GRID,'invalid policy'); t=set(tags(mechanism)); a=b=p['prior']/2; matches=0; costs=[]
 for r in records:
  if r['outcome'] not in ('reviewed_success','structural_failure'):continue
  common=t & set(tags(r['mechanism'])); exact=d.canonical(mechanism)==d.canonical(r['mechanism'])
  if not common and not exact:continue
  w=(2 if exact else 0)+p['family_weight']*len(common)+p['domain_weight']*(domain==r['domain']); matches+=1
  if r['outcome']=='reviewed_success':a+=w
  else:b+=w
  if r.get('tokens',0)>0:costs.append(r['tokens'])
 return {'mean':a/(a+b),'matches':matches,'families':sorted(t),'mean_tokens':sum(costs)/len(costs) if costs else None,'scope':'observational calibration only'}

def anamnesis(domain,mechanism,obstacle,records=None,limit=4):
 need(type(limit)is int and 1<=limit<=10,'bad limit'); records=history()['experience'] if records is None else e.verify_records(records); t=set(tags(mechanism+' '+obstacle)); q=d.words(obstacle)
 ranked=[]
 for r in records:
  match=t & set(tags(r['mechanism'])); overlap=len(q & d.words(r['hypotheses']+' '+r['mechanism']))
  if not match and not overlap:continue
  ranked.append((-(3*len(match)+min(overlap,5)+(r['domain']==domain)),r['id'],r,sorted(match)))
 return [{'case':r,'structural_overlap':m,'required':'recheck hypotheses, construct map and prove sufficient lift; failures only local'} for _,_,r,m in sorted(ranked)[:limit]]

def oracle(nodes,routes,established=()):
 base=d.telos(nodes,routes,established); critical=[]; proven=set(established)
 for n in base['remaining']:
  if n=='target':continue
  after=d.telos(nodes,routes,tuple(proven|{n}))
  critical.append({'obligation':n,'estimated_effort_removed':base['residual']-after['residual'],'remaining_if_proved':after['residual']})
 return dict(base,critical=sorted(critical,key=lambda x:(-x['estimated_effort_removed'],x['obligation'])),scope='counterfactual graph effort, not proof probability; all lifts need audit')

# Strategy annotations describe intended proof effects, never established facts.
CLOSURE_KINDS=('complete_proof','counterexample','close_obligation','sufficient_reduction','representation_change','necessary_filter','finite_pilot')
LOCAL_KINDS=('necessary_filter','finite_pilot')

def convergence_rank(proposals,order,context,graph=None):
 """Advisory closure-first ranking; legacy plans stay replayable. No proof authority."""
 if context is None:
  return {'ranking':list(order),'deferred':[],'status':'legacy: no convergence annotations','conditional_gain':{}}
 need(isinstance(context,dict) and context.get('target_scope') in ('finite','universal'),'target scope required')
 recent=context.get('recent',[])
 need(isinstance(recent,list) and len(recent)<=32 and all(isinstance(x,dict) and x.get('kind') in CLOSURE_KINDS and x.get('effect') in ('closed','reduced','none') for x in recent),'invalid reviewed convergence history')
 by={x['id']:x for x in proposals}; base=d.telos(**graph) if graph is not None else None
 priority={}; gains={}; deferred=[]; reasons={}
 pivot=context['target_scope']=='universal' and len(recent)>=2 and all(x['kind'] in LOCAL_KINDS and x['effect']=='none' for x in recent[-2:])
 for pos,k in enumerate(order):
  x=by[k]; c=x.get('convergence');need(isinstance(c,dict) and c.get('kind') in CLOSURE_KINDS and c.get('scope') in ('finite','universal','exact_witness') and d.nonempty(c.get('remaining')),'incomplete convergence annotation')
  kind=c['kind']; scope=c['scope']; goals=c.get('goals',[])
  need(isinstance(goals,list) and all(isinstance(n,str) and n for n in goals) and len(goals)==len(set(goals)),'invalid intended obligations')
  if kind=='complete_proof':need(scope=='universal' or context['target_scope']=='finite' and scope=='finite','finite evidence cannot be a universal proof')
  if kind=='counterexample':need(scope=='exact_witness','counterexample requires an exact witness target')
  if kind in ('close_obligation','sufficient_reduction'):need(bool(goals) and d.nonempty(c.get('bridge')),'explicit obligation and sufficient lift required')
  if kind=='representation_change':need(d.nonempty(c.get('bridge')),'representation change requires explicit lift')
  gain=0
  if base is not None:
   need(set(goals)<=set(graph['nodes']),'unknown intended obligation')
   if kind in ('complete_proof','counterexample','close_obligation'):
    trial=dict(graph,established=sorted(set(graph.get('established',[]))|set(goals)))
    gain=base['residual']-d.telos(**trial)['residual']
  gains[k]=gain
  if pivot and kind in LOCAL_KINDS:
   deferred.append(k);reasons[k]='two local refinements without reviewed closure; construct a sufficient lift or exact witness';continue
  tier={'complete_proof':0,'counterexample':0,'close_obligation':1,'sufficient_reduction':2,'representation_change':3,'necessary_filter':4,'finite_pilot':4}[kind]
  priority[k]=(tier,-gain,pos)
 return {'ranking':sorted(priority,key=priority.get),'deferred':deferred,'reasons':reasons,'pivot_required':pivot,'conditional_gain':gains,'status':'advisory: intended closure, not certified progress'}

def dialectica(proposals,remaining,blocked=(),records=(),domain='arithmetic',p=None,convergence=None,graph=None):
 need(all(x.get('track') in TRACKS for x in proposals),'assign each proposal a track'); p=p or policy(); base=d.agon(proposals,max(0,remaining-1),blocked); by={x['id']:x for x in proposals}; scores={i:estimate(records,domain,by[i]['mechanism'],p) for i in base['ranking']}; evidence={'hypothesis':0,'exact_pilot':1,'reviewed_lemma':2,'complete_candidate':3}
 order=sorted(base['ranking'],key=lambda i:(-evidence[by[i]['evidence']],by[i]['residual'],-scores[i]['mean'],by[i]['cost'],i)); decision=convergence_rank(proposals,order,convergence,graph);order=decision['ranking'];selected=[];used=set(); budget=max(0,remaining-1)
 for i in order:
  x=by[i]; sig=(x['track'],tuple(tags(x['mechanism'])) or (d.canonical(x['mechanism']),))
  if sig in used or x['cost']>budget:continue
  if len(selected)==3:break
  selected.append(i);used.add(sig);budget-=x['cost']
 return dict(base,ranking=order,selected=by[order[0]] if order else None,portfolio=selected,learning=scores,reserved_review=min(remaining,1),unallocated=budget,convergence=decision,scope='advisory; no proof, no checkpoint consumed')

def hephaestus(values,degree_cap=12):
 """Exact Newton interpolation from integer samples; extrapolation remains conjectural."""
 need(isinstance(values,list) and 2<=len(values)<=64 and all(type(x)is int and abs(x)<10**100 for x in values),'invalid samples');need(type(degree_cap)is int and 0<=degree_cap<=12,'invalid cap')
 row=list(values);coeff=[]
 while row:
  coeff.append(row[0]);row=[b-a for a,b in zip(row,row[1:])]
 degree=max((i for i,c in enumerate(coeff) if c),default=0)
 if degree>degree_cap:return {'status':'no candidate within cap'}
 return {'status':'interpolation candidate only','basis':'sum c[k]*binomial(n,k), n starts at zero','coefficients':coeff[:degree+1],'degree':degree,'next_prediction':sum(c*math.comb(len(values),k) for k,c in enumerate(coeff[:degree+1])),'required':'derive from original definition or symbolic identity; test outside samples'}

def identity(left,right):
 """Exact equality for supplied rational polynomial coefficient vectors; no expression eval."""
 def norm(v):
  need(isinstance(v,list) and 1<=len(v)<=128,'bad coefficient vector'); need(all(type(x)is int or isinstance(x,str) and len(x)<=128 and re.fullmatch(r'-?\d+(?:/\d+)?',x) for x in v),'rational coefficient required'); v=[Fraction(x) for x in v]
  while len(v)>1 and v[-1]==0:v.pop()
  return v
 a,b=norm(left),norm(right);return {'equal':a==b,'scope':'exact equality of supplied coefficient vectors only; justify translation'}

def hypernoesis(domain,obstacle,proposals,remaining,nodes,routes,established=(),blocked=(),records=(),memory=None,convergence=None):
 need(domain in d.MECHANISMS and d.nonempty(obstacle),'invalid frontier'); graph=oracle(nodes,routes,established); plan=dialectica(proposals,remaining,blocked,records,domain,convergence=convergence,graph=dict(nodes=nodes,routes=routes,established=established)); chosen=plan['selected'];return {'frontier':graph,'portfolio':plan,'recall':anamnesis(domain,chosen['mechanism'] if chosen else obstacle,obstacle,memory),'bridges':e.eureka(domain,obstacle),'scope':'advisory only; use original discovery4 plan/commit and AION'}

def loss(rows,p):
 out=[]; prev=[]
 for r in rows:
  if r['outcome'] in ('reviewed_success','structural_failure'):
   prob=estimate(prev,r['domain'],r['mechanism'],p)['mean'];out.append((r['mission'],(prob-(r['outcome']=='reviewed_success'))**2))
  prev.append(r)
 return out

def evaluate(training,validation,current=None,used=()):
 """Historical records may train; fresh, chronological, reviewed missions only validate."""
 current=current or policy();e.verify_records(training);e.verify_records(validation);need(current in GRID,'invalid policy');train=[r for r in training if r['outcome']!='inconclusive'];hold=[r for r in validation if r['outcome']!='inconclusive']; tr={r['mission'] for r in train};ho={r['mission'] for r in hold}; ids={r['id'] for r in hold}
 if tr&ho or ids&set(used):return {'status':'blocked: reused missions or holdout','applied':False}
 if len(train)<20 or len(tr)<4 or len(hold)<12 or len(ho)<4:return {'status':'insufficient fresh evidence','train':len(train),'holdout':len(hold),'holdout_missions':len(ho),'applied':False}
 def mean_by_mission(scores):
  groups={}
  for m,s in scores:groups.setdefault(m,[]).append(s)
  return sum(sum(v)/len(v) for v in groups.values())/len(groups)
 candidate=min(GRID,key=lambda p:(mean_by_mission(loss(train,p)),p['family_weight'],p['domain_weight'],p['prior']))
 def score(p):return mean_by_mission(loss(train+hold,p)[-len(hold):])
 old,new=score(current),score(candidate);return {'status':'eligible' if candidate!=current and old-new>0.01 else 'retain','current':current,'candidate':candidate,'old_brier':old,'new_brier':new,'holdout_ids':sorted(ids),'holdout_missions':sorted(ho),'applied':False,'scope':'mission-weighted observational prediction, not causal solving gain'}

def main():
 parser=argparse.ArgumentParser(); ops={k:globals()[k] for k in ('tags','history','estimate','anamnesis','oracle','dialectica','hephaestus','identity','hypernoesis','evaluate')};parser.add_argument('operation',choices=ops);parser.add_argument('input');a=parser.parse_args();print(json.dumps(ops[a.operation](**json.loads(Path(a.input).read_text())),ensure_ascii=False))
if __name__=='__main__':main()
