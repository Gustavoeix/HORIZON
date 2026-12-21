"""Evidence routing for a pinned, curated library of primary-source claims.

Typed comparison applies to the curated statements, not independently to the
texts or proofs behind the citations. Nothing here certifies a theorem, runs
third-party code, searches the internet, or establishes novelty.
"""
from copy import deepcopy

from .morphe import key

VERSION = "frontier_literature_cards_v1"
GUARD = "reference screening only; no proof, novelty determination, or claim of exhaustive search"

SOURCES = {
    "HMY21": dict(
        title="Some extremal results on 4-cycles",
        authors=["Jialin He", "Jie Ma", "Tianchi Yang"],
        kind="journal_article", version="JCTB 149 (2021), 92–108",
        url="https://doi.org/10.1016/j.jctb.2021.01.007",
        locator="Abstract, second result; see the first result for polarity stability",
    ),
    "HMY19": dict(
        title="Stability and supersaturation of 4-cycles",
        authors=["Jialin He", "Jie Ma", "Tianchi Yang"],
        kind="versioned_preprint", version="arXiv:1912.00986v1",
        url="https://arxiv.org/pdf/1912.00986v1#page=1",
        locator="Page 1, exact-extremal-threshold discussion and equation (1)",
    ),
    "HHKK26": dict(
        title="Four-cycles one edge above the extremal threshold",
        authors=["Will Howe", "Grant Huffman", "Jensen Kohlmeyer", "Liam Kruer"],
        kind="versioned_preprint_claim_unreviewed_here", version="Hexagon 2611.00751v1",
        url="https://hexagonmath.org/pdf/2611.00751v1#page=1",
        locator="Definition of h(n), Theorem 1.1, and Section 10",
    ),
    "HuShen": dict(
        title="The Erdős–Gyárfás conjecture holds for P10-free graphs", authors=["Zhiquan Hu","Changlong Shen"],
        kind="journal_article", version="Discrete Mathematics 347 (2024), Article 114175",
        url="https://doi.org/10.1016/j.disc.2024.114175",
        locator="Definition of H-free and Theorem 1.1",
    ),
    "Garcia26": dict(
        title="Small graphs without power-of-two cycles: a lower bound of 24, a correction to a construction of Exoo, and explicit bounds for f(k)",
        authors=["Daniel Garcia"], kind="versioned_preprint_claim_unreviewed_here",
        version="arXiv:2609.04686v1",url="https://arxiv.org/abs/2609.04686v1",
        locator="Abstract and first finite-computation result; external DRAT data have not been replayed here",
    ),
    "HSS25": dict(
        title="Erdős–Gyárfás conjecture on graphs without long induced paths",
        authors=["Anand Shripad Hegde","R. B. Sandeep","P. Shashank"],
        kind="versioned_preprint_claim_unreviewed_here",version="arXiv:2410.22842v2",
        url="https://arxiv.org/pdf/2410.22842v2#page=4",
        locator="Theorem 1 (P13-free), Theorem 2 (P12-free 4/8 conclusion)",
    ),
    "DD26": dict(
        title="Towards a more structured search for Erdős–Gyárfás counter-examples",
        authors=["Guillaume Ducoffe","Bogdan Dumitru"],
        kind="versioned_preprint_claim_unreviewed_here",version="arXiv:2609.28594v1",
        url="https://arxiv.org/abs/2609.28594v1",
        locator="Abstract: general finite-order verification through 40",
    ),
    "Uyar26": dict(
        title="The Erdős–Gyárfás Conjecture for P17-Free Graphs, Diameter-Three Graphs, and Three Diameter-Four Families",
        authors=["Ali Uyar"],kind="external_formalization_not_replayed_here",
        version="Zenodo 10.5281/zenodo.24765073 (2026-11-29)",
        url="https://doi.org/10.5281/zenodo.24765073",
        statement_url="https://www.aliuyar.dev/math/erdos-gyarfas-cycles/",
        locator="Author's scope report, P17-free and diameter-three results",
    ),
    "M432": dict(
        title="Paired states and Hamiltonian cycles in cubic bipartite planar graphs",
        authors=["OpenAI"], kind="versioned_preprint_proof_text",
        version="OpenAI/math 25d68c071b4859f800ddbe07a3d51f37830104d2",
        url="https://github.com/openai/math/blob/25d68c071b4859f800ddbe07a3d51f37830104d2/preprints/Paired-states-and-Hamiltonian-cycles-in-cubic-bipartite-planar-graphs-September-24-2026/build/paper.tex#L598-L614",
        locator="Recovering the two induced trees; lemma lem:root-components and its proof",
        proof_text_git_blob="01dd9e0c56b84f77c2051379e1202821bc2164cd",
        comparator_scope_git_blob="363c429fd9073e01ef1c9f8380a22520ca2293d8",
        comparator_scope_url="https://github.com/openai/math/blob/25d68c071b4859f800ddbe07a3d51f37830104d2/lean/docs/180.md",
        provenance_note="NOUS manifest paper M432 / family 180; no individual trace/proof-step linkage established.",
    ),
    "MathlibProdMap": dict(
        title="Mathlib.Topology.Constructions.SumProd",
        authors=["mathlib contributors"], kind="formal_library_declaration",
        version="mathlib4 source revision 56a005855ea17e0b0958f73ec801ae140b0a1679",
        url="https://github.com/leanprover-community/mathlib4/blob/56a005855ea17e0b0958f73ec801ae140b0a1679/Mathlib/Topology/Constructions/SumProd.lean",
        locator="Continuous.prodMap",
        statement_url="https://leanprover-community.github.io/mathlib4_docs/Mathlib/Topology/Constructions/SumProd.html#Continuous.prodMap",
    ),
    "LeanAndComm": dict(
        title="Lean 4 Init.Core", authors=["Lean contributors"],
        kind="formal_library_declaration", version="Lean v4.35.0",
        url="https://github.com/leanprover/lean4/blob/v4.35.0/src/Init/Core.lean",
        locator="And.comm",
        statement_url="https://leanprover-community.github.io/mathlib4_docs/Init/Core.html#And.comm",
    ),
}

