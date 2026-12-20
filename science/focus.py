import json,re,sys,collections,gzip,sqlite3,unicodedata
from pathlib import Path
root=Path(sys.argv[1])
b=json.load(open('science/screen.json'))
extra=[]
for folder in ['base/benchmarks','base/reports','reports']:
 for f in Path(folder).glob('*'):
  if f.is_file():
   s=re.sub('[^a-z0-9]+',' ',f.read_text(errors='ignore').lower())
   extra.extend([str(f),x['case']] for x in b['hits'] if re.search(x['pattern'],s))
db=sqlite3.connect(f'file:{root}/final.sqlite?mode=ro',uri=True)
keys={h for h, in db.execute('select hash from blocks')}
missing={h for _,h,*_ in json.load(gzip.open('checkpoints/756.json.gz'))['structural_traces'] if h not in keys}
for file in root.glob('*.sqlite'):
 if file.name=='final.sqlite':continue
 con=sqlite3.connect(f'file:{file}?mode=ro',uri=True)
 try:missing.difference_update(h for h, in con.execute('select hash from blocks'))
 except sqlite3.OperationalError:pass
# Narrow references in the first ten, excluding bibliographies where identifiable.
patterns=['sylvester gallai','lubell|yamamoto meshalkin|sperner s theorem','de bruijn erdos','trace zero.{0,180}commutator|commutator.{0,180}trace zero|traceless.{0,180}commutator','dini s theorem|dini theorem','radon partition|radon s theorem','kraft inequality|kraft mcmillan','cantor bernstein|schroeder bernstein|schroder bernstein','cycle lemma','brouwer.{0,30}fixed point']
hits=collections.defaultdict(list)
for p in json.load(open('checkpoints/manifest-756.json')):
 candidates=[i for i in range(10) if p['id'] in b['hits'][i].get('papers',[])]
 if not candidates:continue
 text=' '.join((root/f).read_text(errors='ignore') for f in p['files'] if 'bibliog' not in f.lower())
 s=re.sub('[^a-z0-9]+',' ',unicodedata.normalize('NFKD',text.lower()).encode('ascii','ignore').decode())
 for i in candidates:
  if re.search(patterns[i],s):hits[i+1].append(p['id'])
json.dump(dict(benchmarks=extra,unmatched_distinct=len(missing),first_ten=hits,patterns=patterns),open('science/focus.json','w'))
