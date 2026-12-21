"""Durable bounded mathematical swarm. Virtual states, not model instances.
SQLite is an external single-host transactional blackboard. No network, model
calls, arbitrary code, or automatic HERMES events. A daemon is explicit CLI only.
"""
import argparse
from concurrent.futures import ThreadPoolExecutor
from contextlib import contextmanager
import json
import sqlite3
import subprocess
import sys
import time
from pathlib import Path
import aion
import proofsearch as S
import research49 as R

ROOT=Path(__file__).resolve().parents[1]
MAX_STATES=10000
MAX_BATCH=1000
MAX_STATE_BYTES=200000
MAX_STORED_BYTES=120_000_000
SCOPE='Virtual mathematical states; verified encoded results only. Original proof lift and AION audit required.'

def need(ok,msg):
    if not ok:raise ValueError(msg)

def dbpath(path):
    p=Path(path).resolve();need(not p.is_relative_to(ROOT),'database must be outside plugin');return p

@contextmanager
def connect(path):
    p=dbpath(path);need(p.is_file(),'HIVE not initialized')
    c=sqlite3.connect(p,timeout=10,isolation_level=None);c.row_factory=sqlite3.Row
    c.execute('PRAGMA foreign_keys=ON');c.execute('PRAGMA trusted_schema=OFF')
    try:yield c
    finally:c.close()

@contextmanager
def transaction(c):
    c.execute('BEGIN IMMEDIATE')
    try:yield;c.execute('COMMIT')
    except BaseException:c.execute('ROLLBACK');raise

def jsonget(c,key):
    row=c.execute('SELECT value FROM meta WHERE key=?',(key,)).fetchone();need(row is not None,'missing HIVE metadata');return json.loads(row[0])

def jsonput(c,key,value):
    c.execute('INSERT INTO meta VALUES(?,?) ON CONFLICT(key) DO UPDATE SET value=excluded.value',(key,S.canonical(value)))

def live(case,original,parent):
    d=aion.control(case,original,'Arithmos Persistence Status')['data'];need(d['packet']['sha256']==parent,'stale HERMES parent')
    left=min(d['limit'],d.get('checkpoint_limit') or d['limit'])-d['actions'];p=d['packet']['state']
    need(d['status']=='active' and p['phase'] in ('THEORY','REVIEW') and left>1 and p['total']>sum(p['spent'].values()),'inactive mission or final audit reserve')
    return left

def init(path,case,original,parent,work=3600000,expansions=4000,attempts=120):
    live(case,original,parent);S.integer(work,100,3600000,'work');S.integer(expansions,1,4000,'expansions');S.integer(attempts,1,120,'attempts')
    p=dbpath(path);p.parent.mkdir(parents=True,exist_ok=True)
    # Exclusive creation: a resume never silently resets a population or budget.
    with p.open('xb'):pass
    c=sqlite3.connect(p,isolation_level=None)
    try:
        c.executescript('''PRAGMA journal_mode=WAL; PRAGMA foreign_keys=ON;
        CREATE TABLE meta(key TEXT PRIMARY KEY,value TEXT NOT NULL);
        CREATE TABLE states(id TEXT PRIMARY KEY,signature TEXT UNIQUE NOT NULL,spec TEXT NOT NULL,
          parent TEXT NOT NULL, status TEXT NOT NULL CHECK(status IN ('pending','running','proved','refuted','invariants','unknown','error','interrupted')),
          work INTEGER NOT NULL DEFAULT 0,expansions INTEGER NOT NULL DEFAULT 0,
          result TEXT, revision INTEGER NOT NULL DEFAULT 0);
        CREATE TABLE deps(child TEXT REFERENCES states(id),parent TEXT REFERENCES states(id),PRIMARY KEY(child,parent));
        CREATE INDEX deps_parent ON deps(parent);
        CREATE TABLE events(seq INTEGER PRIMARY KEY,kind TEXT NOT NULL,agent TEXT,body TEXT NOT NULL,previous TEXT NOT NULL,digest TEXT NOT NULL);
        CREATE INDEX state_status ON states(status);
        ''')
        with transaction(c):
            jsonput(c,'lock',dict(version=1,case=str(Path(case).resolve()),original=S.digest(original),parent=parent,initial_actions=aion.load(case,original)['data']['actions'],caps=dict(work=work,expansions=expansions,attempts=attempts)))
            jsonput(c,'actions_at_parent',aion.load(case,original)['data']['actions']);jsonput(c,'spent',dict(work=0,expansions=0,attempts=0));jsonput(c,'bytes',0);event(c,'init',None,jsonget(c,'lock'))
    finally:c.close()
    return status(path)