# Family identifiers describe vertex counts, not projective plane existence.
# A dyadic plane order here is q^2+q+1 with q an even power of two.
FAMILIES = {
    "all": frozenset(("all","odd","even","even_q_plane","dyadic_plane","power_four_successor")),
    "odd": frozenset(("odd","even_q_plane","dyadic_plane")),
    "even": frozenset(("even","power_four_successor")),
    "even_q_plane":frozenset(("even_q_plane","dyadic_plane")),
    "dyadic_plane":frozenset(("dyadic_plane",)),
    "power_four_successor":frozenset(("power_four_successor",)),
}
GRAPH_CONCLUSIONS = {"sqrt_order","q_minus_one","at_least_two","o_sqrt_subsequence"}
TOPO_ASSUMPTIONS = {"f_continuous","g_continuous","f_continuous_at_point",
                    "g_continuous_at_point","f_homeomorphism","g_homeomorphism"}
TOPO_CONCLUSIONS = {"continuous","pointwise_continuous","homeomorphism"}
ARTICLE_WORKFLOW = (
    "use the known family as a control, not as a new discovery",
    "retain the distinction between actual extremal number and polarity baseline",
    "transport a stability theorem only after proving all source hypotheses",
)

CARDS = (
    dict(id="hmy21-polarity-baseline", family="c4_supersaturation",
         direction="lower_bound", source_ids=["HMY21"],
         scope=dict(orders="even_q_plane",quantifier="asymptotic",
                    excess=[1,1], baseline="polarity",cycles="noninduced"),
         conclusion="q_minus_one",
         method=["reduce to polarity stability near the exact edge threshold",
                 "count three-edge paths created by a candidate new edge"]),
    dict(id="hmy21-dyadic-actual-threshold", family="c4_supersaturation",
         direction="lower_bound", source_ids=["HMY21","HMY19"],
         scope=dict(orders="dyadic_plane",quantifier="asymptotic",
                    excess=[1,1],baseline="actual_extremal",cycles="noninduced"),
         conclusion="q_minus_one",
         method=["use the extremal equality only on the dyadic plane orders",
                 "treat adjacent sizes as separate, unaudited regimes"]),
    dict(id="hhkk26-claimed-subsequence", family="c4_supersaturation",
         direction="reported_counterexample",source_ids=["HHKK26"],
         scope=dict(orders="power_four_successor",quantifier="exists_unbounded_subsequence",
                    excess=[1,1],baseline="actual_extremal",cycles="noninduced"),
         conclusion="o_sqrt_subsequence",
         method=["audit the polarity splitting construction independently",
                 "audit the chosen extremizer and deficiency bounds",
                 "audit the binary-matrix completion and trace bound before using the conclusion"]),
    dict(id="hu-shen-p10",family="power_two_cycles",direction="prior_lemma",source_ids=["HuShen"],
         scope=dict(min_degree=3,max_order=None,forbidden_induced_path_order=10,cycles="noninduced"),
         conclusion="four_or_eight",
         method=["check induced-path exclusion before using the theorem",
                 "use the exact P10-free result as a control rather than a novelty claim"]),
    dict(id="garcia26-finite-23",family="power_two_cycles",direction="reported_finite_bound",source_ids=["Garcia26"],
         scope=dict(min_degree=3,max_order=23,forbidden_induced_path_order=None,cycles="noninduced"),
         conclusion="four_or_eight",
         method=["verify the assignment-to-graph boundary, target cycle encoding, and order cap",
                 "independently replay DRAT witnesses before claiming the preprint's finite scope",
                 "label computations below the documented cap as reproduction only"]),
    dict(id="hss25-p13",family="power_two_cycles",direction="reported_prior_bound",source_ids=["HSS25"],
         scope=dict(min_degree=3,max_order=None,forbidden_induced_path_order=13,cycles="noninduced"),
         conclusion="power_of_two_cycle",
         method=["use the induced-path invariant and inspect the computer-assisted certificates"]),
    dict(id="hss25-p12-four-eight",family="power_two_cycles",direction="reported_prior_bound",source_ids=["HSS25"],
         scope=dict(min_degree=3,max_order=None,forbidden_induced_path_order=12,cycles="noninduced"),
         conclusion="four_or_eight",
         method=["keep the stricter 4–8 target distinct from any power-of-two cycle"]),
    dict(id="dd26-finite-40",family="power_two_cycles",direction="reported_finite_bound",source_ids=["DD26"],
         scope=dict(min_degree=3,max_order=40,forbidden_induced_path_order=None,cycles="noninduced"),
         conclusion="power_of_two_cycle",
         method=["audit reduction to order-minimal counterexamples before accepting the finite search scope"]),
    dict(id="uyar26-p17",family="power_two_cycles",direction="reported_prior_bound",source_ids=["Uyar26"],
         scope=dict(min_degree=3,max_order=None,forbidden_induced_path_order=17,cycles="noninduced"),
         conclusion="power_of_two_cycle",
         method=["inspect the external Lean proof boundaries and replay the certificate batches independently"]),
    dict(id="uyar26-diameter-three",family="power_two_cycles",direction="reported_prior_bound",source_ids=["Uyar26"],
         scope=dict(min_degree=3,max_order=None,forbidden_induced_path_order=None,
                    max_diameter=3,cycles="noninduced"),
         conclusion="four_or_eight",
         method=["retain the nonempty connected graph and diameter-three restriction"]),
    dict(id="openai-m432-root-components",family="rooted_forest",direction="prior_counting_lemma",source_ids=["M432"],
         scope=dict(setting="paired_state_forest",acyclic=True,outdegree="zero_roots_one_nonroots"),
         conclusion="one_root_per_component",
         method=["derive the outdegree balance from the partner state before discarding that object",
                 "on each component equate total outdegree with tree edge count",
                 "handle a singleton tree without assuming it has an edge"]),
    dict(id="mathlib-continuous-product-map",family="topological_map",
         direction="prior_lemma",source_ids=["MathlibProdMap"],
         scope=dict(maps="binary_product",space="arbitrary",
                    premises=["f_continuous","g_continuous"]),
         conclusion="continuous",
         method=["decompose a product-map continuity goal into the two component goals",
                 "do not infer bijectivity, inverse continuity, or composition hypotheses"]),
    dict(id="lean-core-and-comm",family="propositional_logic",
         direction="prior_lemma",source_ids=["LeanAndComm"],
         scope=dict(calculus="intuitionistic",form="equivalence"),
         conclusion="and_commutativity",
         method=["split the conjunction and reconstruct it with the two proofs swapped",
                 "reuse the equivalence only with the same truth-functional connective"]),
)


