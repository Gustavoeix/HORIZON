"""Independent senior audit: negative cases are checked without trusting labels."""
import unittest
from copy import deepcopy as C

from frontier.forge.audit51 import independently_accepts as ok, heldout51, independently_audit_ambiguity
from frontier.forge.ir import digest


class Outcomes(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.cases={n:p for n,e,p in heldout51()}

    def test_frozen_controls(self):
        self.assertEqual(digest(heldout51()),'a7730bfc36e156ec59d9cf83339f2c7c93cf8e8940f9528897fa47f3935167b2')

    def test_rank_depends_on_unbounded_axes(self):
        p=self.cases['three_stage_normalizer']
        good={'kind':'lexicographic_ranking','rows':[[1,0,0],[0,1,0],[0,0,1]]}
        self.assertTrue(ok(p,good)); self.assertFalse(ok(p,{'kind':good['kind'],'rows':good['rows'][::-1]}))
        self.assertFalse(ok(p,{'kind':good['kind'],'rows':good['rows'][:2]}))
        self.assertFalse(ok(self.cases['cyclic_clock'],{'kind':good['kind'],'rows':[[1,0],[0,1]]}))
        self.assertFalse(ok(p,{'kind':good['kind'],'rows':[[True,0,0],[0,1,0],[0,0,1]]}))

    def test_invariant_separates_endpoints(self):
        p=C(self.cases['conservation_mixing']); w={'kind':'conservation_separator','row':[2,1,1]}
        self.assertTrue(ok(p,w)); p['target']['to']=[0,3,3]; self.assertFalse(ok(p,w))
        self.assertFalse(ok(p,{'kind':'monotone_separator','row':[1,0,0]}))

    def test_boundary_rows_and_unique_harmonic_lift(self):
        p=C(self.cases['duplicated_weather']); values={'wet':'1','dry':'0','fog':'1/3','cloud':'1/3','wind':'5/9'}
        c={'values':values}
        self.assertTrue(ok(p,c))
        values['cloud']='2/3'; self.assertFalse(ok(p,c))
        self.assertFalse(ok(self.cases['closed_weather'],{'values':{'wet':'1','dry':'0','fog':'1/4'}}))
        del p['target']['failure']; self.assertFalse(ok(p,c))

    def test_nonseparable_bernstein_replay(self):
        c={'kind':'bernstein_box_v1','tree':{'axis':0,'left':{'lower':'0'},'right':{'lower':'0'}}}
        p=self.cases['quartic_margin']
        self.assertTrue(ok(p,c)); c['tree']['axis']=False; self.assertFalse(ok(p,c))
        p={'objects':{'f':{'type':'polynomial','variables':['u','v'],
             'terms':[{'powers':[2,1],'coefficient':2},{'powers':[1,1],'coefficient':-1}]}},
           'relations':[{'type':'rational_box','on':'f','bounds':[[0,1],[0,1]]}],
           'target':{'type':'lower_bound','on':'f','value':'-1/2'}}
        c={'kind':'bernstein_box_v1','tree':{'lower':'-1/2'}}
        self.assertTrue(ok(p,c)); c['tree']['lower']='-1/8'; self.assertFalse(ok(p,c))

    def test_exact_optimizer_and_bad_minorant(self):
        p=C(self.cases['mixed_convex_box'])
        c={'kind':'quadratic_tangent_box_v1','point':['1/3','1/3'],'value':'0',
           'squares':[{'weight':1,'linear':[1,0]},{'weight':1,'linear':[0,1]},{'weight':1,'linear':[1,1]}]}
        self.assertTrue(ok(p,c)); c['squares'].pop(); self.assertFalse(ok(p,c))
        self.assertFalse(ok(p,{'kind':'rational_box_counterexample_v1','point':[0,0],'value':0}))

    def test_ambiguity_mutations(self):
        p=self.cases['indistinguishable_labels']; q={'atoms':p['relations'][0]['atoms']}
        cert={'pairs':[[0,1,'1/8'],[2,3,'1/8']],'lower_bound':'1/4'}
        self.assertEqual(independently_audit_ambiguity(q,cert),{'accepted':True,'exact':True,'optimum':'1/4'})
        self.assertFalse(independently_audit_ambiguity(q,dict(cert,pairs=cert['pairs'][:1]*2))['accepted'])
        self.assertFalse(independently_audit_ambiguity(q,dict(cert,pairs=[[1,4,'1/4']]))['accepted'])

    def test_sets_exact_point_type_semantics(self):
        p=C(self.cases['forbidden_shared_residue']); self.assertTrue(ok(p,{}))
        del p['assumptions'][:]; self.assertFalse(ok(p,{}))

    def test_nonrandom_circuit_oracle(self):
        p={'objects':{'P':{'type':'polynomial_expression','variables':['x','y'],'expression':['sub',['mul','x','x'],['mul','y','x']]}},
           'relations':[{'type':'rational_ring','on':'P'}],'target':{'type':'equivalent_within_cost','on':'P','max_ops':2}}
        c={'kind':'rational_circuit_identity_v1','expression':['mul','x',['sub','x','y']],'operations':2}
        self.assertTrue(ok(p,c))
        c['expression'][2]=['sub','y','x']; self.assertFalse(ok(p,c))


class IntegratedAdversarial(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.cases={n:p for n,e,p in heldout51()}

    def test_disproof_cannot_be_used_as_positive_child_or_root(self):
        from frontier.forge.engine import research,verify
        p=C(self.cases['false_box_bound']); cert=research(p)['certificate']
        self.assertTrue(verify(p,cert)['accepted'])
        fake=dict(cert,kind='capability_derivation')
        self.assertFalse(verify(p,fake)['accepted'])
        g=p['target']; parent=dict(p,target={'type':'all_of','targets':[g]})
        child_swap={'kind':'structural_conjunction','problem_key':digest(parent),'children':{digest(g):cert}}
        self.assertFalse(verify(parent,child_swap)['accepted'])
        result=research(parent)
        self.assertEqual(result['status'],'refuted')
        self.assertEqual(verify(parent,result['certificate'])['polarity'],'refutation')

    def test_substitute_a_goal_rehash_and_splice(self):
        from frontier.forge.engine import research,verify
        p=C(self.cases['forbidden_shared_residue']); result=research(p,budget=2048)
        self.assertEqual(result['status'],'verified')
        cert=C(result['certificate']); p['assumptions']=[]
        # A digest is not itself an endorsement of new premises.
        cert['problem_key']=digest(p)
        self.assertFalse(verify(p,cert)['accepted'])
        q=C(self.cases['three_stage_normalizer']); cert=research(q,budget=2048)['certificate']
        cert['binding']['relation_index']=False
        self.assertFalse(verify(q,cert)['accepted'])

    def test_route_binding_ignores_unrelated_noise_but_never_selects_partial_definition(self):
        from frontier.forge.engine import research,verify
        p=C(self.cases['duplicated_weather']); backup=C(p['objects']['station'])
        p['objects']['other station']=backup
        p['relations'].insert(0,dict(p['relations'][0],on='other station'))
        cnt=research(p)['certificate'];self.assertTrue(verify(p,cnt)['accepted'])
        c=C(cnt);c['binding']['on']='other station';self.assertFalse(verify(p,c)['accepted'])
        p['relations'].append(C(p['relations'][-1])); cnt['problem_key']=digest(p)
        self.assertFalse(verify(p,cnt)['accepted']);self.assertEqual(research(p)['status'],'open')

    def test_bounded_abstention_and_input_contract(self):
        from frontier.forge.engine import research,verify
        p=C(self.cases['duplicated_weather'])
        self.assertIsNone(research(p,budget=0)['certificate'])
        for n in [0,1,2,3,7]:
            r=research(p,budget=n);self.assertLessEqual(r['work'],n)
        with self.assertRaises(ValueError):research(p,ablate=['undeclared ablation'])
        r=research(p);fake=C(r['certificate'])
        fake['witness']['values']['wet']='0';self.assertFalse(verify(p,fake)['accepted'])
        p['target']['type']='undocumented_capability'; self.assertEqual(research(p)['status'],'open')

    def test_semantic_oracle_challenges_many_set_derivations(self):
        from frontier.forge.engine import research
        from itertools import product
        obs={'A':{'type':'finite_set'},'B':{'type':'finite_set'}}
        def a(t,x,y=None):
            return {'type':t,'on':x,**({'other':y} if y is not None else {})}
        atoms=[a(t,x,y) for t in ('subset','disjoint','equal_sets') for x,y in product(obs,repeat=2)]
        atoms.extend(a(t,x) for t in ('empty','nonempty') for x in obs)
        for i,h in enumerate(atoms):
            p={'objects':obs,'relations':[h,atoms[(7*i+1)%len(atoms)]]}
            for t in atoms:
                q=dict(p,target=t);r=research(q,budget=120)
                if r.get('status')=='verified':
                    self.assertTrue(ok(q,r['certificate']['witness']),(h,t,r))

    def test_registered_sensor_bound_and_optimal_mask(self):
        from frontier.forge.engine import research,verify
        p={'objects':{'d':{'type':'sensor_design'}},'relations':[{'on':'d','type':'weighted_sensor_worlds',
           'worlds':[['00',0,'3/8'],['11',0,'1/8'],['10',1,'1/4'],['01',1,'1/4']],
           'costs':[7,1],'max_error':0}], 'target':{'on':'d','type':'minimum_probe_cost'}}
        r=research(p,budget=2048); c=r['certificate']
        self.assertEqual(r['status'],'verified'); self.assertTrue(verify(p,c)['accepted']); self.assertTrue(ok(p,c['witness']))
        fake=C(c);fake['witness']['cheaper']=[];self.assertFalse(verify(p,fake)['accepted'])
        fake=C(c);fake['witness']['mask']=1;self.assertFalse(ok(p,fake['witness']))

    def test_cross_provider_comparison_distinguishes_proof_from_disproof(self):
        from frontier.forge.engine import research,verify
        l=self.cases['duplicated_weather'];r=self.cases['indistinguishable_labels']
        def probe(order):
            return {'objects':{**l['objects'],**r['objects']},'relations':l['relations']+r['relations'],
              'target':{'type':'compare_exact','relation':order,'left':{'query':l['target'],'select':{'state':'fog'}},
                        'right':{'query':r['target'],'select':{'quantity':'minimum_error_mass'}}}}
        for op in ('<','<=','=='):
            p=probe(op);res=research(p);cert=res['certificate']
            # fog=1/3 > risk=1/4 so each advertised comparison is false.
            self.assertEqual(res['status'],'refuted')
            self.assertEqual(verify(p,cert)['polarity'],'refutation')
            self.assertFalse(verify(p,dict(cert,kind='structural_comparison'))['accepted'])
            for o in (l,r):
                w=cert['children'][digest(o['target'])]['witness'];self.assertTrue(ok(o,w))
        p=probe('<');p['target']['left']['select']['state']='dry';res=research(p)
        self.assertEqual(res['status'],'verified');self.assertTrue(verify(p,res['certificate'])['accepted'])

    def test_all_horizons_via_generating_functions_not_trajectory_fitting(self):
        from frontier.forge.engine import research,verify
        for name in ['duplicated_weather','shared_sensor_blocks','closed_weather']:
            p=C(self.cases[name]);p['target']['type']='first_hit_sequence'
            res=research(p,budget=2048); c=res['certificate']; self.assertEqual(res['status'],'verified')
            w=c['witness']; self.assertTrue(ok(p,w)); self.assertTrue(verify(p,c)['accepted'])
            w['coefficients'][0]=str(int(7)); self.assertFalse(ok(p,w)); self.assertFalse(verify(p,c)['accepted'])

    def test_word_rank_survives_variable_two_sided_context(self):
        from frontier.forge.engine import research, verify
        from itertools import product
        names=['map','edge','pad']
        p={'objects':{'codes':{'type':'finite_alphabet','symbols':names}},'relations':[
           {'type':'substring_rewrite_rules','on':'codes','pairs':[
                {'lhs':['map','pad'],'rhs':['edge','pad','edge','pad']},
                {'lhs':['edge','pad'],'rhs':['pad','pad','pad']}]}],
           'target':{'type':'termination','on':'codes'}}
        res=research(p,budget=2048);self.assertEqual(res['status'],'verified')
        c=res['certificate'];w=c['witness'];self.assertTrue(ok(p,w));self.assertTrue(verify(p,c)['accepted'])
        def rank(word):
            return tuple(sum(a*word.count(x) for x,a in zip(names,row)) for row in w['rows'])
        for l,r in product([[],*([x] for x in names)],repeat=2):
            for rule in p['relations'][0]['pairs']:
                self.assertGreater(rank(l+rule['lhs']+r),rank(l+rule['rhs']+r))
        p['relations'][0]['pairs'].append({'lhs':['pad'],'rhs':['pad','pad']});c['problem_key']=digest(p)
        self.assertFalse(ok(p,w));self.assertFalse(verify(p,c)['accepted'])


if __name__=='__main__': unittest.main()
