# FORGE 1.1: design choices and scientific references

This revision uses research-time search and exact checking, not training.
Proposals, logged observations and scores are not theorem evidence. Adaptations
below concern algorithmic roles; they do not reproduce the published systems
or inherit their empirical results.

| Primary source | Transferable mechanism | Choice in FORGE |
|---|---|---|
| [AlphaEvolve](https://arxiv.org/abs/2506.13131) and [FunSearch](https://doi.org/10.1038/s41586-023-06924-6) | Separate generation, evaluation and improvement of executable candidates | Evolve bounded typed expressions, using failed mathematical obligations to guide recombination. Independently replay candidates before admission. No free-form code execution, large model population or model training. |
| [AlphaProof](https://doi.org/10.1038/s41586-025-09833-y) and [DeepSeek-Prover-V2](https://arxiv.org/abs/2504.21801) | Treat proof states and intermediate obligations as distinct objects | Share checked dependencies; preserve the original hypotheses. Keep decomposition, discard neural RL and the requirement to formalize during ideation. |
| [Tree of Thoughts](https://arxiv.org/abs/2305.10601) and [Graph of Thoughts](https://arxiv.org/abs/2308.09687) | Branch, backtrack and reuse intermediate results | Use named conjunctive premise sets and checked alternatives, rather than copying unverified prose between model calls. |
| [Solar-Lezama, verified functional synthesis](https://people.csail.mit.edu/asolar/SynthesisCourse/Lecture17.htm) | Counterexamples and verifier feedback guide program search | A witnessed failed candidate can steer construction, but no finite sample replaces the general check. |
| [Snell et al., test-time computation](https://arxiv.org/abs/2408.03314) | Allocate more search only where the additional computation may be useful | Use bounded local work units, and report CPU and wall clock separately. Do not infer provider tokens or claim their published cost multiplier. |
| [Mouret and Clune, MAP-Elites](https://arxiv.org/abs/1504.04909) | Retain structural alternatives rather than only the top aggregate score | Key a small candidate archive by unsatisfied mathematical obligations, retaining short representatives; not a full MAP-Elites reproduction. |
| [Manhaeve et al., DeepProbLog](https://arxiv.org/abs/1805.10872) | Separate generative scoring from symbolic semantics | Keep those roles separate, but do not import learned predicates or train the host. |
| [Colton, Bundy and Walsh, Automatic Concept Formation](https://ijcai.org/proceedings/1999/112) | Build candidate concepts, then test consequences and classify failures | Invent contextual ranks and intermediate factorizations with explicit applicability and replay. A useful construction in a supported grammar does not demonstrate unrestricted mathematical creativity. |

Research-paper provenance is not part of the proof kernel. No benchmark record
needs the historical corpus for live discovery.
