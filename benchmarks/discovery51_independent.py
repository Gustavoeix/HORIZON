"""Reproduce the finite, preregistered FORGE 5.1 refactor controls and compare a supplied base checkout.
No external packages, model, network, training records, or ambient mission state.
"""
from __future__ import annotations
import argparse, copy, hashlib, itertools, json, os, subprocess, sys, tempfile, time
from pathlib import Path
from fractions import Fraction

ROOT=Path(__file__).resolve().parents[1]
LOCK=ROOT/"benchmarks/discovery51_holdout_lock.json"
LOCK_HASH="f04bc7f1fb9cd8b009307f76015b56f9603e012126ace7164c880031227ed587"

def prereg():
    b=LOCK.read_bytes()
    if hashlib.sha256(b).hexdigest()!=LOCK_HASH: raise ValueError("holdout lock mismatch")
    return json.loads(b)

def word_packet(r):
    return {"objects":{"W":{"type":"finite_alphabet","symbols":r["alphabet"]}},
            "relations":[{"on":"W","type":"substring_rewrite_rules","pairs":[{"lhs":a,"rhs":b} for a,b in r["rules"]]}],
            "target":{"type":"termination","on":"W"}}

def factor_oracle(r):
    """Literal full valuations, no factor elimination or learnt lemmas."""
    vals={}
    for a in itertools.product(range(r["colors"]),repeat=r["n"]):
        key=tuple(a[i] for i in r["retain"])
        if r["semiring"]=="count":
            vals[key]=vals.get(key,0)+int(all(a[i]!=a[j] for i,j in r["edges"]))
        else:
            cost=sum(w for (i,j),w in zip(r["edges"],r["weights"]) if a[i]==a[j])
            vals[key]=min(cost,vals.get(key,cost))
    return vals

def sc(w,p):
    v=[1]+[0]*len(p)
    for a in w:
        for i in range(len(p)-1,-1,-1):
            if a==p[i]: v[i+1]+=v[i]
    return v[-1]

def drops(row,l,r):
    """Independent context expansion: #p(xuy)-#p(xvy) in basis #a(x)#b(y)."""
    terms={}
    for p,w in row.items():
        for i in range(len(p)):
            for j in range(i+1,len(p)+1):
                k=p[:i],p[j:]
                terms[k]=terms.get(k,0)+w*(sc(l,p[i:j])-sc(r,p[i:j]))
    return terms

def rank_oracle(rulepairs,rows):
    if not rows or not all(row and all(type(v) is int and v>=0 for v in row.values()) for row in rows): return False
    for u,v in rulepairs:
        for row in rows:
            coeffs=drops(row,u,v)
            if any(x<0 for x in coeffs.values()):return False
            if coeffs.get(((),()),0)>0:break
        else:return False
    return True

def call(repo,cmd,p):
    t=time.perf_counter_ns()
    z=subprocess.run([sys.executable,'-B','-m','frontier.harness','FRONTIER '+cmd,'-'],cwd=repo,
                     input=json.dumps(p),text=True,capture_output=True,timeout=30)
    ns=time.perf_counter_ns()-t
    if z.returncode:
        return {"status":"unsupported","error":z.stderr.strip().splitlines()[-1] if z.stderr.strip() else "failed"},ns
    return json.loads(z.stdout),ns

def imports_probe(repo):
    """Cold provider read observation, including rejected or unneeded active imports. No writes."""
    script=r"""
import json,sys,time
from pathlib import Path
goal=json.loads(Path("examples/forge51-cross-domain-scalar.json").read_text())["forge"]
paths=[]
def audit(name,args):
    if name=="open" and isinstance(args[0],str) and "/knowledge/" in args[0].replace('\\','/'):
        paths.append(args[0].split('/knowledge/')[-1])
sys.addaudithook(audit)
t=time.perf_counter_ns()
from frontier.forge.engine import research
r=research(goal,budget=4096)
print(json.dumps({'status':r['status'],'logical_work':r.get('work'),'cold_kernel_wall_ns':time.perf_counter_ns()-t,
  'corpus_files_opened':sorted(set(paths)), 'heavy_imports':[k for k in ('torch','tensorflow','sklearn','frontier.forge.learning51') if k in sys.modules]}))
"""
    z=subprocess.run([sys.executable,'-B','-c',script],cwd=repo,text=True,capture_output=True,timeout=30,check=True)
    return json.loads(z.stdout)

def factor_packet(r):
    names=['v'+str(i) for i in range(r['n'])]
    tables=[]
    for e,(i,j) in enumerate(r['edges']):
        if r['semiring']=='count': values=[int(x!=y) for x in range(r['colors']) for y in range(r['colors'])]
        else: values=[r['weights'][e]*int(x==y) for x in range(r['colors']) for y in range(r['colors'])]
        tables.append({'scope':[names[i],names[j]],'values':values})
    return {'kind':'separator_marginal','domains':dict.fromkeys(names,r['colors']),'retain':[names[i] for i in r['retain']],
            'mode':'sum_product' if r['semiring']=='count' else 'min_sum','factors':tables}

def decoded_row(x):
    # Independent expression interpretation for the bounded rank-certificate dialect.
    tag=x['op']
    if tag=='letter':return (x['symbol'],)
    if tag=='then':return decoded_row(x['left'])+decoded_row(x['right'])
    if tag=='occurrences':return {decoded_row(x['pattern']):1}
    if tag=='scale':return {k:x['coefficient']*v for k,v in decoded_row(x['value']).items()}
    if tag=='sum':
        a=decoded_row(x['left']);b=decoded_row(x['right'])
        return {k:a.get(k,0)+b.get(k,0) for k in set(a)|set(b)}
    raise ValueError('unknown computation')

