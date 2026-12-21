"""Independent controls sealed before inspecting candidate results. Public CLI only.

Run from the release root: python -B benchmarks/open_inquiry_audit.py
Add --baseline PATH for genuine full-CLI, same-input release compatibility.
The tests use ordinary assert, so do not pass Python's -O flag.
"""
import argparse
from copy import deepcopy
from fractions import Fraction
from hashlib import sha256
from itertools import product
import json
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
LOCK = ROOT / 'benchmarks/open_inquiry_audit_lock.json'
DIGEST = '7501d5853fd445de235fde8fb9a354130e36f34077094f458da0405ae555fadd'


def cli(repo, cmd, **payload):
    args = [sys.executable, '-B','-m','frontier.harness','FRONTIER '+cmd,'-']
    run = subprocess.run(args,input=json.dumps(payload),text=True,capture_output=True,
                         cwd=repo,timeout=35,check=True)
    return json.loads(run.stdout)


def solve(repo, goal, budget=10000):
    return cli(repo,'RESEARCH',forge=goal,evaluation=True,budget=budget)


def verifies(repo, goal, cert):
    return cli(repo,'VERIFY',forge=goal,certificate=cert)


def obs(seed, weights):
    return dict(matrix=[[1,0],[0,2]],initial=list(seed),observables=[list(weights)])


def equal(a,b):
    return dict(kind='observable_comparison',left=a,right=b)


def cases():
    forward = [[[1,[1,0]],[2,[0,0]]],[[1,[0,1]],[4,[1,0]],[4,[0,0]]]]
    shear = dict(kind='polynomial_first_integrals',variables=['x','y'],degree=2,
                 maps={'leap':forward},separate={'initial':[0,0],'target':[0,1]})
    # (5,0) is fixed; from (5,1) the outputs are 5 and 5+3*2**n.
    p = equal(obs((5,0),(1,0)),obs((5,0),(1,3)))
    n = equal(obs((5,1),(1,0)),obs((5,1),(1,3)))
    return shear,p,n


def checked_math(repo):
    s,p,n=cases()
    good=solve(repo,s); c=good['certificate']; polys=c['receipt']['invariants']
    assert good['status']=='verified' and c['receipt']['claim']=='unreachable'
    # Independently force every reported nonconstant conserved polynomial
    # to be c*(y-x^2) + k, the entire degree-two solution space.
    # Comparing coefficients under the affine map yields b_xy=b_yy=b_x=0,
    # b_xx=-b_y. This also proves rejection of the changed reachable target.
    for poly in polys:
        co={}
        for k,v in poly:
            e=tuple(v);co[e]=co.get(e,0)+Fraction(k)
        assert all(not k or e in {(0,0),(0,1),(2,0)} for e,k in co.items())
        assert co.get((0,1),0) and co[(0,1)]==-co.get((2,0),0)
    small=solve(repo,s,budget=1)
    assert small['status']=='open' and small.get('certificate') is None
    changed=deepcopy(s);changed['separate']['target']=[2,4]
    assert solve(repo,changed)['status']=='open'
    assert verifies(repo,s,c)['accepted'] and not verifies(repo,changed,c)['accepted']
    pos=solve(repo,p); neg=solve(repo,n)
    assert pos['status']=='verified' and neg['status']=='refuted'
    assert verifies(repo,p,pos['certificate'])['polarity']=='proof'
    assert verifies(repo,n,neg['certificate'])['polarity']=='refutation'
    w=neg['certificate']['receipt']['witness']
    assert w['time']==0 and Fraction(w['difference'])==-3
    assert not verifies(repo,n,pos['certificate'])['accepted']
    canon=lambda r:{k:v for k,v in r.items() if k!='wall_seconds'}
    return [canon(r) for r in (good,small,pos,neg)]


