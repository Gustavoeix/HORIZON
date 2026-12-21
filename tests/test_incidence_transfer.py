import copy
import json
from itertools import combinations
from unittest import TestCase

from logos.incidence_transfer import solve,verify


def fano():
    return dict(kind="linear_space",points=7,blocks=[
        [0,1,2],[0,3,4],[0,5,6],[1,3,5],[1,4,6],[2,3,6],[2,4,5]])


def projective_plane(q):
    point = lambda x,y: q*x+y
    blocks = [[point(x,(m*x+b)%q) for x in range(q)]+[q*q+m]
              for m in range(q) for b in range(q)]
    blocks.extend([[point(b,y) for y in range(q)]+[q*q+q] for b in range(q)])
    blocks.append(list(range(q*q,q*q+q+1)))
    return dict(kind="linear_space",points=q*q+q+1,blocks=blocks)


def original(s):
    return {(x,j) for j,b in enumerate(s["blocks"]) for x in b}


def exact(s,add,delete):
    return dict(kind="linear_incidence_c4_transfer",source=s,
                target=dict(kind="edited_incidence_graph",claim="single_addition_c4_count",
                            add=[list(e) for e in add],delete=[list(e) for e in delete]))


def family(s,pool,k,r):
    return dict(kind="linear_incidence_c4_transfer",source=s,
                target=dict(kind="incidence_edit_family",claim="single_addition_c4_lower_bound",
                            candidates=[list(e) for e in pool],required_additions=k,max_deletions=r))


def independent(s,add,delete):
    """Enumerate cycles once by their two points and their two common blocks."""
    base=original(s)
    new=set(add)
    edges=(base-set(delete))|new
    P=[{j for j in range(len(s["blocks"])) if (x,j) in edges} for x in range(s["points"])]
    one,all_cycles=0,0
    for x,y in combinations(range(s["points"]),2):
        for b,c in combinations(sorted(P[x]&P[y]),2):
            all_cycles += 1
            four={(x,b),(x,c),(y,b),(y,c)}
            one += len(four & new)==1
    return one,all_cycles


class IncidenceTransfer(TestCase):
    def test_fano_all_single_additions_and_deletions(self):
        s=fano()
        old=sorted(original(s))
        pool=[(p,b) for p in range(7) for b in range(7) if (p,b) not in old]
        for e in pool:
            for D in [[]]+[[x] for x in old]:
                spec=exact(s,[e],D)
                r=solve(spec)
                self.assertEqual(r["status"],"proved")
                count,full=independent(s,[e],D)
                self.assertEqual(count,full)
                self.assertEqual(r["lower_bound"],count)

    def test_overlap_improves_naive_floor_and_is_sharp(self):
        s=fano()
        A=[(0,3),(2,4)]
        spec=family(s,A,2,2)
        r=solve(spec)
        detail=r["certificate"]["detail"]
        self.assertEqual(r["status"],"proved")
        self.assertEqual((detail["base_path_floor"],detail["deletion_loss_ceiling"]), (6,3))
        self.assertEqual(detail["separate_edge_floor"],2)
        self.assertEqual(r["lower_bound"],3)
        all_edits=[independent(s,A,D)[0] for k in range(3) for D in combinations(sorted(original(s)),k)]
        self.assertEqual(min(all_edits),3)
        self.assertEqual(verify(spec,json.loads(json.dumps(r["certificate"]))),"proved")

    def test_family_quantifies_choice_of_closers(self):
        s=fano()
        pool=[(0,3),(2,4),(6,3)]
        spec=family(s,pool,2,2)
        r=solve(spec)
        for A in combinations(pool,2):
            for k in range(3):
                for D in combinations(sorted(original(s)),k):
                    self.assertGreaterEqual(independent(s,A,D)[0],r["lower_bound"])

    def test_does_not_claim_cycles_with_two_or_more_new_edges(self):
        s=fano()
        A=[(0,3),(0,4),(2,3),(2,4)]
        # Block 3 and block 4 contain neither point 0 nor point 2.
        r=solve(exact(s,A,[]))
        count,total=independent(s,A,[])
        self.assertEqual(count,r["lower_bound"])
        self.assertGreater(total,count)

    def test_projective_plane_order_three_and_five(self):
        for q in (3,5):
            s=projective_plane(q)
            old=original(s)
            pool=[(p,b) for p in range(s["points"]) for b in range(len(s["blocks"])) if (p,b) not in old]
            for e in pool[::max(1,len(pool)//12)]:
                spec=exact(s,[e],[])
                a=solve(spec)
                self.assertEqual(a["lower_bound"],q+1)
                self.assertEqual(independent(s,[e],[]),(q+1,q+1))
                self.assertEqual(verify(spec,a["certificate"]),"proved")

    def test_nonuniform_blocks_distinguish_local_counts(self):
        s=dict(kind="linear_space",points=4,blocks=[[0,1,2],[0,3],[1,3],[2,3]])
        small,large=solve(exact(s,[(1,1)],[])),solve(exact(s,[(3,0)],[]))
        self.assertEqual((small["lower_bound"],large["lower_bound"]),(2,3))
        self.assertEqual(solve(family(s,[(1,1),(3,0)],1,0))["lower_bound"],2)

    def test_replay_rejects_origins_counts_and_wrong_scope(self):
        d=exact(fano(),[(0,3)],[])
        c=solve(d)["certificate"]
        bad=copy.deepcopy(c)
        bad["detail"]["witnesses"][0]["paths"][0]=[False,0]
        self.assertEqual(verify(d,bad),"rejected")
        bad=copy.deepcopy(c)
        bad["detail"]["exact_single_addition_c4"]+=1
        self.assertEqual(verify(d,bad),"rejected")
        self.assertEqual(verify(exact(fano(),[(0,3)],[(0,0)]),c),"rejected")

    def test_missing_and_repeated_pair_open_and_exact_scoped(self):
        d=exact(fano(),[(0,3)],[])
        d["source"]["blocks"].append([0,1])
        self.assertEqual(solve(d)["obstruction"]["kind"],"nonunique_pair")
        d=exact(fano(),[(0,3)],[])
        d["source"]["blocks"].pop()
        self.assertEqual(solve(d)["obstruction"]["kind"],"uncovered_pair")
        d=exact(fano(),[(0,3)],[])
        self.assertEqual(solve(d,1)["status"],"open")
        self.assertEqual(solve(d,solve(d)["work"])["status"],"proved")
        with self.assertRaises(ValueError):
            solve(dict(d,goal=False))