def event(c,kind,agent,body):
    old=c.execute('SELECT seq,digest FROM events ORDER BY seq DESC LIMIT 1').fetchone();n=old[0]+1 if old else 1;prev=old[1] if old else '0'*64
    row=dict(seq=n,kind=kind,agent=agent,body=body,previous=prev);h=S.digest(row)
    c.execute('INSERT INTO events VALUES(?,?,?,?,?,?)',(n,kind,agent,S.canonical(body),prev,h));return h

def locked(c,case,original,parent):
    lock=jsonget(c,'lock');need(lock['case']==str(Path(case).resolve()) and lock['original']==S.digest(original) and lock['parent']==parent,'HIVE mission mismatch')
    return live(case,original,parent)

def spec(row):
    S.keys(row,('id','engine','hypotheses','strategy','translation','lift','depends_on'),('priority','group','failures','parent_state'))
    S.name(row['id']);R.envelope(row['engine']);need(isinstance(row['hypotheses'],list) and len(row['hypotheses'])<=64 and all(R.desc(x) for x in row['hypotheses']),'explicit hypotheses list')
    for k in ('strategy','translation','lift'):need(R.desc(row[k]),'missing '+k)
    need(isinstance(row['depends_on'],list) and len(row['depends_on'])<=64 and len(set(row['depends_on']))==len(row['depends_on']),'invalid dependencies')
    for x in row['depends_on']:S.name(x)
    S.integer(row.get('priority',1),1,100,'priority');S.integer(row.get('group',0),0,99,'group');need(isinstance(row.get('failures',[]),list) and len(row.get('failures',[]))<=32 and all(R.desc(x) for x in row.get('failures',[])),'failure history')
    if 'parent_state' in row:S.name(row['parent_state'])
    S.bounded(row,MAX_STATE_BYTES,'state size cap')
    return S.digest({k:row[k] for k in ('engine','hypotheses','translation','lift','depends_on')})

def add(path,case,original,parent,states):
    need(isinstance(states,list) and 1<=len(states)<=MAX_BATCH,'batch cap');prepared=[(r,spec(r)) for r in states]
    for row,_ in prepared:allocation(row['engine'])
    with connect(path) as c,transaction(c):
        locked(c,case,original,parent);count=c.execute('SELECT count(*) FROM states').fetchone()[0];nbytes=jsonget(c,'bytes');added=[];dups=[]
        for row,rawsig in prepared:
            sig=S.digest([parent,rawsig]);duplicate=c.execute('SELECT id FROM states WHERE signature=?',(sig,)).fetchone()
            if duplicate:dups.append(dict(id=row['id'],equivalent=duplicate[0]));continue
            need(count<MAX_STATES,'population cap')
            # Insertion order is a topological order, so dependencies cannot cycle.
            for p in row['depends_on']:
                dep=c.execute('SELECT parent FROM states WHERE id=?',(p,)).fetchone();need(dep is not None and dep[0]==parent,'unknown/forward/stale dependency')
            if 'parent_state' in row:need(c.execute('SELECT 1 FROM states WHERE id=?',(row['parent_state'],)).fetchone() is not None,'unknown parent state')
            raw=S.canonical(row);nbytes+=len(raw.encode());need(nbytes<=MAX_STORED_BYTES,'storage budget')
            c.execute('INSERT INTO states(id,signature,spec,parent,status) VALUES(?,?,?,?,?)',(row['id'],sig,raw,parent,'pending'))
            c.executemany('INSERT INTO deps VALUES(?,?)',[(row['id'],p) for p in row['depends_on']]);count+=1;added.append(row['id'])
            event(c,'add',row['id'],dict(signature=sig,spec_hash=S.digest(row),parent=parent))
        jsonput(c,'bytes',nbytes);locked(c,case,original,parent)
    return dict(added=added,duplicates=dups,population=count)

