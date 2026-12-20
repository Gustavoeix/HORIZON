from pathlib import Path
import gzip,json,re,unicodedata,collections,sqlite3,sys
root=Path(sys.argv[1])
papers=json.load(open('checkpoints/manifest-756.json'))
problems=json.load(open('science/problems.json'))
terms=['sylvester gallai|ordinary line','sperner|lubell|antichain','de bruijn erdos|compactness theorem','trace zero|traceless|commutator','dini','radon s theorem|radon partition','kraft|prefix free','bernstein|schroder','cycle lemma|ballot theorem','brouwer|sperner lemma','chevalley|warning theorem','ko rado|intersecting famil','burnside|solvable group','weierstrass','john s ellipsoid|john ellipsoid|inscribed ellipsoid','menger|disjoint paths','three series|kolmogorov','nowhere differentiable|baire category','four squares|four square','poincare recurrence|recurrence theorem','romanoff|prime plus a power','alternating series|consecutive primes','covering system','additive basis|additive bases','sidon','supersaturation|four cycles','uncountable chromatic|aleph','factorial series|irrationality','order type|order types','uncountable chromatic|aleph']
patterns=[re.compile(r'\b(?:'+t+(r'|erdos (?:problem )?'+p['id']+r'\b' if 'id' in p else '')+')') for p,t in zip(problems,terms)]
hits=[collections.defaultdict(set) for _ in patterns]
def scan(text,kind,key):
 s=re.sub('[^a-z0-9]+',' ',unicodedata.normalize('NFKD',text.lower()).encode('ascii','ignore').decode())
 for j,p in enumerate(patterns):
  if p.search(s):hits[j][kind].add(str(key))
missing=[];count=0
for p in papers:
 for f in p['files']:
  if not (root/f).is_file():missing.append(f);continue
  scan((root/f).read_text(errors='ignore'),'papers',p['id']);count+=1
db=sqlite3.connect(f'file:{root}/final.sqlite?mode=ro',uri=True)
ids=collections.defaultdict(list)
for i,(_,h,*_) in enumerate(json.load(gzip.open('checkpoints/756.json.gz'))['structural_traces']):ids[h].append(i)
for h,b in db.execute('select hash,body from blocks'):
 if h in ids:
  for i in ids.pop(h):scan(b,'traces',i)
for folder in ['tests','base/tests','examples','benchmarks','release','deep','grounding','semantic']:
 for f in Path(folder).rglob('*'):
  if f.suffix in ('.py','.md','.json','.gz','.jsonl'):
   scan((gzip.open(f,'rt').read() if f.suffix=='.gz' else f.read_text()),'artifacts',f)
out=dict(files=count,missing=missing,families=len({p['family'] for p in papers}),unmatched=sum(map(len,ids.values())),hits=[dict(case=j+1,pattern=p.pattern,**{k:sorted(v) for k,v in h.items()}) for j,(p,h) in enumerate(zip(patterns,hits))])
json.dump(out,open('science/screen.json','w'))