def checked(repo,obj,c,neg=False):
    return call(repo,'VERIFY',{'forge':obj,'certificate':c})[0].get('accepted') is (False if neg else True)

def arm(repo,spec,tag,*,before_cycle=False):
    rows=[]
    for group in ('word','factors'):
        for r in spec[group]:
            p=(word_packet if group=='word' else factor_packet)(r)
            disabled=['evolution'] if group=='word' else ['lemma']
            ask={'forge':p,'budget':spec['logical_budget'],'evaluation':True}
            if tag=='candidate-feature-withheld':ask['ablate']=disabled
            if before_cycle and group=='word' and tag!='published-base':
                ask.setdefault('ablate',[]).append('cycle_shortcut')
            res,ns=call(repo,'RESEARCH',ask)
            row={'id':r['id'],'status':res.get('status'), 'work':res.get('work'),'cold_cli_wall_ns':ns,
                 'ablate':ask.get('ablate',[]), 'independent_result':None, 'public_replay':None,'tamper_rejections':[]}
            cert=res.get('certificate')
            if cert:
                ok=checked(repo,p,cert);row['public_replay']=ok
                if group=='word' and res.get('status')=='refuted':
                    walk=[tuple(w) for w in cert['receipt']['walk']]
                    rules={(tuple(left),tuple(right)) for left,right in r['rules']}
                    row['independent_countermodel']=(len(walk)>1 and walk[0]==walk[-1] and
                        all(edge in rules for edge in zip(walk,walk[1:])))
                    bad=copy.deepcopy(cert)
                    bad['receipt']['walk']=[['not-in-the-alphabet'],['not-in-the-alphabet']]
                    row['tamper_rejections']=[checked(repo,p,bad,True)]
                elif group=='word':
                    prog=cert['receipt']['program']
                    row['independent_result']=rank_oracle(r['rules'],[decoded_row(prog)])
                    mod=copy.deepcopy(p); rev=mod['relations'][0]['pairs'][0]
                    mod['relations'][0]['pairs'].append({'lhs':rev['rhs'],'rhs':rev['lhs']})
                    bad=copy.deepcopy(cert)
                    bad['receipt']['program']={'op':'scale','coefficient':0,'value':bad['receipt']['program']}
                    bad2=copy.deepcopy(cert)
                    bad2['receipt']['program']={'op':'occurrences','pattern':{'op':'letter','symbol':r['alphabet'][0]}}
                    row['tamper_rejections']=[checked(repo,mod,cert,True),checked(repo,p,bad,True),checked(repo,p,bad2,True)]
                else:
                    wanted=factor_oracle(r)
                    observed=cert['receipt']['result']
                    row['independent_result']=(observed['scope']==p['retain'] and
                        [Fraction(x) for x in observed['values']]==[wanted[k] for k in sorted(wanted)])
                    bad=copy.deepcopy(cert)
                    bad['receipt']['steps'][0]['lemmas'][0]['values'][0]='1234567'
                    bad2=copy.deepcopy(cert);bad2['receipt']['result']['values'][0]='1234567'
                    mod=copy.deepcopy(p);mod['factors'].pop()
                    row['tamper_rejections']=[checked(repo,mod,cert,True),checked(repo,p,bad,True),checked(repo,p,bad2,True)]
            row['false_proof']=row['status']=='verified' and (r.get('expected')=='no-termination-certificate' or not row['independent_result'] or not row['public_replay'])
            rows.append(row)
    return {'arm':tag,'rows':rows,
            'verified':sum(x['independent_result'] is True and x['public_replay'] is True for x in rows),
            'refutations':sum(x.get('independent_countermodel') is True and x['public_replay'] is True for x in rows),
            'false_proofs':sum(bool(x['false_proof']) for x in rows),
            'tamper_rejections':sum(sum(x['tamper_rejections']) for x in rows),
            'tamper_trials':sum(len(x['tamper_rejections']) for x in rows)}

def main():
    cli=argparse.ArgumentParser()
    cli.add_argument('--baseline',required=True,type=Path,help='Checkout of 0ff5c4e7cb68ecc9212b5dd6992366b7bc465869')
    cli.add_argument('--candidate',default=ROOT,type=Path)
    cli.add_argument('--output',type=Path)
    cli.add_argument('--before-cycle-shortcut',action='store_true',
                     help='disable the later cycle fix; this is not the exact historical timing envelope')
    a=cli.parse_args();spec=prereg()
    result={'protocol':spec['protocol'],'locked_input_sha256':LOCK_HASH,'host_comparison':'unmeasured',
            'host_tokens':None,'host_advantage':None,'status':'developmental, feature-aware independent cases',
            'cold_provider_reads':{'published-base':imports_probe(a.baseline),'candidate':imports_probe(a.candidate)},
            'arms':[arm(a.baseline,spec,'published-base'),arm(a.candidate,spec,'candidate',before_cycle=a.before_cycle_shortcut),arm(a.candidate,spec,'candidate-feature-withheld',before_cycle=a.before_cycle_shortcut)]}
    s=json.dumps(result,indent=2,ensure_ascii=False)+'\n'
    if a.output:a.output.write_text(s)
    else:print(s,end='')
if __name__=='__main__':main()
