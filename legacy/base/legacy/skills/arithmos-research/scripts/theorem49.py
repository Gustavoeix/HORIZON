"""Theorem retrieval, proof-DAG extraction and proof-producing reuse.

Only replayed sequents become executable rules. A cited mathematical theorem
card is a lead, never a proof or an axiom. Consistent symbol renaming is a
logical signature interpretation, not a transfer of mathematical semantics.
"""
from collections import Counter,defaultdict
import json
from pathlib import Path
import re
import proofsearch as S

ROOT=Path(__file__).resolve().parents[1]
MAX_LIBRARY=64
MAX_BYTES=8_000_000
SCOPE='Encoded logical consequence only. Review original mathematical interpretation and sufficient lift.'

def need(v,msg):
    if not v:raise ValueError(msg)

def text(v):return isinstance(v,str) and 0<len(v.strip())<=4000

def pack(problem,certificate,source,review,tags=()):
    need(text(source) and text(review),'theorem provenance and review required')
    need(isinstance(tags,(list,tuple)) and len(tags)<=20 and all(text(t) and len(t)<=100 for t in tags),'invalid tags')
    root,logic,exact,_,sig=S.parse_problem(problem)
    # A proof with fixed exact atoms cannot in general be transported by a
    # logical symbol substitution. Keep those certificates in LOGOS/HERMES.
    need(not exact and not sig[3],'exact leaves are not portable library rules')
    need(S.verify(problem,certificate)['valid'],'theorem proof did not replay')
    data=dict(problem=problem,certificate=certificate,source=source,review=review,tags=sorted(set(tags)))
    return dict(data,id=S.digest(data))

def validate(record):
    S.keys(record,('problem','certificate','source','review','tags','id'))
    expected=pack(**{k:v for k,v in record.items() if k!='id'})
    need(expected==record,'theorem record mismatch');return record

def library(records):
    need(isinstance(records,list) and len(records)<=MAX_LIBRARY,'library cap');S.bounded(records,MAX_BYTES,'library byte cap')
    out=[validate(r) for r in records];need(len({r['id'] for r in out})==len(out),'duplicate library entry');return out

def load(path):
    p=Path(path);need(p.stat().st_size<=MAX_BYTES,'library too large')
    doc=json.loads(p.read_text());S.keys(doc,('data','sha256'));need(S.digest(doc['data'])==doc['sha256'],'library seal mismatch')
    return library(doc['data'])

def save(path,records,expected=None):
    p=Path(path).resolve();need(not p.is_relative_to(ROOT),'library must be external to immutable package')
    data=library(records);doc=dict(data=data,sha256=S.digest(data));S.atomic_save(p,doc,expected);return doc['sha256']

def rule(problem):
    root,_,_,_,_=S.parse_problem(problem)
    g=root.goal
    for a in reversed(root.assumptions):g=('imp',a,g)
    return g

def head(f):
    # Alpha-normalized pattern, with quantifiers stripped only for retrieval.
    # Application itself never strips a binder without a checked proof.
    while f[0] in ('all','imp'):f=f[2]
    return f

def label(kind,name,arity):return f'{kind}:{arity}:{name}'

def signature(fs):
    ps,fn,cs,ex=S.symbols(fs)
    return {label('atom',k,v) for k,v in ps.items()}|{label('f',k,v) for k,v in fn.items()}|{label('c',k,0) for k in cs}

def tokens(t):return set(re.findall(r'[a-z0-9]+',t.lower()))

def bind(mapping,k,v):
    if k in mapping:return mapping[k]==v
    mapping[k]=v;return True

def match(pattern,target,mapping,wild,bound=()):
    """Consistent alpha-aware structural matching for premise retrieval.
    Wildcards from stripped leading universal quantifiers are advisory only.
    Bound variables under matched binders must correspond lexically.
    """
    k=pattern[0];h=target[0]
    if k=='v':
        v=pattern[1]
        for old,new in reversed(bound):
            if v==old:return target==('v',new)
        if v in wild:return wild[v]==target
        wild[v]=target;return h in ('v','c','f')
    if k!=h or len(pattern)!=len(target):return False
    if k in ('atom','f','c'):
        arity=0 if k=='c' else len(pattern)-2
        if not bind(mapping,label(k,pattern[1],arity),target[1]):return False
        return all(match(a,b,mapping,wild,bound) for a,b in zip(pattern[2:],target[2:]))
    if k in ('all','ex'):
        return match(pattern[2],target[2],mapping,wild,(*bound,(pattern[1],target[1])))
    if k in ('imp','and','or','eq'):return all(match(a,b,mapping,wild,bound) for a,b in zip(pattern[1:],target[1:]))
    return pattern==target

