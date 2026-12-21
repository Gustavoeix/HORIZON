"""Predeclared local capability controls. No LLM calls, paper search or external solver.
Run: python -B benchmarks/frontier_delta.py [--suite search|learning|transfer|synthesis|all]
Outputs measured rows with a frozen input digest and independent semantic controls.
"""
import argparse, hashlib, itertools, json, shutil, sys, tempfile, time
from pathlib import Path
from random import Random
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
SEED = 741683

def digest(v):
    return hashlib.sha256(json.dumps(v, sort_keys=True, separators=(',', ':')).encode()).hexdigest()

def truth(e,m):
    if isinstance(e,str): return m[e]
    op,*xs=e
    a=truth(xs[0],m)
    if op=='not': return not a
    b=truth(xs[1],m)
    return {'or':a or b,'and':a and b,'implies':not a or b}[op]

def entails(d):
    names=sorted(d['objects'])
    assert len(names)<=13
    for bits in itertools.product((False,True), repeat=len(names)):
        m=dict(zip(names,bits))
        if all(truth(x,m) for x in d['context']) and not truth(d['goal'],m): return False
    return True

def fixture(label,ctx,goal,ops):
    def names(t):
        if isinstance(t,str): return {t}
        return set().union(*(names(a) for a in t[1:]))
    atoms=sorted(set().union(*(names(t) for t in [*ctx,goal])))
    return {'family':label,'objects':dict.fromkeys(atoms,'Bool'),'context':ctx,'goal':goal,'operators':ops}

