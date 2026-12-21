"""Offline regression tests; fixtures never enter real memory."""
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import evolution as e
import discovery4 as d
import hermes
import aion

passed=[]
def check(name,ok):
    if not ok:raise AssertionError(name)
    passed.append(name)
def rejects(name,fn):
    try:fn()
    except (ValueError,KeyError,TypeError):passed.append(name)
    else:raise AssertionError(name)
def event(mission,frontier,mechanism='modular obstruction',outcome='reviewed_success'):
    return dict(mission=mission,frontier=frontier,domain='arithmetic',mechanism=mechanism,hypotheses='integer roots',source='synthetic test only',review='synthetic fixture',outcome=outcome,obstacle='integer root',cost=1,tokens=10,progress=20 if outcome=='reviewed_success' else 0,elapsed_ms=5)
def proposal(id,mechanism,cost=1,evidence='exact_pilot',residual=2):
    return dict(id=id,mechanism=mechanism,method='algebra',evidence=evidence,cost=cost,residual=residual,obligation='exclude integer roots',lift='integer roots survive reduction',pilot='check residues',falsifier='zero residue')
def run():
    seed=e.seed();check('seven attributed legacy cases intact',len(seed)==7)
    check('cross-domain memory recall',bool(e.recall(None,'algebra','Frobenius nimbers')))
    check('EUREKA maps require review',all('hypothesis' in x['status'] for x in e.eureka('arithmetic','root')))
    successes=[dict(event('new',str(j),mechanism='lemma '+str(j)),progress=0) for j in range(6)]
    check('qualitative successes with unmeasured coverage do not stagnate',e.diagnose(successes,'arithmetic','root')['issues']==[])
    failures=[event('new','failure '+str(j),'mechanism '+str(j),'structural_failure') for j in range(3)]
    check('real trailing failures still trigger stagnation',e.diagnose(successes+failures,'arithmetic','root')['literature_trigger'])
    check('success breaks trailing stagnation streak',e.diagnose(failures+successes[:1],'arithmetic','root')['issues']==[])
    inconclusive=[event('new','inconclusive '+str(j),'try '+str(j),'inconclusive') for j in range(3)]
    check('inconclusive trials are not reviewed progress',e.diagnose(inconclusive,'arithmetic','root')['literature_trigger'])
    with TemporaryDirectory() as td:
        p=Path(td);fb=p/'feedback.json';pol=p/'policy.json';mem=p/'memory.json'
        check('seed import',e.import_memory(mem,seed)['entries']==7)
        check('seed deduplication',e.import_memory(mem,seed)['entries']==7)
        r=e.feedback(fb,event('m1','a'));e.feedback(fb,event('m1','a'))
        check('feedback deduplication',len(e.read(fb,[]))==1)
        rejects('conflicting trial refused',lambda:e.feedback(fb,event('m1','a',outcome='structural_failure')))
        rejects('failure cannot claim progress',lambda:e.feedback(fb,dict(event('m1','b',outcome='structural_failure'),progress=10)))
        check('contextual estimate learns from feedback',e.estimate([r],'arithmetic','integer root','modular obstruction')['mean']>.5)
        for i in range(3):e.feedback(fb,event('m2',str(i),'descent','structural_failure'))
        records=e.read(fb,[])
        diag=e.diagnose(records,'arithmetic','integer root')
        check('METANOIA detects repeated failure and stagnation',diag['retired_suggestions']==['descent'] and diag['literature_trigger'])
        check('cold start policy retained',e.evolve(fb,pol)['applied'] is False)
        ps=[proposal('a','descent'),proposal('b','modular obstruction')]
        check('learning ranks successful mechanism first',e.rank('arithmetic','integer root',ps,2,records=records)['selected']['id']=='b')
        check('blocked mechanism stays blocked',e.rank('arithmetic','integer root',ps,2,blocked=['modular obstruction'],records=records)['selected']['id']=='a')
        check('stronger evidence remains authoritative',e.rank('arithmetic','integer root',[proposal('a','descent',evidence='reviewed_lemma'),ps[1]],2,records=records)['selected']['id']=='a')
        check('review reserve never overspends',e.budget(ps,2)['review_reserve']==1 and len(e.budget(ps,2)['pilots'])==1)
        check('publication gate rejects gaps',not e.publication_gate({'gaps':['open']})['eligible_for_host_review'])
        good={k:True for k in ('statement_locked','all_lifts_reviewed','dependencies_disclosed','novelty_checked','source_verified')};good['gaps']=[]
        check('publication gate does not infer formal certification',e.publication_gate(good)['formal_status'].startswith('not inferred'))
        synthetic=p/'synthetic.json'
        for m in range(8):
            for j in range(6):
                e.feedback(synthetic,event(str(m),str(j),'new mechanism '+str(j+6*(m%4))))
        outcome=e.evolve(synthetic,pol)
        check('held-out comparison reports separate missions',outcome['train']==30 and outcome['holdout']==18)
        check('automatic deployment of validated policy on fixture',outcome['applied'] and bool(e.state(pol)['history']))
        check('used holdout cannot be reused',e.evolve(synthetic,pol)['status']=='holdout already tested; require fresh missions')
        check('rollback restores baseline',e.rollback(pol)==e.POLICY and bool(e.state(pol)['rollbacks']))
        problem=dict(original='For all integers x, x^2+1 is nonzero.',obstacle='exclude integer roots',sufficient='exclude residue roots mod 3')
        case=p/'case.json';aion.control(case,problem,packet=hermes.start(problem),checkpoints=2)
        req=dict(domain='arithmetic',proposals=ps,learning={'feedback_path':str(fb),'policy_path':str(pol),'memory_path':str(mem)})
        plan=d.plan_case(case,problem,req)
        check('4.1 integrated plan uses real feedback store',plan['feedback_count']==4 and plan['selected']['id']=='b' and plan['recalled_ids'])
        check('4.1 planning consumes no checkpoint',aion.load(case,problem)['data']['actions']==0)
        raw=e.read(fb,[]);raw[0]['progress']=99;e.write(fb,raw)
        rejects('tampered feedback rejected',lambda:e.verify_records(e.read(fb,[])))
    return {'passed':len(passed),'tests':passed,'seed_records':len(seed),'scope':'offline synthetic regressions, not research performance evidence'}
if __name__=='__main__':print(json.dumps(run()))