def allocation(engine):
    kind=R.envelope(engine)
    if kind in ('logic','theorem','theorem_chain'):
        limits=S.parse_problem(engine['task'])[3];steps=engine.get('steps',300)
        # Reserve a worst-case exact-leaf allocation for each possible search.
        # Theorem engine may launch multiple attempts; require no exact leaves there.
        if kind!='logic':need(not engine['task'].get('exact_tasks'),'HIVE theorem routes with exact leaves must use separate bounded logic tasks')
        return (limits['exact_work'] if engine['task'].get('exact_tasks') else 0,steps)
    return (engine.get('work',180000),0)

def reserve(path,case,original,parent,limit):
    S.integer(limit,1,8,'worker slice')
    with connect(path) as c,transaction(c):
        locked(c,case,original,parent);caps=jsonget(c,'lock')['caps'];spent=jsonget(c,'spent');out=[];limit=min(limit,max(0,8-c.execute("SELECT count(*) FROM states WHERE status='running'").fetchone()[0]))
        # Round-robin group allocation, then priority, then stable id. Only
        # scheduling dependencies; mathematical reuse must be separately verified.
        rows=c.execute("""SELECT s.* FROM states s WHERE s.status='pending' AND s.parent=? AND NOT EXISTS
          (SELECT 1 FROM deps d JOIN states p ON p.id=d.parent WHERE d.child=s.id AND p.status!='proved')""",(parent,)).fetchall()
        group_counts={}
        for r in c.execute("SELECT spec FROM states WHERE status!='pending'"):
            g=json.loads(r[0]).get('group',0);group_counts[g]=group_counts.get(g,0)+1
        pool=[(r,json.loads(r['spec'])) for r in rows]
        while pool and len(out)<limit and spent['attempts']<caps['attempts']:
            pool.sort(key=lambda pair:(group_counts.get(pair[1].get('group',0),0),-pair[1].get('priority',1),pair[0]['id']))
            r,t=pool.pop(0);w,e=allocation(t['engine'])
            if spent['work']+w>caps['work'] or spent['expansions']+e>caps['expansions']:continue
            spent['attempts']+=1;spent['work']+=w;spent['expansions']+=e
            c.execute("UPDATE states SET status='running',work=?,expansions=?,revision=revision+1 WHERE id=?",(w,e,r['id']))
            event(c,'reserve',r['id'],dict(work=w,expansions=e,revision=r['revision']+1));group=t.get('group',0);group_counts[group]=group_counts.get(group,0)+1
            out.append(dict(id=r['id'],engine=t['engine'],revision=r['revision']+1))
        jsonput(c,'spent',spent);locked(c,case,original,parent);return out

def worker(engine):
    # Only fixed local trusted worker entry; no user-supplied scripts/commands.
    try:
        w,e=allocation(engine)
        if engine['kind']=='logic':
            import search500
            r=search500.run(engine['task'],e)
        else:r=R.execute(engine,e or w)
        claim=r['status'];cert=r.get('certificate')
        if claim in ('proved','refuted','invariants'):
            need(cert is not None and R.verify(engine,cert,claim)['valid'],'worker certificate invalid')
            return dict(status=claim,certificate=cert)
        return dict(status='unknown',reason=str(r.get('reason','bounded search inconclusive'))[:1000])
    except Exception as exc:return dict(status='error',reason=(type(exc).__name__+': '+str(exc))[:1000])

