"""Convergence-oriented adaptive research and deep proof-route intelligence.
This layer uses only actual attributed reviews. Statistical scores and declared
proof-route costs are advisory. It never changes AION/HERMES, certifies an
unreviewed theorem, installs a new policy, or executes independent agents.
"""
from collections import defaultdict, Counter
from fractions import Fraction
from pathlib import Path
import argparse
import json
import evolution as E
import intelligence45 as I
import proofsearch as S

ROOT=Path(__file__).resolve().parents[1]
MAX_OPTIONS=256
MAX_PRODUCTS=100000
SCOPE='Counterfactual proof-route planning and observed reviewed effects only; no proof status or causal performance claim.'

def need(ok,msg):
    if not ok:raise ValueError(msg)

def text(x):return isinstance(x,str) and 0<len(x.strip())<=8000

def graph_parse(graph):
    S.keys(graph,('nodes','routes'),('established',));nodes=graph['nodes'];need(isinstance(nodes,dict) and 'target' in nodes and 1<=len(nodes)<=48,'proof graph node cap');need(all(text(k) and type(v) is int and 1<=v<=10000 for k,v in nodes.items()),'invalid node weights')
    routes=graph['routes'];need(isinstance(routes,list) and len(routes)<=128,'proof route cap');by={x:[] for x in nodes};est=set(graph.get('established',[]));need(est<=nodes.keys(),'unknown established node')
    for r in routes:
        S.keys(r,('goal','needs','lift'));g=r['goal'];xs=r['needs'];need(g in nodes and isinstance(xs,list) and xs and len(set(xs))==len(xs) and set(xs)<=nodes.keys() and text(r['lift']),'invalid proof route');by[g].append(tuple(sorted(xs)))
    seen=set();active=set();order=[]
    def visit(x):
        need(x not in active,'cyclic proof dependency')
        if x in seen:return
        active.add(x)
        for xs in by[x]:
            for y in xs:visit(y)
        active.remove(x);seen.add(x);order.append(x)
    for x in sorted(nodes):visit(x)
    return nodes,by,est,order

def deep_graph(graph,limit=12):
    """Enumerate nondominated AND/OR plans. Shared obligations counted once.
    The bounded antichain is exact when not truncated, otherwise an upper-bound
    portfolio of real routes (not a lower bound or proof completeness claim).
    An internal node's weight represents remaining synthesis effort.
    """
    S.integer(limit,1,32,'displayed plan cap');nodes,by,est,order=graph_parse(graph);truncated=False;work=0;cache={}
    def cost(s):return sum(nodes[x] for x in s)
    def key(s):return cost(s),tuple(sorted(s))
    def prune(rows):
        nonlocal truncated
        out=[]
        for r in sorted(set(rows),key=key):
            if any(a<=r for a in out):continue
            out.append(r)
            if len(out)>MAX_OPTIONS:
                truncated=True;out=out[:MAX_OPTIONS];break
        return out
    for x in order:
        if x in est:cache[x]=[frozenset()];continue
        if not by[x]:cache[x]=[frozenset([x])];continue
        allopts=[]
        for children in by[x]:
            opts=[frozenset([x])]
            for y in children:
                size=len(opts)*len(cache[y]);work+=size
                if work>MAX_PRODUCTS:
                    # Never invent a plan: choose the cheapest known child
                    # completion and keep every already included obligation.
                    truncated=True;opts=prune([a|cache[y][0] for a in opts]);continue
                opts=prune(a|b for a in opts for b in cache[y])
            allopts=prune(allopts+opts)
        cache[x]=allopts
    options=cache['target'];best=options[0];leaf={x for x in nodes if not by[x] and x not in est};plans=[dict(obligations=sorted(x),leaves=sorted(x&leaf),effort=cost(x)) for x in options[:limit]]
    frequency=Counter(n for p in options for n in p if n!='target');critical=[]
    for n in sorted(frequency):
        optimistic=min(cost(p-{n}) for p in options);gain=cost(best)-optimistic
        critical.append(dict(obligation=n,plans=frequency[n],estimated_gain=max(0,gain),weight=nodes[n],leaf=n in leaf))
    critical.sort(key=lambda r:(-r['estimated_gain'],-r['plans'],not r['leaf'],r['obligation']))
    return dict(plans=plans,remaining=sorted(best),residual=cost(best),critical=critical[:32],common=sorted(set.intersection(*(set(x) for x in options))),truncated=truncated,retained_options=len(options),products_examined_or_bounded=work,scope=SCOPE)