def _field(d,required,optional=()):
    if type(d) is not dict or not set(required) <= set(d) <= set(required)|set(optional):
        raise ValueError("missing or unexpected literature claim field")


def _in(v,options):
    return type(v) is str and v in options


def _claim(raw):
    _field(raw,("family","scope","conclusion"))
    family, scope, conclusion = raw["family"],raw["scope"],raw["conclusion"]
    if family=="c4_supersaturation":
        _field(scope,("orders","quantifier","excess"),("baseline","cycles"))
        scope={"baseline":"actual_extremal","cycles":"noninduced",**scope}
        ex=scope["excess"]
        if (not _in(scope["orders"],FAMILIES) or not _in(scope["quantifier"],{"asymptotic","all"})
            or not _in(scope["baseline"],{"actual_extremal","polarity"})
            or not _in(scope["cycles"],{"induced","noninduced"})
            or not _in(conclusion,GRAPH_CONCLUSIONS)):
            raise ValueError("unsupported graph quantifier, family, baseline, or conclusion")
        if type(ex) is not list or len(ex)!=2 or type(ex[0]) is not int or not 0<=ex[0]<=10**8:
            raise ValueError("excess needs a nonnegative integer lower endpoint")
        if ex[1] is not None and (type(ex[1]) is not int or not ex[0]<=ex[1]<=10**8):
            raise ValueError("invalid excess interval")
        if (scope["baseline"]=="polarity" or conclusion=="q_minus_one") and (
            scope["orders"] not in {"even_q_plane","dyadic_plane","power_four_successor"}
        ):
            raise ValueError("parameter-dependent statement needs an explicit order family")
    elif family=="power_two_cycles":
        _field(scope,("min_degree","max_order","forbidden_induced_path_order"),("cycles","max_diameter"))
        scope={"cycles":"noninduced","max_diameter":None,**scope}
        if (type(scope["min_degree"]) is not int or not 0<=scope["min_degree"]<=10**8
            or not _in(scope["cycles"],{"induced","noninduced"})
            or not _in(conclusion,{"power_of_two_cycle","four_or_eight"})):
            raise ValueError("unsupported minimum degree, cycle, or conclusion")
        for name in ("max_order","forbidden_induced_path_order","max_diameter"):
            v=scope[name]
            if v is not None and (type(v) is not int or not 1<=v<=10**8):
                raise ValueError("invalid finite order or induced-path cap")
    elif family=="rooted_forest":
        _field(scope,("setting","acyclic","outdegree"))
        if (not _in(scope["setting"],{"paired_state_forest","arbitrary_finite_orientation"})
            or type(scope["acyclic"]) is not bool
            or not _in(scope["outdegree"],{"zero_roots_one_nonroots","unspecified"})
            or conclusion!="one_root_per_component"):
            raise ValueError("unsupported rooted-forest or orientation contract")
    elif family=="topological_map":
        _field(scope,("maps","space","premises"))
        p=scope["premises"]
        if (not _in(scope["maps"],{"binary_product","composition"})
            or not _in(scope["space"],{"arbitrary","finite"})
            or not _in(conclusion,TOPO_CONCLUSIONS)
            or type(p) is not list or len(p)>len(TOPO_ASSUMPTIONS)
            or not all(_in(x,TOPO_ASSUMPTIONS) for x in p) or len(p)!=len(set(p))):
            raise ValueError("unsupported topological form or duplicate premise")
        scope={**scope,"premises":sorted(p)}
    elif family=="propositional_logic":
        _field(scope,("calculus","form"))
        if (not _in(scope["calculus"],{"intuitionistic","classical"})
            or not _in(scope["form"],{"equivalence","forward_implication"})
            or not _in(conclusion,{"and_commutativity","or_commutativity","excluded_middle"})):
            raise ValueError("unsupported propositional query")
    else:
        raise ValueError("unsupported literature family")
    return {"family":family,"scope":scope,"conclusion":conclusion}


