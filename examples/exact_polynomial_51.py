"""Development controls only. From the checkout:
   PYTHONPATH=. python -B examples/exact_polynomial_51.py
No host inference or learned policy is involved."""
import json
from fractions import Fraction
from math import comb
from time import perf_counter_ns
from frontier.harness import invoke
from frontier.forge.audit51 import independently_accepts

def polynomial(terms, n=1, bound='0'):
    return {"objects":{"p":{"type":"polynomial","variables":list("xyz"[:n]),
            "terms":[{"powers":list(e),"coefficient":str(c)} for e,c in terms]}},
            "relations":[{"type":"rational_box","on":"p","bounds":[["0","1"] for _ in range(n)]}],
            "target":{"type":"lower_bound","on":"p","value":bound}}

def circuit(expr, ops, variables):
    return {"objects":{"f":{"type":"polynomial_expression","variables":variables,"expression":expr}},
            "relations":[{"type":"rational_ring","on":"f"}],
            "target":{"type":"equivalent_within_cost","on":"f","max_ops":ops}}

def run():
    quartic=[((j,),comb(4,j)*(-Fraction(1,2))**(4-j)) for j in range(5)]
    coupled=[((2,0),1),((0,2),2),((1,1),-2),((1,0),'-2/3'),((0,1),'-2/15'),((0,0),'61/225')]
    p=[('concavity',polynomial([((1,),1),((2,),-1)]),'verified'),
       ('touching_quartic',polynomial(quartic),'verified'),
       ('coupled_squares',polynomial(coupled,2),'verified'),
       ('false_concavity',polynomial([((1,),1),((2,),-1)],bound='1/50'),'refuted'),
       ('factor',circuit(['add',['mul','x','x'],['mul','x','y']],2,['x','y']),'verified'),
       ('global_cancel',circuit(['sub',['mul',['add','x','2'],['add','x','2']],
                                 ['mul','x',['add','x','4']]],0,['x']),'verified'),
       ('spurious_fit',circuit(['sub','x',['mul','x','x']],0,['x']),'open')]
    result=[]
    for tag,problem,expected in p:
        t0=perf_counter_ns()
        s=invoke('FRONTIER RESEARCH',{"forge":problem,"budget":128,"evaluation":True})
        t1=perf_counter_ns(); c=s.get('certificate'); v=None; independent=None
        if c:
            v=invoke('FRONTIER VERIFY',{'forge':problem,'certificate':c})['accepted']
        t2=perf_counter_ns()
        if c: independent=independently_accepts(problem,c['witness'])
        t3=perf_counter_ns()
        if s['status']!=expected or (c and not (v and independent)): raise AssertionError(tag)
        result.append({"case":tag,"expected":expected,"actual":s['status'],"controller_work":s['work'],
                       "certificate":(c or {}).get('witness'),"native_verify":v,
                       "independent_oracle":independent,"host_calls":s['host_calls'],"host_tokens":s['host_tokens'],
                       "research_ns":t1-t0,"standalone_verification_ns":t2-t1,"independent_replay_ns":t3-t2})
    ablations=[]
    for tag,problem,_ in p:
        if tag not in ('factor','global_cancel'): continue
        for disabled in ([],['cegis'],['equality_saturation'],['cegis','equality_saturation']):
            s=invoke('FRONTIER RESEARCH',{'forge':problem,'budget':16,'ablate':disabled,'evaluation':True})
            c=s.get('certificate')
            replay=independently_accepts(problem,c['witness']) if c else None
            if c and not replay: raise AssertionError((tag,disabled))
            ablations.append({'case':tag,'disabled':disabled,'budget':16,'work':s['work'],
                              'status':s['status'],'wall_seconds':s['wall_seconds'],'independent_replay':replay})
    return {"scope":"Development controls only, not held-out or host evidence. Single-run inclusive local timing, not comparable tokens.", "cases":result,"paired_ablation":ablations}

if __name__=='__main__': print(json.dumps(run(),indent=2,sort_keys=True))