def state_dir(path):
    p=Path(path).resolve();need(not p.is_relative_to(ROOT),'state directory outside plugin required');return p

def reviewed(path):
    """Join MAIEUTICA feedback to the underlying attributed real trial, never
    infer closure from reviewed_success, numerical progress, or test outcomes.
    Keep closed mission order, leave unfinished missions out of training.
    """
    p=state_dir(path);trials=E.verify_records(E.read(p/'prospective.json',[]));prompts=E.verify_records(E.read(p/'prompt-memory.json',[]));state=E.read(p/'evolution45.json',{'closed':[]});closed=state.get('closed',[]);need(isinstance(closed,list) and len(closed)==len(set(closed)) and all(text(x) for x in closed),'invalid closed mission list')
    by={r['id']:r for r in trials};rows=[];seen=set()
    for r in prompts:
        t=by.get(r.get('feedback_id'));need(t is not None,'unmatched prompt feedback');need(r['mission']==t['mission'] and r['domain']==t['domain'],'feedback attribution mismatch');need(r['kind'] in I.CLOSURE_KINDS and r['track'] in I.TRACKS and r['effect'] in ('closed','reduced','none'),'invalid reviewed effect');need(r['effect']=='none' or t['outcome']=='reviewed_success' and r['kind'] not in I.LOCAL_KINDS,'closure labels inconsistent');need(t['id'] not in seen,'duplicate prompt trial');seen.add(t['id'])
        rows.append(dict(id=r['id'],trial=t['id'],mission=t['mission'],domain=t['domain'],kind=r['kind'],track=r['track'],effect=r['effect'],mechanism=t['mechanism'],families=I.tags(t['mechanism']),cost=t['cost'],tokens=t['tokens'],obstacle=t['obstacle']))
    return rows,closed

def group_score(rows,domain,proposal,exclude=None):
    """Mission-balanced shrinkage, separating actual closure and reduction.
    Returns observed descriptive rates, not a probability of solving a problem.
    Each mission contributes at most one unit to the posterior pseudo-count.
    """
    kinds=proposal['convergence']['kind'];track=proposal['track'];family=set(I.tags(proposal['mechanism']));groups=defaultdict(list)
    for r in rows:
        if r['mission']==exclude:continue
        overlap=family&set(r['families']);same_kind=r['kind']==kinds;exact=r['mechanism'].casefold()==proposal['mechanism'].casefold()
        if not (overlap or exact or same_kind and r['track']==track):continue
        w=1+2*bool(overlap)+3*exact+2*same_kind+(r['domain']==domain)+(r['track']==track);groups[r['mission']].append((w,r))
    close=Fraction(1);reduce=Fraction(1);total=Fraction(4);tokens=[];costs=[]
    for group in groups.values():
        den=sum(w for w,_ in group);close+=Fraction(sum(w for w,r in group if r['effect']=='closed'),den);reduce+=Fraction(sum(w for w,r in group if r['effect']=='reduced'),den);total+=1
        for _,r in group:
            costs.append(r['cost'])
            if r['tokens']>0:tokens.append(r['tokens'])
    return dict(closure_score=float(close/total),reduction_score=float(reduce/total),combined_score=float((close+reduce/2)/total),missions=len(groups),trials=sum(len(x) for x in groups.values()),mean_checkpoint_cost=sum(costs)/len(costs) if costs else None,mean_observed_tokens=sum(tokens)/len(tokens) if tokens else None,scope='descriptive mission-balanced shrinkage; no causal or universal solve probability')