def checked_inquiry(repo):
    _,p,n=cases()
    statement=json.loads(LOCK.read_text())['cases'][0]['statement']
    spec={'statement':statement, 'gaps':[{'id':'boundary','question':
          'Can an unseen boundary mode change two proposed transfer observations?'}]}
    base=cli(repo,'FORGE INQUIRY',spec=spec)
    def step(c,proposal):
        return cli(repo,'FORGE INQUIRY',spec=spec,checkpoint=c,proposal=proposal,budget=10000)
    cp=base['checkpoint']; assert base['feedback']['text_status']=='open'
    for name,prediction in [('mode_ignored','proof'),('mode_visible','refutation')]:
        # The shared necessary-condition proposal is supplied by this fixture;
        # it is NOT a formally justified link from cylinders to dynamics.
        a=dict(action='approach',id=name,gap='boundary',idea='Compare the hidden transfer mode',
               bridge='A proposed boundary encoding; no completeness proof.',
               discriminator='Do these two specified transfer summaries agree?',
               test=n,expect=prediction)
        row=step(cp,a); assert row['status']=='recorded_conjectural_approach',row
        cp=row['checkpoint']
    assert row['feedback']['next_tests'][0]['separates_pairs']==1
    row=step(cp,dict(action='test',route='mode_ignored'))
    f=row['feedback']; cp=row['checkpoint']
    assert row['status']=='checked_refutation' and f['text_status']=='open'
    assert f['routes']['mode_ignored']['status']=='blocked_on_declared_test'
    assert f['routes']['mode_visible']['status']=='condition_met'
    assert f['typed_goal_status']=='not_supplied'
    assert step(cp,dict(action='check_goal'))['status']=='rejected'
    assert step(cp,dict(action='test',route='mode_visible'))['status']=='reused_checked_test'
    verify=lambda s,c:cli(repo,'FORGE INQUIRY VERIFY',spec=s,checkpoint=c)
    assert verify(spec,cp)['feedback']==f
    assert not verify({**spec,'statement':statement+' With all weights equal.'},cp)['accepted']
    assert not verify({**spec,'goal':p},cp)['accepted']
    forged=deepcopy(cp); forged['events'][-1]['certificate']['receipt']['witness']['time']=1
    assert not verify(spec,forged)['accepted']
    # No changed result is smuggled back by a still syntactically valid journal.
    forged=deepcopy(cp)
    for event in forged['events']:
        if event.get('action')=='approach': event['test']=p
    assert not verify(spec,forged)['accepted']
    return dict(prose='open',typed_goal='not_supplied',rival_pairs=1,
                expected_true_route=f['routes']['mode_ignored']['status'],
                expected_false_route=f['routes']['mode_visible']['status'],
                rejects=['changed statement','changed native goal','changed discriminator source',
                         'wrong witness time','goal search without a formal goal'],
                shared_discriminator_was_reused=True,public_replay=True)


def run(repo,baseline=None):
    assert __debug__ and sha256(LOCK.read_bytes()).hexdigest()==DIGEST
    here=checked_math(repo)
    out=dict(lock_sha256=DIGEST,controls=['arbitrary cylinders (prose)', 'polynomial shear',
            'unseen mode in a recurrence'],inquiry=checked_inquiry(repo),
            matched_statuses=[r['status'] for r in here],
            matched_logical_work=[r['work'] for r in here])
    if baseline:
        old=checked_math(baseline)
        assert old==here, 'public output changed (unmatched timing field is excluded)'
        out['baseline']=json.loads(LOCK.read_text())['baseline']
        out['public_output_equal_except_wall_seconds']=True
    out['typed_return_bridge']=checked_bridges(repo)
    out['secondary_relational_synthesis']=checked_synthesis(repo)
    return out


def checked_bridges(repo):
    # Kept separate so interpreter-level inspection cannot affect the public test.
    _,p,n=cases()
    anchor=obs((5,0),(1,-2))
    premises=[equal(p['left'],anchor),equal(anchor,p['right'])]
    evidence=[dict(problem=t,certificate=solve(repo,t)['certificate']) for t in premises]
    make=lambda g,e:dict(kind='discovery_return_bridge',goal=g,evidence=e)
    source=make(p,evidence); r=solve(repo,source); c=r['certificate']
    assert r['status']=='verified',r
    assert verifies(repo,source,c)['accepted']
    bad_goal=make(n,evidence)
    assert not verifies(repo,bad_goal,c)['accepted']
    assert solve(repo,bad_goal)['status']!='verified'
    # A genuine refutation offered as if positive cannot be used in a transitivity argument.
    bad_premise=make(p,[evidence[0],dict(problem=n,certificate=solve(repo,n)['certificate'])])
    assert not verifies(repo,bad_premise,c)['accepted']
    f=solve(repo,bad_premise); assert f['status']!='verified',f
    forged=deepcopy(source);forged['evidence'][0]['certificate']=evidence[1]['certificate']
    assert not verifies(repo,forged,c)['accepted']
    assert solve(repo,forged)['status']!='verified'
    # Combine a true equality and a valid separation, not two positive equalities.
    rhs = n['right']; negative_leg=equal(anchor,rhs)
    counterpacket=make(equal(p['left'],rhs),[evidence[0],dict(problem=negative_leg,certificate=solve(repo,negative_leg)['certificate'])])
    neg=solve(repo,counterpacket); assert neg['status']=='refuted',neg
    cn=neg['certificate']; assert verifies(repo,counterpacket,cn)['polarity']=='refutation'
    # Break the proof path while keeping its original envelope and goal.
    disconnected=deepcopy(c); paths=disconnected['receipt']['routes']; paths[0]=[]
    assert not verifies(repo,source,disconnected)['accepted']
    switch=deepcopy(cn);switch['receipt']['rule']='two_paths';switch['receipt']['witness']=None
    assert not verifies(repo,counterpacket,switch)['accepted']
    gated=cli(repo,'FORGE INQUIRY PORTFOLIO',budget=1000,jobs=[
      {'id':'checked_false','problem':counterpacket,'certificate':cn},
      {'id':'not_a_new_theorem','problem':p,'requires':['checked_false']}])
    assert gated['results']['checked_false']['status']=='refuted'
    assert gated['results']['not_a_new_theorem']['status']=='blocked'
    return dict(independent_oracle='A^n (5,0) = (5,0) for all n; changed observers disagree by 3 at n=0 for initial (5,1).',
                countertransport='refutation; dependent proof job blocked',
                intermediary_count=1,checked_two_premise_chain=True,rejected=['changed goal','refuted relation offered as positive','wrong premise certificate','disconnected path','changed negative rule'])


