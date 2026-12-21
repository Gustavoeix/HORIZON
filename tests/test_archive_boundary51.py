"""Fresh interpreter checks for the no-corpus/no-neural discovery boundary."""
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest

from frontier.harness import invoke
from frontier.forge.ir import digest
from frontier.synergia import native_forge


def goal():
    return {"objects":{"data":{"type":"observation_space"}},"relations":[{"on":"data",
        "type":"weighted_labeled_observations","atoms":[["x",0,3],["x",1,2],["y",1,1]]}],
        "target":{"type":"unavoidable_error","on":"data"}}


class BoundaryTests(unittest.TestCase):
    def test_fresh_research_and_replay_without_historical_access(self):
        # A Python audit hook fails the test on any archive opening or import,
        # not just an unsuccessful attempt to train a model.
        src = """
import json, os, sys
def audit(event,args):
    if event == 'open' and isinstance(args[0], (str,bytes)):
        names=os.fsdecode(args[0]).replace('\\\\', '/').split('/')
        if set(names)&{'knowledge','legacy','paideia.py','learning51.py'}:raise AssertionError(names)
sys.addaudithook(audit)
from frontier.forge.engine import research,verify
g=json.load(sys.stdin)
r=research(g,budget=50)
assert r['status']=='verified',r
assert verify(g,r['certificate'])['accepted']
assert 'frontier.forge.learning51' not in sys.modules
assert not any(k in sys.modules for k in ('torch','logos.paideia','frontier.forge.algorithms51','frontier.forge.reform51','frontier.forge.creative'))
"""
        subprocess.run([sys.executable,"-B","-c",src],input=json.dumps(goal()),
                       capture_output=True,text=True,check=True)

    def test_catalog_index_tracks_all_installed_provider_conclusions(self):
        from frontier.forge import structural as s
        for name, kinds in s.PROVIDERS.items():
            import importlib
            p=importlib.import_module("frontier.forge."+name)
            self.assertEqual(kinds,{row["target_type"] for row in p.CAPABILITIES})

    def test_front_door_does_not_import_legacy_dispatch(self):
        src="""
import json,sys
from frontier.harness import invoke
r=invoke('FRONTIER RESEARCH',dict(forge=json.load(sys.stdin),evaluation=True))
assert r['status']=='verified'
assert 'frontier.legacy_harness' not in sys.modules
assert 'frontier.forge.learning51' not in sys.modules
"""
        subprocess.run([sys.executable,"-B","-c",src],input=json.dumps(goal()),text=True,
                       capture_output=True,check=True)

    def test_delta_cli_rechecks_scopes_and_never_launches_agents(self):
        g=goal()
        with TemporaryDirectory() as root:
            cert=invoke("RESEARCH",{"forge":g,"evaluation":True},root)["certificate"]
            p={"scope":digest(g),"certificate":cert}
            first=invoke("FORGE EVIDENCE DELTA",{"forge":g,"proposals":[p,p,{"scope":"x","certificate":cert}]},root)
            self.assertEqual((len(first["new_evidence"]),first["rejected"],first["agents"]),(1,1,0))
            ref,row=next(iter(first["new_evidence"].items()))
            self.assertEqual(digest(row),ref)
            follow=invoke("FORGE EVIDENCE DELTA",{"forge":g,"known":[ref],"proposals":[p]},root)
            self.assertFalse(follow["new_evidence"])
            bad=dict(p,certificate=dict(cert,problem_key="x"))
            rejected=invoke("FORGE EVIDENCE DELTA",{"forge":g,"known":[ref],"proposals":[bad]},root)
            self.assertEqual(rejected["rejected"],1)
            with self.assertRaises(ValueError):
                invoke("FORGE EVIDENCE DELTA",{"forge":g,"agents":4},root)
            self.assertFalse(list(Path(root).iterdir()))

    def test_shared_host_budget_is_conserved_and_delta_content_is_sent_once(self):
        g=goal();self.assertEqual(native_forge(None,g,0,9)["agents"],0)
        with self.assertRaises(PermissionError):native_forge(None,g,4,9)
        with TemporaryDirectory() as root:
            cert=invoke("RESEARCH",{"forge":g,"evaluation":True},root)["certificate"]
            class RecordingHost:
                model_profile=("gpt-6.2-astra","ultra");capacity=6;no_delegation=True
                def __init__(self):
                    self.blobs={};self.news=[];self.closed=[];self.tasks=[]
                def put_math_blob(self,k,v):self.blobs[k]=v
                def spawn(self,t,budget,delegate):
                    self.tasks.append((t,budget,delegate));return len(self.tasks)
                def receive(self,h):return {"scope":digest(g),"certificate":cert}
                def share_delta(self,h,ref):self.news.append((h,ref))
                def close(self,h):self.closed.append(h)
            host=RecordingHost()
            r=native_forge(host,g,6,13,root=root)
            self.assertEqual(sum(b for _,b,_ in host.tasks),13)
            self.assertEqual((len(host.blobs),len(host.news),len(host.closed)),(2,5,6))
            self.assertEqual(len(r["verified_evidence"]),1)
            self.assertTrue(all({'role','scope'} == set(t) and not delegated for t,b,delegated in host.tasks))


if __name__ == "__main__": unittest.main()
