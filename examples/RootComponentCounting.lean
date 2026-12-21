import Lean.Elab.Tactic.Omega

/-!
Arithmetic core of the oriented-tree-component count described in
OpenAI/math, revision 25d68c071b4859f800ddbe07a3d51f37830104d2,
paper M432, Lemma root-components. The graph proof that produces these
hypotheses, and the rest of the paper, are outside this certificate.
-/
theorem root_component_count (q a : Nat)
    (nonempty : 1 ≤ q) (roots_bound : a ≤ q)
    (outdegree_count : q - a = q - 1) : a = 1 := by
  omega

#print axioms root_component_count