def checked_synthesis(repo):
    lock=ROOT/'benchmarks/open_inquiry_secondary_lock.json'
    d='26442ccdc0a53b5ef1fdc0ff741d71c0e893b16af740c06f9fcf60bd12a8e71d'
    assert sha256(lock.read_bytes()).hexdigest()==d
    # The domain story itself is not parsed. No invented view or rule label supplied.
    p=dict(kind='relational_view_invention',signature={'present':2,'inventory':2},
           target={'head':['left','right'],'body':[['present','left','sessionL'],
                   ['inventory','sessionL','voucher'],['inventory','sessionR','voucher'],
                   ['present','right','sessionR']]},views={},max_atoms=2)
    r=solve(repo,p);c=r['certificate'];assert r['status']=='verified' and verifies(repo,p,c)['accepted']
    h=c['receipt']; v=h['concept'];q=h['plan']; assert v and len(q['body'])==2
    assert all(a[0]=='_invented' for a in q['body'])
    universe=tuple(product(range(2),repeat=2))
    def table(mask):
        return {v for i,v in enumerate(universe) if mask>>i&1}
    def evaluate(expr,db):
        vv=sorted({x for row in expr['body'] for x in row[1:]});out=set()
        for xs in product(range(2),repeat=len(vv)):
            e=dict(zip(vv,xs))
            if all(tuple(e[x] for x in row[1:]) in db[row[0]] for row in expr['body']):
                out.add(tuple(e[x] for x in expr['head']))
        return out
    for i,j in product(range(16),repeat=2):
        P,I=table(i),table(j)
        direct={(l,r) for l,r in universe if any(
                (l,a) in P and (a,w) in I and (b,w) in I and (r,b) in P
                for a,b,w in product(range(2),repeat=3))}
        db={'present':P,'inventory':I}; db['_invented']=evaluate(v,db)
        assert direct==evaluate(q,db)
    # Invented concepts may use an arbitrary argument order. Split the variable
    # shared by the two *calls* (not a hard-coded name) into unrelated binders.
    f=deepcopy(c);fplan=f['receipt']['plan']
    wanted=(set(fplan['body'][0][1:]) & set(fplan['body'][1][1:]))-set(fplan['head'])
    assert len(wanted)==1; shared=wanted.pop()
    fplan['body'][1]=[('unrelated' if z==shared else z) for z in fplan['body'][1]]
    db={'present':{(0,0),(1,1)}, 'inventory':{(0,0),(1,1)}}
    db['_invented']=evaluate(v,db)
    assert evaluate(q,db)=={(0,0),(1,1)} and evaluate(fplan,db)==set(universe)
    assert not verifies(repo,p,f)['accepted']
    return dict(lock_sha256=d,family='positive existential conjunctions under set semantics',
                no_supplied_views=True,reuses_discovered_view=2,
                finite_relational_interpretations=256,independent_countermodel=True,
                translation_scope='manually encoded, not an English-to-theorem test')


if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--repo',type=Path,default=ROOT)
    ap.add_argument('--baseline',type=Path)
    args=ap.parse_args()
    print(json.dumps(run(args.repo.resolve(),args.baseline.resolve() if args.baseline else None),indent=2))
