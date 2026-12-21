import Mathlib.Topology.Constructions.SumProd

namespace FrontierExample

/-- Independent kernel check of the composed symbolic-diagram example.
All three maps are arbitrary; the displayed properties remain hypotheses. -/
theorem composed_continuous_injection
    {A B C D E : Type*} [TopologicalSpace A] [TopologicalSpace B]
    [TopologicalSpace C] [TopologicalSpace D] [TopologicalSpace E]
    (f : A → B) (g : C → D) (k : B × D → E) (h : A × C → E)
    (hf : Continuous f ∧ Function.Injective f)
    (hg : Continuous g ∧ Function.Injective g)
    (hk : Continuous k ∧ Function.Injective k)
    (diagram : h = k ∘ Prod.map f g) :
    Continuous h ∧ Function.Injective h := by
  rw [diagram]
  exact ⟨hk.1.comp (hf.1.prodMap hg.1), hk.2.comp (hf.2.prodMap hg.2)⟩

#print axioms composed_continuous_injection

end FrontierExample
