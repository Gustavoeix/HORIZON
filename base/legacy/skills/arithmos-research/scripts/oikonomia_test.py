import json
from oikonomia import Session, telemetry
s=Session(); p={"hypotheses":["x>0"],"proof":{"dependencies":[1,2],"certificate":"α"*1000}}
a=s.offer(p); assert a["payload"]==p; assert s.offer(p)==a
s.acknowledge(a["sha256"]); b=s.offer(p); assert "payload" not in b and s.recover(b["sha256"])==p
s.reset_context(); assert s.offer(p)==a
assert s.offer({**p,"hypotheses":[]})["sha256"]!=a["sha256"]
assert telemetry()["observed_tokens"] is None

from oikonomia import archive, recover, grouped, select, find
from pathlib import Path
import tempfile
with tempfile.TemporaryDirectory() as folder:
    raw = 'α\r\nβ\nα'.encode()
    key = archive(folder, raw)
    assert archive(folder, raw) == key and recover(folder,key) == raw
    assert select(raw,1,2) == 'α\r\nβ\n'.encode()
    assert grouped(raw.decode().splitlines()) == [(1,2,'α'),(2,1,'β')]
    (Path(folder)/key).write_bytes(b'bad')
    for fn,args in [(recover,(folder,key)),(recover,(folder,'../bad')),(select,(raw,0,1))]:
        try:
            fn(*args)
        except ValueError:
            pass
        else:
            raise AssertionError('invalid input accepted')
assert 'scripts/oikonomia.py' in dict(find('def archive('))
print(json.dumps({"passed":True,"full_characters":len(json.dumps(a,ensure_ascii=False)),"reference_characters":len(json.dumps(b)),"token_savings":None}))