def rename(f,mapping):
    k=f[0]
    if k in ('atom','f','c'):
        arity=0 if k=='c' else len(f)-2
        return (k,mapping.get(label(k,f[1],arity),f[1]),*(rename(t,mapping) for t in f[2:]))
    if k in ('all','ex'):return (k,f[1],rename(f[2],mapping))
    if k in ('imp','and','or','eq'):return (k,*(rename(t,mapping) for t in f[1:]))
    return f

def check_mapping(record,mapping):
    need(isinstance(mapping,dict),'invalid symbol map')
    f=rule(record['problem']);need(set(mapping)<=signature([f]),'unknown source symbol')
    for val in mapping.values():S.name(val)
    out=rename(f,mapping);S.symbols([out]);return out

def candidates(problem,records,query='',limit=12):
    """Indexed structural retrieval. Premise coverage is a heuristic, not proof."""
    S.integer(limit,1,32,'retrieval limit');root,logic,exact,_,_=S.parse_problem(problem)
    q=tokens(query);records=library(records)
    target_forms=list(S.subformulas(root.goal));available=list(root.assumptions)
    # Limit target indexing and candidate variants deterministically.
    out=[];seen=set();goal_sig=signature([root.goal]);ctx_sig=signature(available)
    for record in records:
        source=record['problem'];_,src_logic,_,_,_=S.parse_problem(source)
        if logic=='intuitionistic' and src_logic!='intuitionistic':continue
        r=rule(source);rh=head(r);variants=[{}]
        sr,_,_,_,_=S.parse_problem(source)
        # Match entire conclusions first, then their goal-directed heads.
        for target in target_forms[:64]:
            for pattern,actual in ((sr.goal,target),(head(sr.goal),head(target))):
                m={}
                if match(pattern,actual,m,{}):variants.append(m)
        # A bounded beam accumulates compatible mappings across multiple
        # premises. Unmatched premises are never removed from the rule.
        def dedup(xs):
            return list({S.canonical(x):x for x in xs}.values())
        def merit(m):
            return (sum(root.has(rename(a,m)) for a in sr.assumptions),
                    int(S.alpha_key(rename(sr.goal,m))==S.alpha_key(root.goal)),len(m))
        variants=sorted(dedup(variants),key=lambda m:(merit(m),S.canonical(m)),reverse=True)[:32]
        for prem in sr.assumptions[:8]:
            pool=list(variants)
            for base in variants:
                for avail in available[:16]:
                    for pat,act in ((prem,avail),(head(prem),head(avail))):
                        m=dict(base)
                        if match(pat,act,m,{}):pool.append(m)
            variants=sorted(dedup(pool),key=lambda m:(merit(m),S.canonical(m)),reverse=True)[:32]
        for mapping in variants[:32]:
            try:
                f=check_mapping(record,mapping);S.symbols([*root.assumptions,root.goal,f])
            except ValueError:continue
            key=(record['id'],S.canonical(f))
            if key in seen or root.has(f):continue
            seen.add(key);sig=signature([f]);premises=[rename(a,mapping) for a in sr.assumptions];covered=sum(root.has(a) for a in premises)
            aligned=head(f)==head(root.goal) or S.alpha_key(f)==S.alpha_key(root.goal)
            same_head=head(f)[0:2]==head(root.goal)[0:2]
            overlap=len(sig&goal_sig);ctx=len(sig&ctx_sig);tag_overlap=len(q&tokens(' '.join(record['tags'])+' '+record['source']))
            score=20*aligned+7*same_head+4*covered+3*overlap+ctx+tag_overlap-len(mapping)-S.size(f)/1000
            # No connection at all: never fill context with arbitrary rules.
            if not (aligned or same_head or overlap or tag_overlap):continue
            out.append(dict(record=record['id'],mapping=mapping,formula=f,score=score,matched_premises=covered,premise_count=len(premises),source=record['source']))
    return sorted(out,key=lambda a:(-a['score'],a['record'],S.canonical(a['mapping'])))[:limit]

def augmented(problem,rules):
    out=dict(problem);out['assumptions']=[*problem['assumptions'],*rules];S.parse_problem(out);return out

def verify_application(problem,cert):
    """Replay original theorem proofs, uniform symbol maps, and final sequent.
    Discharge imported conditional theorems by implication introduction (meta
    cut); no externally cited theorem is silently appended as an assumption."""
    try:
        S.bounded(cert,MAX_BYTES,'application certificate too large');S.keys(cert,('problem','imports','proof'))
        need(cert['problem']==S.digest(problem),'application task mismatch');_,logic,_,_,_=S.parse_problem(problem)
        need(isinstance(cert['imports'],list) and len(cert['imports'])<=8,'too many imports')
        rules=[];ids=set()
        for item in cert['imports']:
            S.keys(item,('record','mapping'));r=validate(item['record']);_,src_logic,_,_,_=S.parse_problem(r['problem'])
            need(logic=='classical' or src_logic=='intuitionistic','logic mismatch')
            f=check_mapping(r,item['mapping']);key=S.canonical(f);need(key not in ids,'duplicate imported rule');ids.add(key);rules.append(f)
        p=augmented(problem,rules);v=S.verify(p,cert['proof']);need(v['valid'],'final proof failed: '+str(v.get('reason','')))
        return dict(valid=True,imports=len(rules),steps=v['steps'],scope=SCOPE)
    except (ValueError,TypeError,KeyError,IndexError,RecursionError) as e:return dict(valid=False,reason=str(e),scope=SCOPE)

