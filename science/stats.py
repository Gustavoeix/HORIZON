from collections import Counter
import json,random,statistics as s
from science.run import arms
rows={(r['arm'],r['i']):r for r in map(json.loads,open('science/local.jsonl'))}
assert len(rows)==216
def ci(v):
 fam=[s.mean(v[j:j+4]) for j in range(0,24,4)]
 rng=random.Random(756)
 b=sorted(sum(rng.choices(fam,k=6))/6 for _ in range(10000))
 return [round(t,6) for t in (s.mean(v),b[249],b[9749])]
results={}
for arm in arms:
 a=[rows[arm,i] for i in range(24)]
 b=[rows['D',i] for i in range(24)]
 paired=list(zip(b,a))
 def yes(x):return int(x['status']=='conditional')
 results[arm]=dict(status=Counter(x['status'] for x in a),operators=Counter(o for x in a for r in x['routes'] for o in r),pairs=Counter(str(yes(x))+str(yes(y)) for x,y in paired),conditional=ci([yes(x)-yes(y) for x,y in paired]),changed_routes=sum(x['routes']!=y['routes'] for x,y in paired),**{k:[round(sum(x[k] for x in a),5),ci([x[k]-y[k] for x,y in paired])] for k in ['expanded','wall','cpu','obstacles','inv','lemmas']})
json.dump(results,open('science/stats.json','w'),indent=1)