def isolated(job,timeout):
    try:
        p=subprocess.run([sys.executable,str(Path(__file__).resolve()),'worker'],input=S.canonical(job['engine']),text=True,capture_output=True,timeout=timeout)
        if p.returncode:return dict(status='error',reason='isolated worker failure')
        need(len(p.stdout.encode())<=4_000_000,'worker result cap');return json.loads(p.stdout)
    except (subprocess.TimeoutExpired,ValueError,OSError):return dict(status='error',reason='worker timeout or invalid output; allocation charged')

def complete(path,case,original,parent,job,result):
    with connect(path) as c,transaction(c):
        locked(c,case,original,parent);r=c.execute('SELECT * FROM states WHERE id=?',(job['id'],)).fetchone();need(r is not None and r['status']=='running' and r['parent']==parent and r['revision']==job['revision'],'stale worker')
        engine=json.loads(r['spec'])['engine'];need(S.digest(engine)==S.digest(job['engine']),'worker task mismatch');claim=result.get('status')
        need(claim in ('proved','refuted','invariants','unknown','error'),'invalid result status')
        if claim in ('proved','refuted','invariants'):need(R.verify(engine,result['certificate'],claim)['valid'],'result replay failed')
        else:need('certificate' not in result,'unverified certificate')
        raw=S.canonical(result);nbytes=jsonget(c,'bytes')+len(raw.encode());need(nbytes<=MAX_STORED_BYTES,'result storage cap')
        c.execute('UPDATE states SET status=?,result=? WHERE id=?',(claim,raw,job['id']));event(c,'complete',job['id'],dict(status=claim,result_hash=S.digest(result)));jsonput(c,'bytes',nbytes)

def run(path,case,original,parent,workers=1,timeout=20):
    S.integer(workers,1,8,'workers');S.integer(timeout,1,90,'worker timeout');jobs=reserve(path,case,original,parent,workers)
    if jobs:
        with ThreadPoolExecutor(max_workers=workers) as pool:results=list(pool.map(lambda j:isolated(j,timeout),jobs))
        for j,r in zip(jobs,results):complete(path,case,original,parent,j,r)
    return dict(executed=len(jobs),results=[dict(id=j['id'],status=r['status']) for j,r in zip(jobs,results)] if jobs else [],state=status(path))

def interrupt(path,case,original,parent):
    # Operator must establish no running writer; no refund or retry of reserved work.
    with connect(path) as c,transaction(c):
        lock=jsonget(c,'lock');aion.load(case,original);need(lock['case']==str(Path(case).resolve()) and lock['original']==S.digest(original) and lock['parent']==parent,'wrong recovery lock');ids=[r[0] for r in c.execute("SELECT id FROM states WHERE status='running'")]
        for x in ids:
            c.execute("UPDATE states SET status='interrupted',revision=revision+1 WHERE id=?",(x,));event(c,'interrupt',x,dict(reason='operator recovery, budget retained'))
    return status(path)

def status(path):
    with connect(path) as c:
        counts=dict(c.execute('SELECT status,count(*) FROM states GROUP BY status').fetchall());lock=jsonget(c,'lock');sp=jsonget(c,'spent');last=c.execute('SELECT seq,digest FROM events ORDER BY seq DESC LIMIT 1').fetchone()
        current=dict(c.execute('SELECT status,count(*) FROM states WHERE parent=? GROUP BY status',(lock['parent'],)).fetchall());return dict(population=sum(counts.values()),capacity=MAX_STATES,counts=counts,current_counts=current,archived=sum(counts.values())-sum(current.values()),spent=sp,caps=lock['caps'],parent=lock['parent'],journal_events=last[0],head=last[1],scope=SCOPE)