def calibration(path):
    """Chronological leave-future-missions-out evaluation; no deployment gate
    changes. Report insufficient data rather than fitting synthetic success.
    """
    rows,closed=reviewed(path);hist=[];losses=[];base=[];summary=[]
    for mission in closed:
        group=[r for r in rows if r['mission']==mission]
        if not group:continue
        if hist:
            a=[];z=[]
            for r in group:
                p=dict(convergence={'kind':r['kind']},track=r['track'],mechanism=r['mechanism']);pred=group_score(hist,r['domain'],p)['closure_score'];y=int(r['effect']=='closed');a.append((pred-y)**2);z.append((.25-y)**2)
            losses.append(sum(a)/len(a));base.append(sum(z)/len(z));summary.append(dict(mission=mission,trials=len(group),brier=losses[-1],constant_prior_brier=base[-1]))
        hist+=group
    return dict(closed_missions=len({r['mission'] for r in hist}),reviewed_trials=len(hist),held_out_missions=len(losses),mission_balanced_brier=sum(losses)/len(losses) if losses else None,constant_prior_brier=sum(base)/len(base) if base else None,details=summary,status='descriptive evaluation; no policy deployment' if len(losses)>=4 else 'insufficient closed missions for calibration',scope=SCOPE)

def diagnose(rows,mission,focus=None):
    current=[r for r in rows if r['mission']==mission];recent=current[-6:];trailing=0
    for r in reversed(current):
        if r['effect']!='none':break
        trailing+=1
    local=Counter(f for r in recent if r['effect']=='none' for f in r['families']); repeated=sorted(f for f,n in local.items() if n>=2)
    return dict(trailing_without_sufficient_effect=trailing,closed=sum(r['effect']=='closed' for r in current),reduced=sum(r['effect']=='reduced' for r in current),local_only=sum(r['effect']=='none' for r in current),repeated_families=repeated,trigger='change sufficient route; review current graph and falsifier before another local pilot' if trailing>=2 else 'retain productive sufficient route; target the highest-impact unresolved dependency',focus=focus)

def refine_ranking(request,plan):
    """Use new closure-oriented statistics only as a guarded tie-breaker.
    No change to admissible route set, review reserve, established nodes, or
    old policy gate. Never promote a weaker proof/evidence tier.
    """
    cfg=request['research491'];mc=request['maieutica'];sd=cfg.get('state_dir',mc['state_dir']);mission=cfg.get('mission',mc['mission']);need(state_dir(sd)==state_dir(mc['state_dir']) and mission==mc['mission'],'mission/state mismatch')
    report=calibration(sd);original=list(plan['ranking']);by={p['id']:p for p in request['proposals']};rows,closed=reviewed(sd);training=[r for r in rows if r['mission'] in closed and r['mission']!=mission]
    scores={x:group_score(training,request['domain'],by[x],mission) for x in original}
    gate=(report['held_out_missions']>=4 and report['reviewed_trials']>=20 and report['constant_prior_brier']-report['mission_balanced_brier']>.01)
    if not gate:return dict(ranking=original,changed=False,status='insufficient or non-improving chronological validation; retain original ranking',calibration=report,scores=scores)
    gain=plan.get('adaptive45',{}).get('convergence',{}).get('conditional_gain',{})
    def tier(x):
        p=by[x];return (p['convergence']['kind'],p['convergence']['scope'],gain.get(x,0),p['evidence'],p['residual'],p['cost'])
    # Preserve ordering of different tiers; only adjacent equivalent blocks
    # can be reordered, and all members need at least four observed missions.
    new=[];i=0
    while i<len(original):
        j=i+1
        while j<len(original) and tier(original[j])==tier(original[i]):j+=1
        group=original[i:j]
        if all(scores[x]['missions']>=4 for x in group):group=sorted(group,key=lambda x:(-scores[x]['combined_score'],original.index(x)))
        new+=group;i=j
    return dict(ranking=new,changed=new!=original,status='guarded equivalent-tier tie-break only; no policy deployment',calibration=report,scores=scores)

