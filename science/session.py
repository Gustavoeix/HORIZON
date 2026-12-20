import tempfile,json,sqlite3
from nous.harness import invoke
from science.run import case
from nous.core import digest
from nous.representation import scope
from nous.discovery import converge
with tempfile.TemporaryDirectory() as t:
 def call(k,**kw):return invoke('NOUS '+k,kw,t)
 def weights():
  with sqlite3.connect(t+'/memory.sqlite') as con:
   return digest(con.execute("select * from state where key='discovery_policy'").fetchall())
 call('INIT',checkpoint=False)
 req=case(1);del req['action']
 v=call('DISCOVER',**req)
 before=weights()
 update=call('EVOLVE',policy='discovery')
 after=weights()
 cached=call('DISCOVER',**req)
 undo=call('EVOLVE',policy='discovery',rollback=True)
 result=dict(updated=before!=after,restored=weights()==before,update=update,undo=undo,cache_after_change=cached['cache_hit'],scope=scope(['forall','x','U',['exists','x',['F','x'],['R','x','y']]]),cycle=converge([dict(status='open',routes=[dict(needs=[1])]),dict(status='open',routes=[dict(needs=[0])])]))
 json.dump(result,open('science/session.json','w'))