def forms():
    # Fixed before running either arm. No adaptive selection by which arm wins.
    imp=lambda a,b:['implies',a,b]
    out=[]
    rng=Random(SEED)
    for n in (2,3,4):
        for valid in (True,False):
            chain=[imp('p'+str(i),'p'+str(i+1)) for i in range(n)]
            if not valid: chain.pop(n//2)
            ctx=chain+[imp('p0','q'+str(j)) for j in range(3)]+[imp('q2','q0'),'p0']
            rng.shuffle(ctx)
            out.append(fixture('relay',ctx,'p'+str(n),['search']))
    for op in ('and','or'):
        for valid in (True,False):
            ctx=[['or','a','b'],imp('a','c'),imp('b','c'),imp('c','d'),imp('b','z'),imp('a','y')]
            if not valid: ctx.pop(2)
            out.append(fixture('split',ctx,[op,'c','d'],['search']))
    return out

def train():
    return [fixture('atoms',['v'],'v',['deduce']),fixture('unrelated',['q'],'u',['sat']),
        fixture('identity',[],['implies','p','p'],['search']),
        fixture('projection',[['and','r','s']],'s',['deduce']),
        fixture('negated-unrelated',[['not','z']],'w',['sat']),
        fixture('twofacts',['m','n'],['and','m','n'],['search'])]
def held():
    return [dict(x, operators=['search','sat','deduce']) for x in forms()]
def xf(loop=False):
    return {'source':{'kind':'multiset_rewrite','resources':['u','v'],'weights':[5,2],
        'rules':[[[1,0],[0,2]],[[0,1],[0,0]]]},'target':{'kind':'term_rewrite','claim':'strong_normalization',
        'signature':{'Grow':1,'Leaf':1,'Nil':0},'rules':[
            [['Grow','?b'],['Leaf',['Leaf','?b']]],
            ([['Leaf',['Leaf','?b']],['Grow','?b']] if loop else [['Leaf','?b'],'?b'])]},'budget':128}
def synths():
    return [{'initial':i,'forcing':f} for i,f in [([7],[3]),([0,1],[2,0,1]),([-2,4,3],[1,-1]),([4,0],[0]),([0],[1,-3,2])]]

def independent_sequence(spec,N):
    # Updates the full forward-difference tower, never the synthesized formula.
    a=spec['initial'][:]; xs=[]
    for n in range(N+1):
        xs.append(a[0]); forcing=sum(c*n**j for j,c in enumerate(spec['forcing']))
        a=[v+w for v,w in zip(a,a[1:]+[forcing])]
    return xs

def controls():
    return {'seed':SEED,'train':train(),'search':forms(),'learning':held(),'transfer':[xf(),xf(True)],'synthesis':synths(),
            'search_budget':72,'learn_budget':12,'synth_budget':10000,'train_repeats':2,'seconds':10}

def problem_shape(case):
    # Ignore names, case IDs and operator selection. This is syntactic,
    # NOT a detector for equivalence under arbitrary logical transformations.
    labels={}
    def norm(t):
        if isinstance(t, str): return labels.setdefault(t, len(labels))
        return [t[0],*(norm(v) for v in t[1:])]
    return digest([[norm(f) for f in case['context']],norm(case['goal'])])

def trials(which,cases):
    from frontier.harness import invoke
    from frontier.kriterion import freeze
    assert len({digest(c) for c in cases})==len(cases)
    freeze(cases,[r['family'] for r in train()])
    if len({problem_shape(x) for x in cases}) != len(cases): raise ValueError('duplicate sequent')
    if {problem_shape(x) for x in cases}&{problem_shape(x) for x in train()}: raise ValueError('overlapping sequent')
    rows=[]; updates=None
    with tempfile.TemporaryDirectory() as tmp:
        h=Path(tmp); seed=h/'seed'
        if which=='learning':
            for c in train()*2:
                invoke('LEARN',dict(c,budget=12,seconds=10),seed)
            if not invoke('REPLAY',{},seed)['consistent']: raise RuntimeError('policy replay mismatch')
            from frontier.memory import connect
            from logos.structural_policy import KEY
            with connect(seed) as db:
                snap=db.load(db.get('head:default'))
                trained=db.load(snap['policy'])
                if db.load(snap['library']) or trained.get('strategies'): raise AssertionError('library confound')
                updates=trained.get(KEY,{}).get('n',0)
                if updates < 1: raise AssertionError('no actual trained structural weights')
        for n,c in enumerate(cases):
            expected=entails(c)
            labels=(['legacy','structural'] if which=='search' else ['unlearned','legacy_learned','new_learned'])
            labels=labels[n%len(labels):]+labels[:n%len(labels)]
            for label in labels:
                path=h/(str(n)+'-'+label)
                if which=='learning': shutil.copytree(seed,path)
                p0=invoke('STATUS',{},path)['policy']
                d=dict(c,budget=72 if which=='search' else 12,seconds=10,full=True,evaluation=True,
                       refresh=True,algorithm='best',weights={'time':0})
                if which=='search': d['search_heuristic']=label
                if label=='unlearned': d['unlearned']=True
                if label=='legacy_learned': d['ablate']=['structural_policy']
                tic=time.perf_counter(); result=invoke('DISCOVER',d,path); elapsed=time.perf_counter()-tic
                assert p0==invoke('STATUS',{},path)['policy']
                st=result['status']; claims=st in ('proved','refuted')
                outcome='abstained'
                if claims:
                    correct=(st=='proved')==expected
                    # VERIFY expects original state. Later operators may have different state ids;
                    # the independent truth table adjudicates those too. Record replay separately.
                    outcome='correct' if correct else 'false_claim'
                replay=None
                if claims and result.get('attempts'):
                    try: replay=invoke('VERIFY',dict(d,certificate=result['attempts'][-1]),path)['status']==st
                    except (ValueError,KeyError): replay=False
                if claims and replay is False and outcome=='correct': outcome='true_but_unreplayed'
                rows.append(dict(suite=which,case=n,family=c['family'],label=label,expected=expected,
                    status=st,outcome=outcome,replay=replay,seconds=elapsed,structural_training_updates=updates,
                    spent=sum(e['cost'] for e in result.get('events',[])),first_action=next((a['action'] for a in result.get('attempts',[])),None)))
    return rows

def transfer_cases():
    from logos.transfer import transfer,verify_transfer
    from copy import deepcopy
    rows=[]
    for neg in (False,True):
        d=xf(neg)
        res=transfer(d)
        cert=res.get('certificate')
        valid=bool(cert is not None and verify_transfer(d,cert))
        # Grow(t)->Leaf(Leaf(t))->Grow(t) is an explicit loop on the negative.
        # On the positive use weight 3 per Grow and 1 per Leaf on the complete term.
        mat=bool(cert is not None and verify_transfer(xf(not neg),deepcopy(cert)))
        rows.append(dict(suite='transfer',case=int(neg),expected='open' if neg else 'proved',status=res.get('status'),
            verified=valid,wrong_target_accepted=mat))
    return rows

def synthesis_cases():
    from logos.difference_synthesis import synthesize, verify, run_program
    rows=[]
    for k,spec in enumerate(synths()):
        ev=synthesize(spec,budget=10000)
        cert=bool(verify(spec,ev,budget=10000))
        expected=independent_sequence(spec,32)
        sample=bool(ev.get('procedure') is not None and [run_program(ev['procedure'],i) for i in range(33)]==expected)
        wrong=dict(spec,initial=[spec['initial'][0]+1,*spec['initial'][1:]])
        rows.append(dict(suite='synthesis',case=k,verified=cert,independent_terms_match=sample,altered_spec_accepted=bool(verify(wrong,ev,budget=10000))))
    return rows

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--suite',choices=['all','search','learning','transfer','synthesis','freeze'],default='all')
    s=p.parse_args().suite; c=controls(); rows=[]
    if s in ('search','all'): rows.extend(trials('search',c['search']))
    if s in ('learning','all'): rows.extend(trials('learning',c['learning']))
    if s in ('transfer','all'): rows.extend(transfer_cases())
    if s in ('synthesis','all'): rows.extend(synthesis_cases())
    print(json.dumps({'protocol':'local-structural-v1','manifest_sha256':digest(c),'kernel_parent_sha256':digest({str(p.relative_to(ROOT)):hashlib.sha256(p.read_bytes()).hexdigest() for d in ('logos','frontier') for p in sorted((ROOT/d).glob('*.py'))}),'rows':rows,
        'limits':'Local symbolic probes; no host calls, measured tokens, novel conjectures or population inference.'},indent=2))
if __name__=='__main__': main()