def _intersects(a,b):
    return a in FAMILIES[b] or b in FAMILIES[a]


def _overlaps_one(excess):
    low,high=excess
    return low<=1 and (high is None or high>=1)


def _graph(query, card):
    q,c=query["scope"],card["scope"]
    if q["cycles"]!=c["cycles"]:
        return "different_semantics", ["Induced and ordinary subgraph counts cannot be interchanged."]
    if q["baseline"]!=c["baseline"]:
        return "threshold_mismatch", ["A fixed polarity edge count and the true extremal threshold need an equality proof in this order family."]
    if not _intersects(q["orders"],c["orders"]):
        return "disjoint_order_family", ["The source and request cover different vertex orders."]
    if card["direction"]=="reported_counterexample":
        if not _overlaps_one(q["excess"]):
            return "threshold_mismatch", ["The claimed examples have exactly one excess edge."]
        if query["conclusion"]=="sqrt_order" and c["orders"] in FAMILIES[q["orders"]]:
            return "reported_counterexample_targets_request", [
                "A claimed unbounded subsequence with little-o of square root would negate the requested universal lower bound.",
                "Check the preprint proof and its version independently before declaring a resolution.",
            ]
        if query["conclusion"]=="o_sqrt_subsequence" and c["orders"] in FAMILIES[q["orders"]]:
            return "reported_same_conclusion", [
                "This preprint reports the same type of subsequence, not a replayed certificate.",
            ]
        return "different_conclusion", ["Little-o of square root does not give an exact cycle count."]
    if query["conclusion"] not in ("q_minus_one","sqrt_order","at_least_two"):
        return "different_conclusion", ["The article gives a lower bound, not a low-cycle construction."]
    missing=[]
    if q["orders"] not in FAMILIES[c["orders"]]:
        missing.append("The documented order family does not cover all requested sizes.")
    if q["quantifier"]=="all":
        missing.append("The source requires sufficiently large q.")
    if q["excess"][0]<1:
        missing.append("The requested interval includes zero excess, outside the stated lower bound.")
    if missing:
        return "restricted_subfamily",missing
    justification=["The source’s q−1 lower bound applies in the stated order family for sufficiently large q."]
    if q["excess"]!=[1,1]:
        justification.append("For ordinary subgraph counts, delete excess edges down to the documented threshold; deletion cannot create four-cycles.")
    if query["conclusion"]=="sqrt_order":
        justification.append("For q≥2, 9(q−1)²−(q²+q+1)=(q−2)(8q−3)+2>0.")
    if query["conclusion"]=="at_least_two":
        justification.append("For q≥3, q−1≥2.")
    return "prior_result_covers_request",justification


