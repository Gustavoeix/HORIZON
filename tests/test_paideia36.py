import copy
import unittest

from logos.morphe import key
from logos.paideia36 import dispatch, evaluate, fingerprint, fit, replay, trace


def corpus():
    base=[];support=[];heldout=[]
    def row(f,n,g,facts,rules):
        return dict(family=f,instance=dict(n=n,goal=g,facts=facts,
                                           rules=[[list(a),b] for a,b in rules]))
    # Training has unary implications only, i.e. reachability.
    for n in (18,22,26):
        g=n-1
        fan=[([0],j) for j in range(4,g)]
        base.append(row("unary-fan",n,g,[0],[([0],1),([1],2),([2],g),*fan]))
        base.append(row("unary-blocked",n,g,[0],[([0],1),([1],2),([3],g),*fan]))
        base.append(row("unary-layered",n,g,[0],[([0],1),([1],g),*[( [j],j+1) for j in range(2,g-1)]]))
    # Support switches to multi-premise Horn gates with a shared guard atom.
    for n in (20,24,30):
        g=n-1
        fringe=[([0,1],j) for j in range(5,g)]
        support.append(row("support-shared-guard",n,g,[0,1],[([0,1],2),([1,2],3),([1,3],g),*fringe]))
        support.append(row("support-blocked-guard",n,g,[0,1],[([0,1],2),([1,2],3),([3,4],g),*fringe]))
    # Holdout uses alternative goal-producing rules, branching derivations and
    # joins, not instances of either training generator.
    for n in (28,36,44):
        g=n-1
        fringe=[([0],j) for j in range(7,g-4)]
        diamonds=[([0],1),([0],2),([1,2],3),([2,3],4)]
        heldout.append(row("heldout-alt-join",n,g,[0],[([4,5],g),([1,3],g),*diamonds,*fringe]))
        heldout.append(row("heldout-alt-block",n,g,[0],[([4,5],g),([3,6],g),*diamonds,*fringe]))
        sparse=[([j],j+1) for j in range(8,g-1)]
        heldout.append(row("heldout-dead-branch",n,g,[0],[([2,3],g),([1,5],g),*diamonds,*sparse]))
    return base,support,heldout


def guard_fixtures():
    """Independent third-shape calibration: directly enabled multi-prerequisite goals."""
    rows=[]
    for n in (31,37,43):
        g=n-1
        rows.append(dict(family="guard-direct-triples",instance=dict(
            n=n,goal=g,facts=[0,2,4],rules=[[[0,2,4],g],[[1,3,5],g],
                *[[[i,i+1],i+2] for i in range(6,g-2,2)]])))
    return rows


def semantic_oracle(d):
    # Slow least-fixed-point evaluator independent from either indexed engine.
    known=set(d["facts"])
    while True:
        new=known|{b for a,b in d["rules"] if set(a)<=known}
        if new==known:
            return d["goal"] in new
        known=new


class Paideia36(unittest.TestCase):
    def test_replay_checks_both_proof_kinds_and_exhaustion(self):
        d=dict(n=6,facts=[0,1],goal=5,rules=[[[0,1],2],[[2],3],[[2,3],5]])
        for method in ("agenda","cone"):
            r=trace(d,40,method); self.assertEqual(replay(d,40,r)["status"],"entails")
            short=trace(d,1,method); self.assertEqual(replay(d,1,short)["status"],"budget")
            e=copy.deepcopy(r);e["certificate"]["derivation"].pop()
            with self.assertRaisesRegex(ValueError,"uncertified"):
                replay(d,40,e)
            blocked=dict(d,facts=[0])
            m=trace(blocked,40,method); self.assertEqual(replay(blocked,40,m)["status"],"countermodel")
            m["certificate"]["true"].append(5)
            with self.assertRaisesRegex(ValueError,"uncertified"):
                replay(blocked,40,m)

    def test_complete_replay_of_supplied_modes_and_no_forged_credit(self):
        d=corpus()[0][0]["instance"]
        ts={a:trace(d,48,a) for a in ("agenda","cone")}
        rows=[dict(family="explicit",instance=d,traces=ts)]
        m=dispatch("PAIDEIA36 TRAIN",dict(records=rows,budget=48))
        self.assertEqual({x["origin"] for x in m["receipts"]},{"submitted_rechecked"})
        rows[0]["traces"]["agenda"]=dict(ts["cone"])
        with self.assertRaisesRegex(ValueError,"not bound"):
            fit(rows,48)

    def test_frozen_scope_shift_and_equal_budget(self):
        base,support,test=corpus()
        self.assertTrue(all(len(p)==1 for r in base for p,_ in r["instance"]["rules"]))
        self.assertTrue(any(len(p)>1 for r in support for p,_ in r["instance"]["rules"]))
        self.assertTrue(all(sum(v==r["instance"]["goal"] for _,v in r["instance"]["rules"])==2 for r in test))
        r=evaluate(base,support,test,48)
        self.assertEqual(r["heldout"],9)
        for row in r["results"]:
            for a in row["arms"].values():
                self.assertEqual(replay(row["instance"],48,a["trace"])["status"],a["status"])
                self.assertLessEqual(a["work"],48)
                if a["verified"]:
                    self.assertEqual(a["status"]=="entails",semantic_oracle(row["instance"]))
        self.assertEqual(r["summary"],evaluate(base,support,test,48)["summary"])

    def test_semantic_rename_overlap_and_oob_claim(self):
        a,b,c=corpus()
        d=copy.deepcopy(a[0]["instance"])
        n=d["n"];d["goal"]=n-1-d["goal"]
        d["facts"]=[n-1-x for x in d["facts"]]
        d["rules"]=[[[n-1-x for x in p],n-1-v] for p,v in d["rules"]]
        self.assertEqual(fingerprint(d),fingerprint(a[0]["instance"]))
        with self.assertRaisesRegex(ValueError,"overlap"):
            evaluate(a,[dict(family="renamed",instance=d)],c,48)

    def test_public_guard_stays_disjoint_and_does_not_auto_deploy(self):
        from frontier.harness import invoke
        base,support,held=corpus()
        seed=invoke("FRONTIER PAIDEIA36 TRAIN",{"records":base,"budget":48})["model"]
        before=key(seed)
        guarded=invoke("FRONTIER PAIDEIA36 ADAPT",{"records":support,"budget":48,
                       "seed":seed,"guard":guard_fixtures()})
        self.assertEqual(key(seed),before)
        self.assertEqual(len(guarded["guard"]),3)
        self.assertEqual(guarded["status"],"kept_seed")
        self.assertEqual(key(guarded["model"]),before)
        with self.assertRaisesRegex(ValueError,"overlap"):
            invoke("FRONTIER PAIDEIA36 ADAPT",{"records":support,"budget":48,
                   "seed":seed,"guard":support})
        with self.assertRaisesRegex(ValueError,"overlap"):
            evaluate(base,support,held,48,guard=held)
