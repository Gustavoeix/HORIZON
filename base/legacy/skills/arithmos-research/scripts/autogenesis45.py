"""Post-trial evolution and guarded release staging; never calls network or edits live plugin.
Host publishes staged releases only via authorized guarded editor and verifies receipt.
"""
import argparse,json,hashlib,shutil,subprocess,sys,tempfile,zipfile,re
from pathlib import Path
import evolution as e
import intelligence45 as i
ROOT=Path(__file__).resolve().parents[1]; BASE=ROOT.parent.parent

def need(ok,msg):
 if not ok:raise ValueError(msg)

def post_trial(state_dir,entry,mission_closed=False,defect=None,output=None,expected_release_id=None,prompt_review=None,research491=False,regression491=None,research500=False,hive=None):
 """Record observed trial and automatically diagnose; no invented telemetry."""
 s=Path(state_dir).resolve();need(not s.is_relative_to(ROOT),'state outside skill required');s.mkdir(parents=True,exist_ok=True)
 prompt_row=None
 if prompt_review is not None:
  import maieutica as m
  prompt_row=m.validate_feedback(s,prompt_review['receipt'],entry,prompt_review['effect'],prompt_review['justification'])
 feedback=s/'prospective.json';r=e.feedback(feedback,entry);records=e.verify_records(e.read(feedback,[])); st=e.read(s/'evolution45.json',{'closed':[],'used':[],'history':[],'policy':i.policy()});need(st['policy'] in i.GRID,'bad policy')
 if mission_closed and r['mission'] not in st['closed']:st['closed'].append(r['mission'])
 # Only closed missions enter holdout; previously evaluated missions train thereafter.
 old=i.history()['feedback']; historical={x['mission'] for x in old}; eligible=[x for x in records if x['mission'] in st['closed'] and x['mission'] not in historical];used=set(st['used']); tested_missions={x['mission'] for x in eligible if x['id'] in used}; training=old+[x for x in eligible if x['mission'] in tested_missions];validation=[x for x in eligible if x['mission'] not in tested_missions];report=i.evaluate(training,validation,st['policy'],st['used']);
 if 'holdout_ids' in report:
  report['training_ids']=[x['id'] for x in training];report['validation_ids']=[x['id'] for x in validation];report['previously_used']=list(st['used']);st['used']+=report['holdout_ids'];st['history'].append(report)
  if report['status']=='eligible':st['policy']=report['candidate'];report=dict(report,applied=True,publication='stage_policy required; host release confirmation separate')
 e.write(s/'evolution45.json',st)
 issues=e.diagnose(records,r['domain'],r['obstacle']); same=[x for x in records if x['mission']==r['mission'] and x['frontier']==r['frontier']]; defects=[]
 if defect is not None:
  need(isinstance(defect,dict) and all(isinstance(defect.get(k),str) and defect[k].strip() for k in ('component','reproduction','expected','observed','evidence')),'defect requires reproducible evidence');defects.append(defect)
 if len(same)>=3 and not any(e.has_reviewed_progress(x) for x in same[-3:]):
  issues['issues'].append('frontier stagnation: change mathematical representation, not proof gates')
  issues['literature_trigger']=True
  if not issues['insights']:issues['insights']=e.eureka(r['domain'],r['obstacle'])
 queue=e.read(s/'maintenance.json',[])
 for v in defects:
  key=i.digest(v)
  if not any(x['id']==key for x in queue):queue.append(dict(id=key,defect=v,status='host must reproduce and stage scoped repair'))
 e.write(s/'maintenance.json',queue)
 staged=None
 if output is not None and expected_release_id is not None and st['policy']!=i.policy():
  staged=stage_policy(s,output,expected_release_id)
 prompt_result=m.record(s,prompt_row) if prompt_row is not None else None
 extension={}
 if research491:
  import maintenance491 as M
  extension['research491']=M.trial_report(s,r['mission'],r['frontier'])
  if regression491 is not None:extension['reproduction491']=M.reproduce(s,**regression491)
 elif regression491 is not None:raise ValueError('research491 review required for typed reproduction')
 if research500:
  import supervisor500 as sv
  extension['research500']=sv.trial_report(s,r['mission'],r['frontier'],hive)
 elif hive is not None:raise ValueError('5.0 review required for HIVE report')
 return {'trial':r['id'],'prompt_learning':prompt_result,'diagnostic':issues,'learning':report,'maintenance':queue,'staged':staged,'next':'if an eligible policy exists, stage and publish now; for reproduced defects author a bounded fix and test now; otherwise retain','scope':'active session only; no background or new permission',**extension}

def rollback(state_dir):
 s=Path(state_dir);st=e.read(s/'evolution45.json',None);need(st is not None,'state absent'); prior=next((x for x in reversed(st['history']) if x['status']=='eligible' and x['candidate']==st['policy']),None);need(prior is not None,'no applied policy');st['policy']=prior['current'];st['history'].append({'status':'rollback','from':prior['candidate'],'to':prior['current']});e.write(s/'evolution45.json',st);return st['policy']

def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def version_next(version):
 a,b,c=map(int,version.split('.'));return f'{a}.{b}.{c+1}'

