"""Reproduce the cold comparison in separate interpreters, without agents.

Run with python -B -m benchmarks.research_compare FROZEN_COMMIT OUTPUT.json
in a checkout containing the two Git objects. Writes the locked inputs before
starting the first solver, then saves the primary results before the ablations.
"""
from itertools import permutations
from pathlib import Path
from tempfile import TemporaryDirectory
from time import perf_counter_ns
import json
import os
import subprocess
import sys
import tarfile

ROOT = Path(__file__).resolve().parents[1]
ABLATE = ['fixed_allocation','uniform_quanta','native_probe','kernel_substitution',
          'kernel_separation','fiber_identity','finite_attack','local_bounds','period_synthesis',
          'correlations','refinement','modular_invariant','accelerated_paths']


def worker(root, mode):
    sys.path.insert(0,root)
    from frontier.forge import engine
    from frontier.forge.strategy import semantic_key
    data = json.load(sys.stdin)
    # Exclude one-off dependency imports and numerical backend startup.
    import sympy
    from scipy.optimize import linprog
    linprog([1],bounds=(0,1))
    if mode == 'controls':
        return controls(data)
    if mode == 'pilot':
        from frontier.forge.direction import run
        return run(data['spec'],budget=10000)
    answers = {}
    for key,p in data['cases'].items():
        start = perf_counter_ns()
        r = engine.research(p,budget=data['budget'],ablate=data['off'],evaluation=True,learn=False)
        c = r.get('certificate')
        v = engine.verify(p,c) if c else {}
        ns = perf_counter_ns()-start
        assert 0 <= r['work'] <= data['budget']
        result = v.get('polarity') if v.get('accepted') else None
        assert {None:'open','proof':'verified','refutation':'refuted'}[result] == r['status']
        row = dict(work=r['work'],ns=ns,verdict=result)
        if 'density' in v:
            row['density'] = v['density']
        if data['retain']:
            row.update(semantic_key=semantic_key(p,{}),certificate=c)
            if 'investigation' in r:
                row['investigation'] = r['investigation']
        answers[key] = row
    return answers


def controls(data):
    from frontier.forge import engine
    from frontier.forge.laboratory import scout
    suite = data['cases']
    rows = []
    # All permutations avoid attributing a lucky ordering to a selection rule.
    for order in permutations(('packing6','moves4','add7','packing4')):
        for policy in ('adaptive','round_robin','declared'):
            pool = [dict(id=name,problem=suite[name]) for name in order]
            r = scout(dict(candidates=pool,policy=policy,budget=800))
            closed = []
            for k,v in r['results'].items():
                if v['certificate']:
                    assert engine.verify(suite[k],v['certificate'])['accepted']
                    closed.append(k)
            rows.append(dict(policy=policy,order=order,work=r['work'],closed=closed))
    source = dict(kind='graph_density_bound',vertices=6,
                  edges=[[i,3+j] for i in range(3) for j in range(3)])
    p = dict(kind='additive_density',equations=[
        [int(k in (0,3*i+j))-int(k in (j,3*i)) for k in range(9)] for i in (1,2) for j in (1,2)])
    origin = engine.research(source)
    packet = dict(problem=source,certificate=origin['certificate'])
    cases = {}
    for name,sources in [('cold',[]),('supplied',[packet])]:
        v = scout(dict(candidates=[dict(id='grid',problem=p)],sources=sources,budget=100))['results']['grid']
        if v['certificate']:
            assert engine.verify(p,v['certificate'])['accepted']
        cases[name] = v
    return dict(selection=rows,transfer=dict(problem=p,source=packet,source_work=origin['work'],results=cases))


def export(commit, path):
    path.mkdir()
    with subprocess.Popen(['git','archive',commit,'frontier','logos','horizon','manifest.json','nous'],
                          cwd=ROOT,stdout=subprocess.PIPE) as proc:
        with tarfile.open(fileobj=proc.stdout,mode='r|') as archive:
            archive.extractall(path,filter='data')
        assert proc.wait() == 0


def execute(root, data, mode='run'):
    cmd = [sys.executable,'-I','-B',str(Path(__file__).resolve()),'--worker',str(root),mode]
    return json.loads(subprocess.check_output(cmd,input=json.dumps(data),text=True,cwd=root,
                 env=dict(os.environ,OPENBLAS_NUM_THREADS='1',OMP_NUM_THREADS='1')))


def save(path,data):
    path.write_text(json.dumps(data,ensure_ascii=True,separators=(',',':'))+'\n')


def main(frozen,dest):
    from benchmarks.research_lock import BASE,PRIMARY,LOW,systems,challenge
    import scipy, sympy
    def rev(key):
        return subprocess.check_output(['git','rev-parse','--verify','--end-of-options',key],text=True,cwd=ROOT).strip()
    frozen = rev(frozen+'^{commit}')
    tree = rev(frozen+'^{tree}')
    seed = int(tree[:16],16)
    first,second = dict(systems()),dict(challenge(seed))
    cases = first|second
    assert len(first)==51 and len(second)==80 and len(cases)==131
    payload = dict(baseline=BASE,frozen=frozen,tree=tree,seed=str(seed),development=list(first),
                   prospective=list(second),cases=cases)
    path = Path(dest)
    save(path.with_suffix('.inputs.json'),payload)
    runs = {}
    summary = {}
    result = dict(payload,python=sys.version,scipy=scipy.__version__,sympy=sympy.__version__,
                  runs=runs,summary=summary)
    def measure(label,root,budget=PRIMARY,off=(),retain=False):
        rows = execute(root,dict(cases=cases,budget=budget,off=off,retain=retain))
        runs[label] = rows
        summary[label] = {}
        for subset,keys in [('development',first),('prospective',second)]:
            closed = [k for k in keys if rows[k]['verdict']]
            summary[label][subset] = dict(closed=len(closed),
                proof=sum(rows[k]['verdict']=='proof' for k in closed),
                within_250ms=sum(rows[k]['ns'] <= 250000000 for k in closed),
                work=sum(rows[k]['work'] for k in keys),ns=sum(rows[k]['ns'] for k in keys))
        print(label,summary[label],flush=True)
    with TemporaryDirectory() as tmp:
        old,new = Path(tmp)/'old',Path(tmp)/'new'
        export(BASE,old)
        export(frozen,new)
        measure('baseline',old,retain=True)
        measure('full',new,retain=True)
        save(path,result)
        for k in cases:
            a,b = runs['baseline'][k],runs['full'][k]
            if a['verdict'] and b['verdict']:
                assert (a['verdict'],a.get('density')) == (b['verdict'],b.get('density')),k
        measure('full_repeat',new)
        measure('baseline_repeat',old)
        measure('baseline_low',old,LOW)
        measure('full_low',new,LOW)
        measure('full_low_repeat',new,LOW)
        measure('baseline_low_repeat',old,LOW)
        for item in ABLATE:
            measure('without_'+item,new,off=[item])
        for k in cases:
            decisions = {(rows[k]['verdict'],rows[k].get('density')) for rows in runs.values() if rows[k]['verdict']}
            assert len(decisions) <= 1,(k,decisions)
        result['controls'] = execute(new,dict(cases=first),'controls')
        pilot = json.loads((ROOT/'examples/inquiry54_erdos60.json').read_text())
        result['pilot'] = {label:execute(root,pilot,'pilot') for label,root in [('baseline',old),('full',new)]}
        save(path,result)


if __name__ == '__main__':
    if sys.argv[1]=='--worker':
        print(json.dumps(worker(*sys.argv[2:])))
    else:
        main(*sys.argv[1:])
