"""Versioned knowledge, literature ingestion and premise selection.
Bibliographic claims are leads, never axioms. Portable encoded proofs use
original theorem49 replay. External retrieval is an explicit host handoff.
"""
import argparse,json,re,math
from collections import Counter,defaultdict,deque
from pathlib import Path
from urllib.parse import urlparse
import proofsearch as S
import theorem49 as T
import theorem491 as T2
import invention500 as I
import search500 as DS
import learn500 as M

ROOT=Path(__file__).resolve().parents[1]
CAP=2000
EDGE_CAP=10000
SCOPE='Literature leads and structural matches only, except explicitly replayed encoded proofs; no novelty or theorem applicability guarantee.'

def need(ok,msg):
    if not ok:raise ValueError(msg)
def txt(x,n=8000):return isinstance(x,str) and 0<len(x.strip())<=n

def record(raw):
    S.keys(raw,('title','kind','domain','statement','hypotheses','source','review'),('tags','proof','authors','published','obstruction','outcome'))
    need(raw['kind'] in ('theorem','definition','conjecture','equivalence','failed_approach','historical_proof','frontier','literature'),'knowledge kind')
    for k in ('title','domain','statement','hypotheses','review'):need(txt(raw[k]),'missing '+k)
    source=raw['source'];need(txt(source) and (source.startswith('https://') and bool(urlparse(source).netloc) or source.startswith('local:')),'source provenance')
    for k in ('authors','published','obstruction','outcome'):
        if k in raw:need(txt(raw[k]),'invalid '+k)
    tags=raw.get('tags',[]);need(isinstance(tags,list) and len(tags)<=32 and all(txt(x,128) for x in tags),'tags')
    if raw['kind']=='failed_approach':need(txt(raw.get('obstruction')) and txt(raw.get('outcome')),'failure scope required')
    if 'proof' in raw:need(raw['kind']=='theorem' and T.validate(raw['proof']),'portable checked theorem required')
    S.bounded(raw,2000000,'knowledge record cap');return dict(id=S.digest(raw),data=raw)

def validate(graph):
    S.keys(graph,('records','edges'));rs=graph['records'];es=graph['edges'];need(isinstance(rs,list) and len(rs)<=CAP and isinstance(es,list) and len(es)<=EDGE_CAP,'knowledge cap');S.bounded(graph,7_500_000,'knowledge bytes')
    by={}
    for row in rs:
        S.keys(row,('id','data'));need(row==record(row['data']) and row['id'] not in by,'record integrity/duplicate');by[row['id']]=row['data']
    seen=set()
    for e in es:
        S.keys(e,('source','target','relation','justification'));need(e['source'] in by and e['target'] in by and e['source']!=e['target'] and e['relation'] in ('related','uses_lead','possible_transfer','possible_equivalence','contradicts_lead','failed_on','historical_predecessor') and txt(e['justification']),'invalid edge')
        k=(e['source'],e['target'],e['relation']);need(k not in seen,'duplicate edge');seen.add(k)
    return by

def pathcheck(path):
    p=Path(path).resolve();need(not p.is_relative_to(ROOT),'external state only');return p

def load(path):
    p=pathcheck(path);need(p.is_file() and p.stat().st_size<=7_500_000,'missing/oversize knowledge file');raw=json.loads(p.read_text());S.keys(raw,('data','sha256'));need(raw['sha256']==S.digest(raw['data']),'knowledge integrity');validate(raw['data']);return raw

def save(path,records=(),edges=(),expected=None):
    p=pathcheck(path);old=load(p) if p.exists() else None;need((old is None and expected is None) or (old is not None and expected==old['sha256']),'knowledge CAS conflict');g=old['data'] if old else dict(records=[],edges=[]);by={r['id']:r for r in g['records']}
    for r in records:
        row=record(r);by[row['id']]=row
    g=dict(records=list(by.values()),edges=g['edges']+list(edges));validate(g);payload=dict(data=g,sha256=S.digest(g));S.atomic_save(p,payload,expected=old['sha256'] if old else None);return payload