def intervention(request,plan):
    """MAIEUTICA 2: graph-aware next intervention, tied to actual reviewed
    effects and replayed evidence. Never overrides the selected proposal or
    grants a resource. No fabricated mathematical action or proof.
    """
    cfg=request['research491'];S.keys(cfg,(),('state_dir','mission','full_graph'));need(request.get('maieutica'),'MAIEUTICA required');mc=request['maieutica'];sd=cfg.get('state_dir',mc['state_dir']);mission=cfg.get('mission',mc['mission']);need(state_dir(sd)==state_dir(mc['state_dir']) and mission==mc['mission'],'mission/state mismatch')
    rows,closed=reviewed(sd);training=[r for r in rows if r['mission'] in closed and r['mission']!=mission];proposal=plan['selected'];graph=deep_graph(cfg.get('full_graph',request.get('graph'))) if cfg.get('full_graph',request.get('graph')) is not None else None;diagnostic=diagnose(rows,mission,plan['focus'])
    if proposal is None:return dict(graph=graph,diagnostic=diagnostic,status='no admissible proposal',scope=SCOPE)
    p=proposal['id'];evidence=[r for r in plan.get('research49_evidence',[]) if r['proposal_id']==p];frontiers=[r for r in plan.get('research49_frontiers',[]) if r['proposal_id']==p];open_routes=[dict(snapshot=r['snapshot_hash'],routes=r['routes'],accounting=r['accounting']) for r in frontiers];kind=proposal['convergence']['kind']
    if any(x['claim']=='refuted' for x in evidence):action='counterexample audit';instruction='Reconstruct the exact encoded witness in the original domain, or refute only the auxiliary hypothesis and change route.'
    elif any(x['claim']=='proved' for x in evidence):action='compose checked sublemma';instruction='Use the checked certificate in the highest-impact sufficient dependency; audit every assumption and explicitly prove the lift. Do not count a certificate twice.'
    elif any(v in ('open','pending') for r in open_routes for v in r['routes'].values()):action='resume exact search';instruction='Resume the same bounded portfolio, and target the unresolved dependency; do not reset search counters.'
    elif diagnostic['trailing_without_sufficient_effect']>=2:action='structural pivot';instruction='Avoid another necessary filter. Try a genuinely different sufficient lift, a minimal counterexample, or an explicit global invariant. Record the failed mechanism and discriminant.'
    elif kind=='counterexample':action='construct witness';instruction='Search for a legal original witness and prove the violation exactly; finite absence of witnesses proves nothing universal.'
    else:action='backward sufficient decomposition';instruction='Select a critical unresolved dependency, find a sufficient theorem or abstraction, prove its hypotheses and lifting implication, then attempt the actual typed solver where applicable.'
    scores={r['id']:group_score(training,request['domain'],r,mission) for r in request['proposals'] if r['id'] in plan['ranking']}
    return dict(action=action,instruction=instruction,graph=graph,diagnostic=diagnostic,matching_evidence=evidence,open_routes=open_routes,advisory_scores=scores,training_missions=len({r['mission'] for r in training}),selected=p,scope=SCOPE)

def portfolio(graph,options,work=600000,expansions=1000,actions=40,slice=50):
    """Build a bounded portfolio of concrete encodings from an AND/OR graph.
    Priority reflects marginal effort and shared dependencies; no claimed
    theorem is injected. Dependencies remain scheduling prerequisites only.
    """
    from research49 import config
    g=deep_graph(graph);nodes,_,est,_=graph_parse(graph);need(isinstance(options,list) and 1<=len(options)<=12,'option cap');critical={r['obligation']:r for r in g['critical']};routes=[]
    for x in options:
        S.keys(x,('id','obligation','engine','translation','lift','depends_on'));n=x['obligation'];need(n in nodes and n not in est,'unknown or already established obligation')
        c=critical.get(n,{});priority=4 if c.get('estimated_gain',0)>0 and c.get('leaf') else 3 if n in g['common'] else 2 if n in g['remaining'] else 1
        routes.append(dict(id=x['id'],engine=x['engine'],translation=x['translation'],lift=x['lift'],depends_on=x['depends_on'],priority=priority))
    p=dict(routes=routes,work=work,expansions=expansions,actions=actions,slice=slice);config(p);return dict(portfolio=p,analysis=g,obligations={r['id']:r['obligation'] for r in options},scope=SCOPE)

def main():
    ops={'graph':deep_graph,'calibration':calibration,'portfolio':portfolio};p=argparse.ArgumentParser();p.add_argument('operation',choices=ops);p.add_argument('input');a=p.parse_args();print(json.dumps(ops[a.operation](**json.loads(Path(a.input).read_text())),ensure_ascii=False))
if __name__=='__main__':main()