def _power_cycles(query, card):
    q,c=query["scope"],card["scope"]
    if q["cycles"]!=c["cycles"]:
        return "different_semantics", ["These results concern ordinary cycles, not induced cycles."]
    if query["conclusion"]=="four_or_eight" and card["conclusion"]!="four_or_eight":
        return "different_conclusion",["A power-of-two cycle may have length 16 or more, not necessarily 4 or 8."]
    reasons=[]
    if q["min_degree"]<c["min_degree"]:
        reasons.append("Still require minimum degree at least three.")
    if c["max_order"] is not None and (
        q["max_order"] is None or q["max_order"]>c["max_order"]
    ):
        reasons.append(f"This claim covers only graphs on at most {c['max_order']} vertices.")
    a,b=q["forbidden_induced_path_order"],c["forbidden_induced_path_order"]
    if b is not None and (a is None or a>b):
        reasons.append(f"The source needs exclusion of an induced path on {b} vertices.")
    a,b=q.get("max_diameter"),c.get("max_diameter")
    if b is not None and (a is None or a>b):
        reasons.append(f"The source needs a nonempty graph with finite diameter at most {b}.")
    if reasons:
        return "restricted_subfamily",reasons
    if card["direction"]=="reported_finite_bound":
        return "reported_same_conclusion",[
            "The preprint reports coverage of this finite range. Its verification artifacts have not been replayed here.",
            "Do not report the same finite range as original discovery.",
        ]
    if card["direction"]=="reported_prior_bound":
        return "reported_same_conclusion",[
            "The external source reports this result on the specified restricted family. No proof was replayed here.",
            "Do not promote an external report into a local mathematical verdict.",
        ]
    return "prior_result_covers_request", [
        "The hypotheses imply the documented P10-free regime.",
        "A 4- or 8-cycle has the required power-of-two length.",
    ]


