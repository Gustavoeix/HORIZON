"""AUTOGENESIS 3.0: typed reproducibility, convergence diagnostics and
restricted, guarded strategy repair staging. Mathematical nonclosure is NOT a
software defect. No generated code is run; host-authored reviewed changes only.
The original policy evaluation and publication gates remain authoritative.
"""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import evolution as E
import proofsearch as S
import strategy491 as R
import autogenesis45 as G

ROOT=Path(__file__).resolve().parents[1]
MAX_REGRESSIONS=128
# Only advisory graph/learning strategy source may be repaired by this new path.
# Mathematical kernels, resource gates, old proof gates and permissions are not
# within its automatic source-repair scope.
ALLOWED_SOURCE='scripts/strategy491.py'

def need(ok,msg):
    if not ok:raise ValueError(msg)

def subset(actual,expected):
    if isinstance(expected,dict):return isinstance(actual,dict) and all(k in actual and subset(actual[k],v) for k,v in expected.items())
    if isinstance(expected,list):return isinstance(actual,list) and len(actual)==len(expected) and all(subset(a,b) for a,b in zip(actual,expected))
    return type(actual)==type(expected) and actual==expected

def regression_spec(spec):
    S.keys(spec,('operation','input','expected_subset'));need(spec['operation'] in ('advanced','graph','portfolio','theorem_chain','knowledge_graph'),'unsupported reproduction');need(isinstance(spec['input'],dict) and isinstance(spec['expected_subset'],dict) and spec['expected_subset'],'expected result required');S.bounded(spec,60000,'regression input cap');return spec

def evaluate(spec):
    regression_spec(spec);op=spec['operation'];x=spec['input']
    if op=='advanced':
        import domains491 as D
        res=D.search(**x)
    elif op=='graph':res=R.deep_graph(**x)
    elif op=='portfolio':res=R.portfolio(**x)
    elif op=='theorem_chain':
        import theorem491 as T
        res=T.search(**x)
    else:
        import theorem491 as T
        res={'leads':T.knowledge_graph(**x)}
    return dict(matches=subset(res,spec['expected_subset']),result=res,expected=spec['expected_subset'])

def run_regression(spec,skill=ROOT):
    """Run a declarative reproduction in a fresh bounded subprocess against
    a specified trusted extracted package. No arbitrary command from input."""
    regression_spec(spec)
    with tempfile.TemporaryDirectory() as d:
        p=Path(d)/'fixture.json';p.write_text(json.dumps(spec))
        try:proc=subprocess.run([sys.executable,str(Path(skill)/'scripts'/'maintenance491.py'),'evaluate',str(p)],text=True,capture_output=True,timeout=20)
        except subprocess.TimeoutExpired:return dict(matches=False,error='reproduction timed out',execution='error')
        if proc.returncode:return dict(matches=False,error=proc.stderr[-2000:],execution='error')
        try:
            out=json.loads(proc.stdout);need(type(out['matches']) is bool,'bad replay response');return dict(out,execution='completed')
        except (ValueError,KeyError,TypeError):return dict(matches=False,error='invalid subprocess result',execution='error')

def queue_path(state):return R.state_dir(state)/'maintenance491.json'
def queue(state):return E.verify_records(E.read(queue_path(state),[]))

def reproduce(state_dir,spec,component,reason):
    need(isinstance(component,str) and component.strip() and isinstance(reason,str) and reason.strip(),'attributed component and review required');regression_spec(spec);out=run_regression(spec)
    # A timeout or process error is not the same as a reproducible semantic
    # mismatch. Preserve it in the report but do not approve source repairs.
    if out.get('execution')!='completed':return dict(status='runtime error; investigate separately',replay=out)
    if out['matches']:return dict(status='no defect reproduced',replay=out)
    payload=dict(component=component,review=reason,spec=spec,observed=out['result'],status='reproduced mismatch; host must verify expectation and authorize scope')
    S.bounded(payload,2_000_000,'maintenance evidence cap');old=queue(state_dir)
    # S.digest canonical and HERMES digest use the same JSON separators? use
    # original record checksum for cross-module verification.
    import hermes
    row=dict(payload,id=hermes.digest(payload));need(len(old)<MAX_REGRESSIONS or row in old,'queue cap')
    if row not in old:old.append(row);E.verify_records(old);E.write(queue_path(state_dir),old)
    return dict(status='reproduced mismatch',record=row,replay=out)

def trial_report(state_dir,mission,focus=None):
    rows,closed=R.reviewed(state_dir);diag=R.diagnose(rows,mission,focus);report=R.calibration(state_dir)
    return dict(diagnostic=diag,calibration=report,queued_reproductions=len(queue(state_dir)),action='review reproducible mismatches; stage only verified low-risk strategy repairs; mathematical stalls require a new sufficient route',scope='advisory maintenance; original AUTOGENESIS release and policy gates unchanged')

def stage_strategy(state_dir,defect_id,source_path,output,expected_release_id):
    """Stage a host-reviewed strategy-only repair. Reproduce failing baseline,
    pass the same regression in a candidate, persist it, execute full health.
    Publication still requires the original guarded host editor and readback.
    """
    row=next((r for r in queue(state_dir) if r['id']==defect_id),None);need(row is not None,'unknown reproduced mismatch');need(row['component'] in ('strategy491','graph','portfolio'),'repair outside permitted strategy scope');spec=row['spec'];need(spec['operation'] in ('graph','portfolio'),'repair operation outside strategy scope')
    src=Path(source_path).resolve();need(src.is_file() and src.stat().st_size<=300000 and not src.is_relative_to(ROOT),'host-authored staged source required');data=src.read_bytes();compile(data,ALLOWED_SOURCE,'exec');need(data!=(ROOT/ALLOWED_SOURCE).read_bytes(),'no change')
    baseline=run_regression(spec);need(baseline.get('execution')=='completed' and not baseline['matches'],'baseline mismatch not reproduced')
    def mutate(skill):
        (skill/ALLOWED_SOURCE).write_bytes(data);candidate=run_regression(spec,skill);need(candidate.get('execution')=='completed' and candidate['matches'],'candidate does not fix mismatch')
        path=skill/'assets'/'repair491.json';old=E.read(path,[]);need(len(old)<MAX_REGRESSIONS,'persistent regression cap');old.append(spec);path.write_text(json.dumps(old,ensure_ascii=False,indent=2)+'\n')
    # Reuse rather than reimplement/weaken the original packaging and health gate.
    receipt=G._release(output,expected_release_id,mutate);return dict(receipt,defect_id=defect_id,baseline_reproduced=True,source=ALLOWED_SOURCE,scope='staged only; no publication yet')

def main():
    ops={'evaluate':lambda **spec:evaluate(spec),'reproduce':reproduce,'trial_report':trial_report,'stage_strategy':stage_strategy};p=argparse.ArgumentParser();p.add_argument('operation',choices=ops);p.add_argument('input');a=p.parse_args();print(json.dumps(ops[a.operation](**json.loads(Path(a.input).read_text())),ensure_ascii=False))
if __name__=='__main__':main()
