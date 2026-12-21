"""Local exact microbenchmark, not a matched host comparison. Nothing is trained."""
from pathlib import Path
from time import perf_counter_ns
from statistics import median
import json,sys
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from frontier.forge.invent52 import term,discover

def multiply(A,B): return [[sum(a*b for a,b in zip(row,col)) for col in zip(*B)] for row in A]
def standard(A,index):
    # Exact integer general binary matrix power applied to one right-hand side.
    v=[[0],[0],[1]]
    while index:
        if index&1:v=multiply(A,v)
        index//=2
        if index:A=multiply(A,A)
    return [u[0] for u in v]

def run():
    A=[[1,1,1],[0,1,2],[0,0,1]]; x=[0,0,1]; ns=[10_000+31*i for i in range(21)]
    def new(n):
        d=discover(A,x,budget=10000)
        return list(map(int,term(A,x,d['certificate'],n,budget=10000)))
    base=lambda n:standard(A,n)
    timings={'candidate_from_scratch':[],'integer_binary_power_from_scratch':[]}
    for i,k in enumerate(ns):
        alg=[('candidate_from_scratch',new),('integer_binary_power_from_scratch',base)]
        for name,f in (alg if i%2==0 else alg[::-1]):
            t=perf_counter_ns(); ans=f(k); timings[name].append(perf_counter_ns()-t)
            # (z+k)^2 has coefficients k^2,2k,1.
            assert ans==[k*k,2*k,1]
    return {'case':'Exact translated quadratic coefficients; k=10,000+31i, i=0..20, alternating order',
            'median_ns':{key:median(xs) for key,xs in timings.items()},'timings_ns':timings,
            'comparable_host_calls':0,'host_tokens':None,
            'scope':'Cost includes synthesis and receipt checking for the candidate; conventional integer binary powering computes only the requested value. Local microbenchmark in a shared environment; no extrapolation.'}
if __name__=='__main__':print(json.dumps(run(),indent=2))