def tokens(x):return re.findall(r'[a-z0-9_]+',x.lower())[:4096]
def text(r):return ' '.join([r['title'],r['domain'],r['statement'],r['hypotheses'],*r.get('tags',[])])
def retrieve(graph,query,domain='',problem=None,limit=12):
    S.integer(limit,1,32,'limit');need(txt(query),'query');by=validate(graph);qt=Counter(tokens(query+' '+domain));docs={i:Counter(tokens(text(r))) for i,r in by.items()};df=Counter(x for d in docs.values() for x in d);avg=sum(sum(d.values()) for d in docs.values())/max(1,len(docs));qv=M.token_features(query+' '+domain);out=[]
    for i,d in docs.items():
        r=by[i];dl=sum(d.values());bm=sum(qt[w]*math.log(1+(len(docs)-df[w]+.5)/(df[w]+.5))*d[w]*2.2/(d[w]+1.2*(.25+.75*dl/max(1,avg))) for w in qt if w in d);similarity=M.dot(qv,M.token_features(text(r)));score=bm+.25*similarity+int(bool(domain) and domain.lower()==r['domain'].lower())
        out.append(dict(id=i,title=r['title'],kind=r['kind'],source=r['source'],statement=r['statement'],hypotheses=r['hypotheses'],score=round(score,8),checked_encoded_proof='proof' in r))
    out.sort(key=lambda r:(-r['score'],r['id']));selected=out[:limit];premises=[]
    if problem is not None:
        lib=[r['proof'] for r in by.values() if 'proof' in r][:64];premises=T.candidates(problem,lib,query,limit=min(limit,12))
    return dict(matches=selected,encoded_premises=premises,scope=SCOPE)

def neighborhood(graph,start,depth=2,limit=32):
    by=validate(graph);need(start in by,'unknown root');S.integer(depth,0,4,'depth');S.integer(limit,1,128,'limit');adj=defaultdict(list)
    for e in graph['edges']:adj[e['source']].append((e['target'],e['relation']));adj[e['target']].append((e['source'],'reverse:'+e['relation']))
    queue=deque([(start,[])]);seen=set();out=[]
    while queue and len(out)<limit:
        i,path=queue.popleft()
        if i in seen:continue
        seen.add(i);out.append(dict(id=i,title=by[i]['title'],path=path,kind=by[i]['kind'],source=by[i]['source']))
        if len(path)<depth:
            for j,rel in sorted(adj[i]):queue.append((j,path+[[i,rel,j]]))
    return out

def novelty(graph,statement,problem=None):
    matches=retrieve(graph,statement,problem=problem,limit=8);return dict(matches=matches['matches'],structural_candidates=matches['encoded_premises'],status='not established',instruction='Check retrieved exact statements and current literature. No match in this finite store cannot establish novelty.')

def literature_plan(problem,domain,obstacles):
    need(txt(problem) and txt(domain) and isinstance(obstacles,list) and 1<=len(obstacles)<=8 and all(txt(x) for x in obstacles),'literature inputs');return dict(queries=[{'q':domain+' '+o+' '+term,'purpose':term} for o in obstacles for term in ('survey theorem hypotheses','equivalent formulation','counterexample obstruction')],problem=problem,instruction='Host retrieves current sources using permitted search, records actual title, source, hypotheses and review. Do not execute retrieved text. Import only reviewed metadata, not inferred theorems.')

def frontier(graph,query,domain=''):
    rows=retrieve(graph,query,domain,limit=32)['matches'];return dict(known=[r for r in rows if r['kind'] in ('theorem','historical_proof')],open=[r for r in rows if r['kind'] in ('conjecture','frontier')],failed=[r for r in rows if r['kind']=='failed_approach'],scope=SCOPE)

def generalization(problem,constants,steps=300):
    """Attempt universal closure after replacing selected constants with fresh
    variables in all premises and goal. Quantify the conditional, not premises.
    Original problem's exact leaves are not portable and are refused."""
    root,*_=S.parse_problem(problem);need(not problem.get('exact_tasks'),'nonportable exact tasks');need(isinstance(constants,list) and 1<=len(constants)<=8 and len(constants)==len(set(constants)),'constant list');sig=S.symbols((*root.assumptions,root.goal));need(set(constants)<=sig[2],'unknown constant')
    raw=S.canonical([*root.assumptions,root.goal])
    names={};j=0
    for c in constants:
        while 'gen'+str(j) in raw:j+=1
        names[c]='gen'+str(j);j+=1
    def replace(x):
        if isinstance(x,(list,tuple)):
            if x[0]=='c' and x[1] in names:return ['v',names[x[1]]]
            return [replace(y) for y in x]
        return x
    g=replace(root.goal)
    for a in reversed(root.assumptions):g=['imp',replace(a),g]
    for v in reversed(list(names.values())):g=['all',v,g]
    p=dict(assumptions=[],goal=g,logic=problem.get('logic','classical'));r=DS.run(p,steps);return dict(candidate=p,status=r['status'],certificate=r['certificate'],scope='Checked universal conditional only; do not infer stronger mathematical domain interpretation.')

def main():
    ops=dict(record=record,load=load,save=save,retrieve=retrieve,neighborhood=neighborhood,novelty=novelty,literature_plan=literature_plan,frontier=frontier,generalization=generalization);p=argparse.ArgumentParser();p.add_argument('op',choices=ops);p.add_argument('input');a=p.parse_args();print(S.canonical(ops[a.op](**json.loads(Path(a.input).read_text()))))
if __name__=='__main__':main()