def inspect(path,id):
    with connect(path) as c:
        r=c.execute('SELECT * FROM states WHERE id=?',(id,)).fetchone();need(r is not None,'unknown state')
        history=[dict(kind=x[0],body=json.loads(x[1])) for x in c.execute('SELECT kind,body FROM events WHERE agent=? ORDER BY seq',(id,))]
        return dict(spec=json.loads(r['spec']),parent=r['parent'],status=r['status'],result=json.loads(r['result']) if r['result'] else None,history=history)

def evidence(path,case,original,parent,ids,proposal_id):
    need(isinstance(ids,list) and 1<=len(ids)<=3,'evidence cap');out=[]
    with connect(path) as c:
        locked(c,case,original,parent)
        for id in ids:
            r=c.execute('SELECT * FROM states WHERE id=?',(id,)).fetchone();need(r is not None and r['parent']==parent and r['status'] in ('proved','refuted','invariants'),'state has no current-parent verified result')
            s=json.loads(r['spec']);res=json.loads(r['result']);need(res['status']==r['status'] and R.verify(s['engine'],res['certificate'],res['status'])['valid'],'certificate replay failed')
            out.append(dict(parent=parent,proposal_id=proposal_id,engine=s['engine'],claim=res['status'],certificate=res['certificate'],translation=s['translation'],lift=s['lift']))
    return out

def audit(path):
    """Replay event chain, state hashes, accounting, proof certificates. Hashes
    detect inconsistency, not authentication against an attacker rewriting DB."""
    with connect(path) as c:
        c.execute('BEGIN');expected={};initial_lock=None;current_parent=None;actions_at_parent=None;prev='0'*64;spent=dict(work=0,expansions=0,attempts=0);count=0
        for row in c.execute('SELECT * FROM events ORDER BY seq'):
            count+=1;body=json.loads(row['body']);kind=row['kind'];i=row['agent'];need(row['seq']==count and row['previous']==prev,'broken event chain')
            need(row['digest']==S.digest(dict(seq=count,kind=kind,agent=i,body=body,previous=prev)),'event digest mismatch');prev=row['digest']
            if kind=='init':
                need(count==1,'bad initial lock');initial_lock=dict(body);current_parent=body['parent'];actions_at_parent=body['initial_actions']
            elif kind=='rebind':
                need(body['previous']==current_parent and not any(v['status']=='running' for v in expected.values()),'invalid parent transition');need(type(body['actions']) is int and body['actions']>actions_at_parent,'nonadvancing parent');current_parent=body['parent'];actions_at_parent=body['actions']
            elif kind=='add':need(i not in expected,'duplicate add');need(body['parent']==current_parent,'state created on stale parent');stored=c.execute('SELECT spec FROM states WHERE id=?',(i,)).fetchone();need(stored is not None,'missing state');data=json.loads(stored[0]);need(all(y in expected and expected[y]['parent']==current_parent for y in data['depends_on']),'invalid dependency order');expected[i]=dict(status='pending',parent=current_parent,spec_hash=body['spec_hash'],signature=body['signature'],work=0,expansions=0)
            elif kind=='reserve':
                x=expected[i];need(x['status']=='pending' and x['parent']==current_parent,'invalid reservation');deps=json.loads(c.execute('SELECT spec FROM states WHERE id=?',(i,)).fetchone()[0])['depends_on'];need(all(expected[y]['status']=='proved' for y in deps),'reservation before prerequisite');x.update(status='running',work=body['work'],expansions=body['expansions']);spent['attempts']+=1;spent['work']+=body['work'];spent['expansions']+=body['expansions']
            elif kind=='complete':need(expected[i]['status']=='running','invalid completion');expected[i].update(status=body['status'],result_hash=body['result_hash'])
            elif kind=='interrupt':need(expected[i]['status']=='running','invalid interruption');expected[i]['status']='interrupted'
            else:raise ValueError('unknown journal event')
        need(initial_lock is not None and dict(initial_lock,parent=current_parent)==jsonget(c,'lock') and actions_at_parent==jsonget(c,'actions_at_parent'),'lock mismatch');need(count>0 and len(expected)<=MAX_STATES and spent==jsonget(c,'spent') and all(spent[k]<=jsonget(c,'lock')['caps'][k] for k in spent),'accounting mismatch')
        verified=0;storage=0
        for r in c.execute('SELECT * FROM states'):
            x=expected.pop(r['id']);s=json.loads(r['spec']);storage+=len(r['spec'].encode());need(S.digest(s)==x['spec_hash'] and S.digest([r['parent'],spec(s)])==r['signature']==x['signature'] and r['parent']==x['parent'],'state binding mismatch');need(r['status']==x['status'] and r['work']==x['work'] and r['expansions']==x['expansions'],'state accounting mismatch')
            actual_deps=[z[0] for z in c.execute('SELECT parent FROM deps WHERE child=? ORDER BY parent',(r['id'],))];need(actual_deps==sorted(s['depends_on']),'dependency mismatch')
            if r['status']!='pending':need(allocation(s['engine'])==(r['work'],r['expansions']),'allocation mismatch')
            if r['result']:
                storage+=len(r['result'].encode());res=json.loads(r['result']);need(S.digest(res)==x.get('result_hash') and res['status']==r['status'],'result mismatch')
                if r['status'] in ('proved','refuted','invariants'):need(R.verify(s['engine'],res['certificate'],res['status'])['valid'],'invalid certificate');verified+=1
            else:need('result_hash' not in x,'missing result')
        need(not expected and storage==jsonget(c,'bytes') and storage<=MAX_STORED_BYTES,'storage mismatch')
        return dict(valid=True,events=count,certificates=verified,spent=spent,head=prev,scope=SCOPE)