def _rooted(query, card):
    q=query["scope"]
    missing=[]
    if not q["acyclic"]:
        missing.append("Prove that the undirected carrier is a forest.")
    if q["outdegree"]!="zero_roots_one_nonroots":
        missing.append("Prove zero outdegree at each root and one at each other vertex.")
    if missing:
        return "missing_hypotheses",missing
    if q["setting"]!="paired_state_forest":
        return "strategy_transfer_with_explicit_obligations",[
            "This is a new representation of the paper's count argument, not the paper's asserted scope.",
            "Independently check each tree component's edge count and the orientation balance.",
        ]
    return "prior_result_covers_request",[
        "The paired-state forest case with its outdegree law is exactly the cited counting lemma.",
    ]


def _topology(query,card):
    q,c=query["scope"],card["scope"]
    if q["maps"]!=c["maps"]:
        return "different_semantics",["A binary product map and a composition are different constructions."]
    p=set(q["premises"])
    for a in ("f","g"):
        if a+"_homeomorphism" in p:
            p.add(a+"_continuous")
    missing=sorted(set(c["premises"])-p)
    if missing:
        return "missing_hypotheses",["Still require "+", ".join(missing)+". Local continuity is not a global condition."]
    if query["conclusion"]=="homeomorphism":
        return "different_conclusion",["This result proves continuity, not inverse continuity or bijectivity."]
    if query["conclusion"]=="pointwise_continuous":
        return "prior_result_covers_request",["A continuous map is continuous at each point of its domain."]
    return "prior_result_covers_request",["Both component continuity hypotheses and the product-map construction match."]


def _logic(query,card):
    if query["conclusion"]!=card["conclusion"]:
        return "different_conclusion",["The source concerns conjunction, not the requested rule."]
    return "prior_result_covers_request", [
        "This Lean declaration states the constructive equivalence; the forward direction and the classical specialization also follow."
    ]