def _release(output,expected_release_id,mutate):
 need(isinstance(expected_release_id,str) and expected_release_id.strip(),'release id required');output=Path(output).resolve();need(not output.is_relative_to(BASE),'output outside package')
 with tempfile.TemporaryDirectory() as tmp:
  target=Path(tmp)/'plugin';shutil.copytree(BASE,target,ignore=shutil.ignore_patterns('__pycache__','*.pyc'));skill=target/'skills'/ROOT.name;manifest=json.loads((target/'plugin.json').read_text());old=manifest['version'];new=version_next(old)
  mutate(skill)
  for f in (target/'plugin.json',target/'.codex-plugin'/'plugin.json'):
   obj=json.loads(f.read_text());obj['version']=new;f.write_text(json.dumps(obj,indent=2,ensure_ascii=False)+'\n')
  f=skill/'SKILL.md';f.write_text(f.read_text().replace('ARITHMOS '+old,'ARITHMOS '+new,1));index={x.relative_to(skill).as_posix():sha(x) for x in skill.rglob('*') if x.is_file() and x.name!='integrity.json' and '__pycache__' not in x.parts};(skill/'assets'/'integrity.json').write_text(json.dumps(index,sort_keys=True,indent=2)+'\n')
  test=subprocess.run([sys.executable,str(skill/'scripts'/'health.py')],capture_output=True,text=True,timeout=90);need(test.returncode==0,'health failed: '+test.stdout[-1500:]+test.stderr[-1500:]);report=json.loads(test.stdout);need(report['version']==new,'version mismatch')
  output.parent.mkdir(parents=True,exist_ok=True)
  with zipfile.ZipFile(output,'w',zipfile.ZIP_DEFLATED) as z:
   for x in target.rglob('*'):
    if x.is_file() and '__pycache__' not in x.parts:z.write(x,x.relative_to(target))
 return {'status':'staged, not published','archive':str(output),'sha256':sha(output),'version':new,'expected_release_id':expected_release_id,'health':report,'notify':'host must publish same plugin using expected release, verify readback, report change; never infer success'}

def stage_policy(state_dir,output,expected_release_id):
 """Recompute the actual gate before building an evidence-approved policy release."""
 state=e.read(Path(state_dir)/'evolution45.json',None);need(state is not None,'no evolution state');p=state['policy'];need(p in i.GRID and p!=i.policy(),'no new policy')
 history=next((x for x in reversed(state['history']) if x.get('status')=='eligible' and x.get('candidate')==p),None);need(history is not None,'no approved evidence')
 records=i.history()['feedback']+e.verify_records(e.read(Path(state_dir)/'prospective.json',[]));by={r['id']:r for r in records}
 replay=i.evaluate([by[k] for k in history['training_ids']],[by[k] for k in history['validation_ids']],history['current'],history['previously_used']);need(replay['status']=='eligible' and replay['candidate']==p and replay['holdout_ids']==history['holdout_ids'],'evaluation replay failed')
 return _release(output,expected_release_id,lambda skill:(skill/'assets'/'adaptive-policy.json').write_text(json.dumps(p,indent=2)+'\n'))

REPAIR_OPS=('tags','hephaestus','identity','oracle')
def check_repair_case(case,skill=ROOT):
 need(case.get('operation') in REPAIR_OPS and isinstance(case.get('input'),dict) and isinstance(case.get('expected_subset'),dict) and case['expected_subset'],'invalid declarative regression')
 need(len(json.dumps(case))<=16000,'regression too large')
 with tempfile.TemporaryDirectory() as tmp:
  arg=Path(tmp)/'input.json';arg.write_text(json.dumps(case['input']))
  out=subprocess.run([sys.executable,str(skill/'scripts'/'intelligence45.py'),case['operation'],str(arg)],capture_output=True,text=True,timeout=15)
  if out.returncode:return False
  actual=json.loads(out.stdout);return isinstance(actual,dict) and all(actual.get(k)==v for k,v in case['expected_subset'].items())

def stage_repair(state_dir,defect_id,source_path,regression,output,expected_release_id):
 """Host-authored, reviewed source only. Never run patches from research inputs."""
 queue=e.read(Path(state_dir)/'maintenance.json',[]);need(any(q['id']==defect_id for q in queue),'unknown defect');src=Path(source_path).resolve();need(src.is_file() and src.stat().st_size<=250000 and src!=ROOT/'scripts'/'intelligence45.py','invalid staged host source');data=src.read_bytes();compile(data,'intelligence45.py','exec');need(data!=(ROOT/'scripts'/'intelligence45.py').read_bytes(),'no change')
 need(not check_repair_case(regression),'baseline already passes defect regression')
 def mutate(skill):
  (skill/'scripts'/'intelligence45.py').write_bytes(data)
  need(check_repair_case(regression,skill),'candidate fails defect regression')
  f=skill/'assets'/'repair-regressions.json';cases=e.read(f,[]);cases.append(dict(regression,defect_id=defect_id));need(len(cases)<=128,'regression cap');f.write_text(json.dumps(cases,ensure_ascii=False,indent=2)+'\n')
 return dict(_release(output,expected_release_id,mutate),defect_id=defect_id,baseline_defect_reproduced=True,candidate_regression_passed=True)

def main():
 parser=argparse.ArgumentParser();ops={'post_trial':post_trial,'rollback':rollback,'stage_policy':stage_policy,'stage_repair':stage_repair};parser.add_argument('operation',choices=ops);parser.add_argument('input');a=parser.parse_args();print(json.dumps(ops[a.operation](**json.loads(Path(a.input).read_text())),ensure_ascii=False))
if __name__=='__main__':main()