def search(problem,records,steps=300,query='',max_rules=4):
    S.integer(steps,1,4000,'total expansion budget');S.integer(max_rules,1,8,'import cap')
    rec=library(records);byid={r['id']:r for r in rec};ranking=candidates(problem,rec,query);remaining=steps;attempts=[]
    # Try direct proof first, then independent one-rule and combined routes.
    portfolios=[[]]+[[x] for x in ranking[:max_rules]]
    if len(ranking)>=2:portfolios.append(ranking[:max_rules])
    for i,group in enumerate(portfolios):
        if remaining<=0:break
        unique={S.canonical(x['formula']):x for x in group};group=list(unique.values())
        try:p=augmented(problem,[x['formula'] for x in group])
        except ValueError:continue
        cap=max(1,remaining//(len(portfolios)-i));r=S.run(p,steps=cap);used=r['statistics']['expanded'];remaining-=used
        attempts.append(dict(rules=[x['record'] for x in group],expanded=used,status=r['status'],frontier=r['frontier']))
        if r['status']=='proved':
            cert=dict(problem=S.digest(problem),imports=[dict(record=byid[x['record']],mapping=x['mapping']) for x in group],proof=r['certificate'])
            v=verify_application(problem,cert);need(v['valid'],'application replay failed: '+str(v))
            return dict(status='proved',certificate=cert,verification=v,ranking=ranking,attempts=attempts,expansions=steps-remaining,scope=SCOPE)
    return dict(status='unknown',certificate=None,ranking=ranking,attempts=attempts,expansions=steps-remaining,scope=SCOPE)

def extract(problem,certificate,source,review,limit=12):
    """Mine independently replayable subproofs from an audited encoded DAG.
    Filter local eigenconstants, preserve assumptions and drop unreachable steps.
    A failed replay is simply not exported. Exact leaves remain in LOGOS."""
    S.integer(limit,1,32,'lemma extraction limit');need(text(source) and text(review),'provenance required')
    need(S.verify(problem,certificate)['valid'],'parent proof invalid')
    nodes=certificate['nodes'];out=[];seen=set()
    for i in reversed(range(len(nodes))):
        if len(out)>=limit:break
        row=nodes[i];seq=row['sequent']
        try:
            sequent=S.read_sequent(seq);sig=S.symbols([*sequent.assumptions,sequent.goal])
            if sig[3] or any(x.startswith('$') for x in sig[2]):continue
            if sequent.has(sequent.goal) or sequent.goal==('true',):continue
            reach=set();stack=[i]
            while stack:
                j=stack.pop()
                if j not in reach:reach.add(j);stack.extend(nodes[j]['premises'])
            order=sorted(reach);idx={j:k for k,j in enumerate(order)}
            sub=dict(assumptions=list(sequent.assumptions),goal=sequent.goal,logic=problem.get('logic','classical'))
            if 'limits' in problem:sub['limits']=problem['limits']
            cert=dict(version=S.VERSION,problem=S.digest(sub),nodes=[dict(nodes[j],premises=[idx[k] for k in nodes[j]['premises']]) for j in order],root=len(order)-1)
            # JSON normalization is required for durable equality checks.
            sub,cert=json.loads(S.canonical([sub,cert]));key=S.digest(sub)
            if key in seen:continue
            rec=pack(sub,cert,source,review,['extracted','proof-dag']);seen.add(key);out.append(rec)
        except (ValueError,KeyError,TypeError,IndexError):continue
    return out


def knowledge(query,domain='',limit=6):
    """Literature leads; never executable theorem premises."""
    S.integer(limit,1,20,'knowledge limit');rows=json.loads((ROOT/'assets/knowledge49.json').read_text());q=tokens(query+' '+domain)
    out=[]
    for r in rows:
        score=4*len(q&tokens(' '.join(r['tags'])))+len(q&tokens(r['title']+' '+r['hypotheses']+' '+r['conclusion']))
        if score:out.append(dict(r,score=score,status='literature lead; hypotheses and source must be checked before application'))
    return sorted(out,key=lambda r:(-r['score'],r['id']))[:limit]