def screen(claim):
    q=_claim(claim)
    match={"c4_supersaturation":_graph,"power_two_cycles":_power_cycles,
           "rooted_forest":_rooted,"topological_map":_topology,"propositional_logic":_logic}
    records=[]
    for card in CARDS:
        if card["family"]!=q["family"]:
            continue
        role, obligations=match[q["family"]](q,card)
        actionable=role in {"reported_counterexample_targets_request","reported_same_conclusion",
                            "prior_result_covers_request","restricted_subfamily","missing_hypotheses",
                            "strategy_transfer_with_explicit_obligations"}
        record=dict(card_id=card["id"],role=role,
                    source_scope=deepcopy(card["scope"]),source_conclusion=card["conclusion"],
                    evidence_direction=card["direction"],reasons=obligations,
                    references=[deepcopy(SOURCES[s]) for s in card["source_ids"]],
                    suggested_strategy=list(card["method"]) if actionable else [],
                    proof_imported=False)
        records.append(record)
    rank={
        "reported_counterexample_targets_request":0,"reported_same_conclusion":1,
        "prior_result_covers_request":2,"restricted_subfamily":3,
        "strategy_transfer_with_explicit_obligations":4,"missing_hypotheses":5,
    }
    records.sort(key=lambda row:(rank.get(row["role"],9),row["card_id"]))
    roles={row["role"] for row in records}
    if "reported_counterexample_targets_request" in roles:
        priority="audit_versioned_preprint_before_new_research"
    elif "prior_result_covers_request" in roles:
        priority="inspect_and_replay_prior_result_do_not_claim_novelty"
    elif "reported_same_conclusion" in roles:
        priority="audit_versioned_preprint_before_new_research"
    elif "restricted_subfamily" in roles:
        priority="use_known_subfamily_to_bound_scope"
    elif "strategy_transfer_with_explicit_obligations" in roles:
        priority="execute_the_extracted_rule_with_checked_obligations"
    else:
        priority="no_covering_card_in_this_small_catalog"
    result=dict(status="screened",scope=GUARD,priority=priority,claim=q,matches=records,
                novelty="not_assessed",proof_imported=False,
                provenance=dict(version=VERSION,claim_digest=key(q),
                                catalog_digest=key([CARDS,SOURCES])))
    if q["family"]=="c4_supersaturation":
        result["workflow"]=list(ARTICLE_WORKFLOW)
    return result


def root_balance(instance):
    """Execute the benign component-counting abstraction, not the paper proof."""
    _field(instance,("vertices","edges","roots"))
    n,edges,roots=(instance[k] for k in ("vertices","edges","roots"))
    if type(n) is not int or not 1<=n<=256:
        raise ValueError("finite exercise needs 1..256 vertices")
    if type(roots) is not list or len(roots)>n or any(type(v) is not int or not 0<=v<n for v in roots):
        raise ValueError("invalid root list")
    rset=set(roots)
    if len(rset)!=len(roots) or type(edges) is not list or len(edges)>n*(n-1)//2:
        raise ValueError("duplicate root or invalid edge list")
    used=set()
    out=[0]*n
    adj=[set() for _ in range(n)]
    for e in edges:
        if (type(e) is not list or len(e)!=2
            or any(type(v) is not int or not 0<=v<n for v in e)
            or e[0]==e[1]):
            raise ValueError("edge must orient two distinct vertices")
        a,b=e
        p=(min(a,b),max(a,b))
        if p in used:
            raise ValueError("an undirected edge may be oriented once only")
        used.add(p)
        adj[a].add(b)
        adj[b].add(a)
        out[a]+=1
    scope="only the finite oriented forest submitted to this exercise; not a general proof imported from literature"
    source=deepcopy(SOURCES["M432"])
    for i,d in enumerate(out):
        if d!=(0 if i in rset else 1):
            return dict(status="premises_not_satisfied",scope=scope,
                        reason="outdegree law",vertex=i,outdegree=d,reference=source)
    seen=set()
    comps=[]
    for v in range(n):
        if v in seen:
            continue
        queue=[v]
        g={v}
        seen.add(v)
        for a in queue:
            for b in sorted(adj[a]-g):
                queue.append(b)
                seen.add(b)
                g.add(b)
        edges_n=sum(len(adj[x]) for x in g)//2
        if edges_n!=len(g)-1:
            return dict(status="premises_not_satisfied",scope=scope,reference=source,
                        reason="undirected component is not acyclic",vertices=sorted(g))
        roots_g=sorted(rset & g)
        total=sum(out[x] for x in g)
        if total!=edges_n or len(roots_g)!=1 or total!=len(g)-len(roots_g):
            raise AssertionError("component balance invariant disagreement")
        comps.append(dict(vertices=sorted(g),roots=roots_g,edge_count=edges_n,total_outdegree=total))
    return dict(status="computed",scope=scope,components=comps,reference=source,
                provenance=dict(version=VERSION,instance_digest=key(instance),
                                extraction="paper proof text, no NOUS individual-trace link"))
