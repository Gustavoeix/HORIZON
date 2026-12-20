"""Offline regression tests, using only temporary state."""
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import discovery4 as d
import aion
import hermes

passed=[]
def check(name, value):
    if not value:raise AssertionError(name)
    passed.append(name)
def rejects(name, f):
    try:f()
    except (ValueError,KeyError):passed.append(name)
    else:raise AssertionError(name)

def proposal(id, mech, method='algebra', evidence='exact_pilot', cost=1,residual=4):
    return dict(id=id,mechanism=mech,method=method,evidence=evidence,cost=cost,residual=residual,obligation='show no integer root',lift='any integer root supplies a modular root',pilot='check all residues modulo 3',falsifier='a zero residue')

def run():
    hints=d.noesis('arithmetic','integer roots',['valuation'])
    check('NOESIS distinct non-retired mechanisms',len(hints)==4 and not any(x['mechanism']=='valuation' for x in hints))
    route=dict(source_domain='integers',target_domain='residues',map='reduce modulo 3',hypotheses='integer roots',lift='every integer root reduces to a residue root',loss='many-to-one map',pilot='exhaust residues',relation='refutation')
    check('METAMORPHOSIS valid transformation',d.metamorphosis(route)['route']==route)
    rejects('METAMORPHOSIS equivalence requires reverse',lambda:d.metamorphosis(dict(route,relation='equivalence')))
    nodes={'target':1,'a':2,'b':2,'c':3,'shared':4}
    routes=[dict(goal='target',needs=['a','b'],lift='both suffice'),dict(goal='target',needs=['c','shared'],lift='alternative suffices'),dict(goal='a',needs=['shared'],lift='first lift'),dict(goal='b',needs=['shared'],lift='second lift')]
    check('TELOS alternative with shared dependencies',d.telos(nodes,routes)['residual']==8)
    check('TELOS established obligation',d.telos(nodes,routes,['shared'])['residual']==4)
    rejects('TELOS cycles rejected',lambda:d.telos({'target':1,'a':2},[dict(goal='target',needs=['a'],lift='x'),dict(goal='a',needs=['target'],lift='y')]))
    ps=[proposal('weak','modular obstruction',evidence='hypothesis'),proposal('strong','modular obstruction'),proposal('blocked','descent',method='descent'),proposal('expensive','factorization',cost=10)]
    check('AGON stronger duplicate wins',d.agon(ps,2,['descent'])['ranking']==['strong'])
    check('AGON no budget no selection',d.agon(ps,0)['selected'] is None)
    check('Hybrid exhaustive modular obstruction',d.hybrid(dict(kind='modular_roots',coefficients=[1,0,1],modulus=3))['integer_root_obstruction'])
    check('Hybrid rational RREF',d.hybrid(dict(kind='linear_system',matrix=[[1,2],[2,4]],rhs=[1,3]))['consistent'] is False)
    check('Hybrid positivity certificate',d.hybrid(dict(kind='positivity',coefficients=[1,-4,4,0],depth=1))['status']=='exact certificate')
    cas=d.hybrid(dict(kind='groebner',variables=1,polynomials=[[[1,[1]]],[[1,[1]],[-1,[0]]]]))
    check('Hybrid Groebner optional backend',cas['status']=='unavailable' or cas.get('unit_ideal') is True)
    sat=d.hybrid(dict(kind='sat',variables=1,clauses=[[1],[-1]]))
    check('Hybrid SAT optional backend',sat['status'] in ('unavailable','unsat'))
    smt=d.hybrid(dict(kind='smt_linear_integer',variables=1,constraints=[[[2],'=',1]]))
    check('Hybrid SMT optional backend',smt['status'] in ('unavailable','unsat'))
    with TemporaryDirectory() as td:
        root=Path(td);store=root/'memory.json';entry=dict(domain='arithmetic',mechanism='modular obstruction',hypotheses='integer polynomial',argument='x^2+1 modulo 3',outcome='reviewed_success',source='synthetic regression',review='local exact enumeration')
        first=d.remember(store,entry);d.remember(store,entry)
        check('MNEMOSYNE dedup and retrieval',d.recall(store,'arithmetic','modular obstruction')==[first])
        raw=json.loads(store.read_text());raw[0]['argument']='tampered';store.write_text(json.dumps(raw))
        rejects('MNEMOSYNE detects altered record',lambda:d.recall(store,'arithmetic','modular obstruction'))
        problem=dict(original='For all integers x, x^2+1 is nonzero.',obstacle='exclude integer roots',sufficient='exclude residue roots mod 3')
        packet=hermes.start(problem);case=root/'case.json';journal=root/'journal';journal.mkdir();aion.control(case,problem,packet=packet,checkpoints=2)
        req=dict(domain='arithmetic',proposals=[proposal('mod','modular obstruction')]);plan=d.plan_case(case,problem,req)
        check('Plan consumes no checkpoint',aion.load(case,problem)['data']['actions']==0)
        event=dict(parent=packet['sha256'],method='algebra',action='proof',argument='Every integer reduces to 0,1,2 modulo 3; x^2+1 is 1,2,2 respectively, never 0.',depends=[])
        rejects('Bridge rejects stale parent',lambda:d.commit(case,problem,req,dict(event,parent='stale'),journal))
        doc=d.commit(case,problem,req,event,journal);s=doc['data']
        check('Bridge commits exactly one checkpoint',s['actions']==1 and s['packet']['state']['phase']=='CANDIDATE')
        check('Original AION journal replays',aion.replay(packet,problem,journal,s['journal'])==s['packet'])
        check('No automatic proof certification',s['status']=='active' and s['packet']['state']['phase']=='CANDIDATE')
        # Review is still handled by the original gate, and respects cap.
        rev=dict(parent=s['packet']['sha256'],reviewer='sequential local test',fidelity='integer domain unchanged',attack='check every residue and no other cases',resolution='residues 0,1,2 exhaust integers',translation='ordinary integer congruence',gaps=[],dependencies={})
        doc=aion.run(case,problem,lambda b:dict(parent=b['parent'],action='review',review=rev),journal=journal,max_steps=1)
        check('Original review and hard cap preserved',doc['data']['actions']==2 and doc['data']['reason']=='checkpoint limit' and doc['data']['packet']['state']['phase']=='ASSISTED_REVIEW')
    with TemporaryDirectory() as td:
        root=Path(td);journal=root/'journal';journal.mkdir();case=root/'case.json'
        problem=dict(original='Test fixture: integers have an order.',obstacle='fixture',sufficient='fixture',assumptions=['A'*3000,'B'*3000])
        packet=hermes.start(problem);aion.control(case,problem,packet=packet,checkpoints=2,tokens=100)
        req=dict(domain='arithmetic',proposals=[proposal('mod','modular obstruction')]);plan=d.plan_case(case,problem,req)
        ev=dict(parent=packet['sha256'],method='algebra',action='necessary',argument='Fixture constraint',observed_tokens=7)
        before=case.read_bytes()
        rejects('large context exceeds old hardwired limit',lambda:hermes.context(packet,limit=3500))
        rejects('bridge explicit small limit fails closed',lambda:d.commit(case,problem,dict(req,context_limit=3500),ev,journal))
        check('failed context leaves case and journal unchanged',case.read_bytes()==before and not list(journal.iterdir()))
        for bad in (0,-1,True,'7000'):
            rejects('invalid context override rejected: '+repr(bad),lambda:d.plan_case(case,problem,dict(req,context_limit=bad)))
        brief=aion.bounded_context(packet)
        check('automatic context keeps original and assumptions',brief['original']==problem['original'] and brief['assumptions']==problem['assumptions'] and brief['frontier']==packet['state']['frontier'])
        check('automatic context stays within presentation ceiling',len(hermes.encode(brief))<=aion.AUTO_CONTEXT_LIMITS[-1])
        doc=d.commit(case,problem,req,ev,journal);s=doc['data']
        check('large context bridge commits once with original caps',s['actions']==1 and s['used']==7 and s['checkpoint_limit']==2 and s['tokens']==100 and s['limit']==25)
        check('large context journal replays unchanged',aion.replay(packet,problem,journal,s['journal'])==s['packet'])
        ev2=dict(ev,parent=s['packet']['sha256'],argument='Second fixture constraint',observed_tokens=5)
        doc=d.commit(case,problem,dict(req,context_limit=14000),ev2,journal);s=doc['data']
        check('explicit override preserves terminal cap and token accounting',s['actions']==2 and s['used']==12 and s['reason']=='checkpoint limit')
        rejects('context override cannot reopen terminal case',lambda:d.plan_case(case,problem,dict(req,context_limit=14000)))
        huge=dict(problem,assumptions=[str(j)+'A'*3800 for j in range(10)])
        hp=hermes.start(huge);hc=root/'huge.json';aion.control(hc,huge,packet=hp,checkpoints=1);before=hc.read_bytes()
        rejects('automatic ceiling fails closed',lambda:aion.run(hc,huge,lambda b:None))
        check('ceiling failure spends nothing',hc.read_bytes()==before)
        check('explicit larger context retains mandatory assumptions',aion.bounded_context(hp,limit=65536)['assumptions']==huge['assumptions'])
        broken=dict(hp,sha256='tampered')
        rejects('context retry does not mask integrity error',lambda:aion.bounded_context(broken))
    with TemporaryDirectory() as td:
        root=Path(td);case=root/'case.json';journal=root/'journal';journal.mkdir()
        problem=dict(original='For every integer x, x^2+1 is positive.',obstacle='prove positivity',sufficient='nonnegative square')
        packet=hermes.start(problem);aion.control(case,problem,packet=packet,checkpoints=3,tokens=100)
        f=dict(proposal('finite','bounded enumeration',evidence='reviewed_lemma'),track='adversarial',convergence=dict(kind='finite_pilot',scope='finite',goals=[],remaining='unbounded integers'))
        c=dict(proposal('proof','square positivity',method='direct',evidence='hypothesis'),track='deductive',convergence=dict(kind='complete_proof',scope='universal',goals=['target'],remaining='prove square is nonnegative'))
        req=dict(domain='arithmetic',proposals=[f,c],adaptive45={'state_dir':str(root/'adaptive')},convergence=dict(target_scope='universal',recent=[dict(kind='finite_pilot',effect='none'),dict(kind='necessary_filter',effect='none')]),graph=dict(nodes={'target':1},routes=[]))
        plan=d.plan_case(case,problem,req)
        check('convergence metadata reaches adaptive bridge',plan['selected']['id']=='proof' and plan['adaptive45']['convergence']['deferred']==['finite'])
        before=case.read_bytes();only=dict(req,proposals=[f]);event=dict(parent=packet['sha256'],method='algebra',action='necessary',argument='finite fixture',observed_tokens=4)
        rejects('deferred local-only plan does not commit',lambda:d.commit(case,problem,only,event,journal))
        check('deferred proposal spends no budget',case.read_bytes()==before and not list(journal.iterdir()))
        proof=dict(event,method='direct',action='proof',argument='An integer square is nonnegative; adding one yields a strictly positive integer.',depends=[])
        doc=d.commit(case,problem,req,proof,journal);s=doc['data']
        check('closure route uses original candidate gate',s['actions']==1 and s['used']==4 and s['packet']['state']['phase']=='CANDIDATE' and s['status']=='active')
        check('convergence bridge journal replays',aion.replay(packet,problem,journal,s['journal'])==s['packet'])
    return dict(passed=len(passed),tests=passed,optional_backends={'groebner':cas['status'],'sat':sat['status'],'smt':smt['status']},scope='offline regression, not a research performance benchmark')
if __name__=='__main__':print(json.dumps(run()))
