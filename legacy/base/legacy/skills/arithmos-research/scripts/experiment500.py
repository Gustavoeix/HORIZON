"""Guarded strategy evolution and performance comparison. No self-editing,
no invented research rewards, no unvalidated policy deployment.
"""
import argparse,json,random
from pathlib import Path
import proofsearch as S
import search500 as DS
import invention500 as I
import supervisor500 as V


def check(config):
    S.keys(config,('policy','beam','rollouts'));S.need(config['policy'] in DS.POLICIES,'policy');S.integer(config['beam'],1,64,'beam');S.integer(config['rollouts'],1,64,'rollouts');return config

def evaluate(problems,config,steps=40):
    check(config);S.integer(steps,1,150,'steps');S.need(isinstance(problems,list) and 1<=len(problems)<=32,'test cap');rows=[]
    for p in problems:
        S.parse_problem(p);S.need(not p.get('exact_tasks'),'compare pure logic at equal expansion caps');r=DS.run(p,steps,policy=config['policy'],beam=config['beam'],rollouts=config['rollouts']);ok=r['status']=='proved' and S.verify(p,r['certificate'])['valid'];rows.append(dict(task=S.digest(p),proved=bool(ok),expanded=r['statistics']['expanded']))
    return dict(solved=sum(r['proved'] for r in rows),expansions=sum(r['expanded'] for r in rows),cases=rows,config=config)

def baseline(problems,steps):
    rows=[]
    for p in problems:
        r=S.run(p,steps=steps);rows.append(dict(task=S.digest(p),proved=r['status']=='proved' and S.verify(p,r['certificate'])['valid'],expanded=r['statistics']['expanded']))
    return dict(solved=sum(r['proved'] for r in rows),expansions=sum(r['expanded'] for r in rows),cases=rows)

def evolve(problems,holdout=2,generations=2,population=4,steps=40,seed=0):
    S.need(isinstance(problems,list) and 3<=len(problems)<=24,'fixture cap');S.integer(holdout,1,len(problems)-1,'holdout');S.integer(generations,1,4,'generations');S.integer(population,2,8,'population');S.integer(steps,1,100,'steps');S.need(len({S.digest(p) for p in problems})==len(problems),'duplicate encoded fixture');rng=random.Random(seed);train=problems[:-holdout];test=problems[-holdout:];pool=[dict(policy=DS.POLICIES[j%len(DS.POLICIES)],beam=8+4*j,rollouts=8) for j in range(population)];evaluated={};trace=[]
    def score(c):
        k=S.digest(c)
        if k not in evaluated:evaluated[k]=evaluate(train,c,steps)
        r=evaluated[k];return (-r['solved'],r['expansions'],k)
    for g in range(generations):
        pool.sort(key=score);elites=pool[:max(2,population//2)];trace.append(dict(generation=g,best=evaluated[S.digest(elites[0])],distinct_configs=len(evaluated)))
        if g+1<generations:
            nxt=list(elites)
            while len(nxt)<population:
                a,b=rng.sample(elites,2);c=dict(policy=a['policy'],beam=b['beam'],rollouts=a['rollouts']);k=rng.choice(list(c));c[k]=rng.choice(DS.POLICIES) if k=='policy' else max(1,min(64,c[k]+rng.choice((-4,4))));nxt.append(c)
            pool=nxt
    best=min(pool,key=score);validation=evaluate(test,best,steps);base=baseline(test,steps);return dict(best=best,training_generations=trace,configurations_evaluated=len(evaluated),heldout=validation,baseline=base,regression=validation['solved']<base['solved'],eligible=False,scope='Synthetic or explicitly supplied engineering fixtures only; no autonomous deployment or claims about new research solve rate.')

def tool_synthesis(variables,truth_table,method='cegis'):
    """Compile a finite mathematical specification into an executable
    declarative artifact. No generated source is evaluated."""
    S.need(method in ('cegis','decision_tree'),'unsupported synthesis method');r=I.cegis_boolean(variables,truth_table) if method=='cegis' else I.synthesize_boolean(variables,truth_table);return dict(method=method,spec_hash=S.digest([variables,truth_table]),result=r,scope='Verified finite Boolean tool only; no arbitrary algorithm or proof synthesis.')

def main():
    ops=dict(evaluate=evaluate,evolve=evolve,tool_synthesis=tool_synthesis);p=argparse.ArgumentParser();p.add_argument('op',choices=ops);p.add_argument('input');a=p.parse_args();print(S.canonical(ops[a.op](**json.loads(Path(a.input).read_text()))))
if __name__=='__main__':main()