def rebind(path,case,original,parent):
    """Move to an actually advanced HERMES parent, without renewing budgets.
    Old evidence remains archive-only; resubmit an explicitly reviewed task
    on the new parent. No old pending route can execute automatically."""
    live(case,original,parent);d=aion.load(case,original)['data']
    with connect(path) as c,transaction(c):
        lock=jsonget(c,'lock');need(lock['case']==str(Path(case).resolve()) and lock['original']==S.digest(original),'wrong mission')
        need(parent!=lock['parent'] and d['actions']>jsonget(c,'actions_at_parent'),'parent has not advanced')
        need(c.execute("SELECT count(*) FROM states WHERE status='running'").fetchone()[0]==0,'running allocations must be recovered before rebind')
        event(c,'rebind',None,dict(previous=lock['parent'],parent=parent,actions=d['actions']));lock['parent']=parent;jsonput(c,'lock',lock);jsonput(c,'actions_at_parent',d['actions']);live(case,original,parent)
    return status(path)

def daemon(path,case,original,parent,rounds=1,workers=1,timeout=20):
    """Foreground CLI loop on explicitly authorized external runtime, never a
    background task started by a skill. Recheck AION on every slice."""
    S.integer(rounds,1,120,'rounds');reports=[]
    for _ in range(rounds):
        r=run(path,case,original,parent,workers,timeout);reports.append(r)
        if not r['executed']:break
    return dict(rounds=len(reports),reports=reports,scope=SCOPE)

def main():
    if len(sys.argv)==2 and sys.argv[1]=='worker':print(S.canonical(worker(json.load(sys.stdin))));return
    ops=dict(init=init,add=add,run=run,status=status,inspect=inspect,evidence=evidence,audit=audit,interrupt=interrupt,rebind=rebind,daemon=daemon)
    p=argparse.ArgumentParser();p.add_argument('op',choices=ops);p.add_argument('input');a=p.parse_args();print(S.canonical(ops[a.op](**json.loads(Path(a.input).read_text()))))
if __name__=='__main__':main()
