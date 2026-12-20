import yaml,json,hashlib,urllib.request,re,concurrent.futures
rev='d1f24e8a56277eeeba6224a1bca763a4774d2f7a'
cat='7525dcb9f1d9f40a42aee188498dee783cf15984'
raw=urllib.request.urlopen(f'https://raw.githubusercontent.com/teorth/erdosproblems/{cat}/data/problems.yaml').read()
data=yaml.safe_load(raw)
def get(x):
 n=x['number']
 url=f'https://raw.githubusercontent.com/google-deepmind/formal-conjectures/{rev}/FormalConjectures/ErdosProblems/{n}.lean'
 try:r=urllib.request.urlopen(url,timeout=20).read()
 except OSError:return
 if 'research open' in r.decode():
  s=r.decode().split('research open')[0]
  return dict(id=n,statement=s.split('/--')[-1].split('-/')[0].strip(),url=url,status=x,sha=hashlib.sha256(r).hexdigest())
opts=[x for x in data if x['informal_status']['state']=='open' and x['formalized']['state']=='yes' and not x.get('forum',{}).get('proof_claims')]
with concurrent.futures.ThreadPoolExecutor(10) as ex:
 items=[r for r in ex.map(get,opts[:26]) if r]
json.dump(items,open('/tmp/options.json','w'))
print([(r['id'],r['statement'][:45]) for r in items])
