# Directing an open investigation

Start with the quantifier or inference that stands between the current evidence and the desired theorem. For example, a decrease along one move says little about whether every initial state admits a finite path to the boundary. The [example mission](../examples/research-direction.json) keeps that existence question central.

## Start and continue

Run these commands from the checkout. The first opens or reuses a local mission. The second projects only the original statement, central gap and an independent challenge. The third schedules any eligible work. A resume without fresh material can legitimately use zero search units.

```sh
python -B -m horizon.harness 'HORIZON CHECK'
python -B -m horizon.harness 'HORIZON RESEARCH' - < examples/research-direction.json
python -B -m horizon.harness 'HORIZON STATUS' '{"engine":"inquiry","mission":"boundary-demo","blind":true}'
python -B -m horizon.harness 'HORIZON RESUME' '{"engine":"inquiry","mission":"boundary-demo"}'
```

A spec has a statement and one or more gaps with IDs and questions. With several gaps, set `central` to one ID. The host chooses it by inspecting the desired conclusion. A goal supplied at the start is a typed interpretation of the stated problem. Without one, work can begin immediately. A later [formalize proposal](OPEN-INQUIRY54.md) records an interpretation and outstanding modeling assumptions. Changing the statement, assumptions or bound goal requires a separate branch of the investigation.

For a missing witness, use [metasynthesis](METASYNTHESIS.md) with the available principles and leave the operation to be constructed open. The host can also supply new ideas in `proposals` on RESEARCH or RESUME. Here is a minimal untyped rival for the example.

```json
{
  "engine": "inquiry",
  "mission": "boundary-demo",
  "proposals": [{
    "action": "approach",
    "gap": "policy",
    "id": "closed",
    "idea": "Search for a nonempty set of counters whose total stays positive.",
    "bridge": "Starting with one such unit could then never lead to zero.",
    "discriminator": "Does every move preserve positive total on this set?"
  }]
}
```

An optional `test` is a native typed contract. Set `expect` to `proof` or `refutation`. The prediction concerns this particular approach. The original text remains open even when a typed test succeeds.

## What changes the direction

1. Try the bound target first. For first-order consequences, use term images and recursive cuts if the direct proof misses. After checking compatible relations, try composing them back to the exact original endpoints. Applicable comparison problems can also use automatic quotient synthesis.
2. Rank disagreement first, then predictions supported by checked premises. For fresh tests prefer a representation with low overlap with its nearest attempted neighbour. The overlap score uses Jaccard similarity on mathematical features, including signed polynomial supports, clause literals, guarded moves and graph neighbourhood degrees. This ordering is heuristic.
3. Each approach may list earlier executable routes in `via`, for example `"via":["count","lift"]`. The route requires all of their declared predictions, recursively. This is a scheduling constraint. It carries no logical authority. A failed prediction blocks its dependent branch. A new test in the same language remains eligible regardless of the number of past attempts. A successful chain can continue through the whole budget. No contract family is suspended.
4. The next assignment moves from construction to a challenge from the negation. After two stalled predictions or a vacuous control, ask for a new instrument. Follow the obstacle into cases the current language conflates. Seek a prediction, a counterexample and a proof of how it lifts. No score is awarded for the name or amount of prose.
5. A replayed exact goal leads to review of the correspondence with the statement. The flags `typed_goal_status` and `text_status` deliberately remain separate. Inconsistent premises, partial bounds and host observations cannot solve the question.

The [manual INQUIRY protocol](OPEN-INQUIRY54.md) remains available for explicitly chosen experiments and historical replay. Its full agenda can include noncentral exploratory work. The direction policy applies to RESEARCH with a spec. Ordinary RESEARCH with `prism` still answers one declared contract.

## Discovering a correspondence

When there are distinct mathematical vocabularies, give [metasynthesis](METASYNTHESIS.md) their separate inference rules. Keep the proposed dictionary and the desired bridge out of the premises. On a stalled goal the controller can [align theories and test new conjectures](CORRESPONDENCE.md). Treat the transported implication as an obligation. A countermodel to the formal premises is a reason to check the interpretation.

For linear additive counts, supply the equations as an `additive_density` problem. The same discovery mechanism can propose a group model of a graph pattern. Check the sampling measure, repetitions and return to the original problem before using any quantitative bound.

## Mathematical equivalence and strategy

A strategy key includes the gap, normalized mathematical question, predicted polarity and the recursively normalized set of premise strategies. The same question with different dependencies can share a search while retaining independent routes. A differently encoded question with the same dependencies counts once for diversity. If the first language is inconclusive a different language can still be tried. Each exact certificate is replayed only against its original packet.

- Real binary quadratic forms and real univariate quadratics are compared by dehomogenization. Continuity handles the missing line. Positive rescaling, trailing zeros and supported polynomial sums are normalized while retaining the domain.
- Universal formulas are distributed into clauses within a work limit. Function-free clauses can cross between relational and first-order syntax. Ordered arguments, nested function terms, equality orientation, variable sharing and the distinction between premises and conclusion are preserved. Equality endpoints can be exchanged. Predicate names remain significant.
- Graph patterns are canonicalized under relabelling independently of the enumeration limits of individual solvers. Injective counts and homomorphism densities remain separate. Guarded translations ignore rule order and exact duplicates.
- Unsupported languages keep their interpreted or exact packet identity. Prose-only routes use normalized bridge and discriminator text. No semantic equivalence is inferred from arbitrary prose.

Graphs, clauses and schematic rules share a finite relation canonicalizer. It splits components, refines partitions and branches on unresolved vertices. It suppresses a branch only after checking a transposition preserves the relation. Keys use the full labelled rows. Local colors alone cannot distinguish a long cycle from several short ones. Schematic rule names, local variable names and premise order can change while the constraints on shared arguments remain fixed. On exhaustion of the 250,000-unit normalization budget, the scheduler falls back to interpreted or exact identity. Input parsers still have size limits. This can miss equivalences.

The [graph experiments](TREE-GLUING.md) show automatic auxiliary discovery from a recognizable extremal expression, obstruction search, and a learned gluing operator for an infinite family. Use the separate `derived_theory` and `auxiliary` fields to distinguish results on the target from related consequences.

## A control can be mathematically true

In a one-element structure with both predicates true, the effective implication is `[1,1]`. The preflight reads the parsed formula, interpreted symbol tables and actual order. It detects equal interpretations, a constant true consequent or an empty antecedent in supported universal implications. It also checks simple first-order circularity and conjunctions made entirely of controls. An inquiry parks the test before native search. A control bound as the original target prompts repair. A genuine standalone finite question remains verifiable with its scope and relevance warning.

Bound variable names, unused vocabulary and consistently renamed finite predicates do not produce different experiments. An effective key guides scheduling only. Proofs always use the complete original contract. This is a conservative set of patterns, with no general equivalence test for mathematics or prose. In particular, second-order bindings and synthesis have their own semantics. A false singleton implication can still supply a relevant negative test.

## Discovering a missing distinction

The following proposals illustrate a conflict on four host-supplied examples. Send them in separate rounds to inspect the intermediate obstacle.

```json
[
  {"action":"contrast","gap":"policy",
   "cases":["a","b","c","d"],"outcomes":[0,1,1,0],
   "observables":{"row":[1,1,2,2]}},
  {"action":"contrast","gap":"policy",
   "observables":{"column":[1,2,1,2]}}
]
```

The first observation leaves a collision between a and b. The controller asks for a quantity separating them. It then constructs a tuple of observables by repeatedly taking the column separating the most unresolved opposite pairs. Here both row and column are needed. The case list and labels are fixed per gap. Renaming a column or recoding its values with the same partition adds no distinctions and is rejected. The panel supports 2–32 cases and at most 32 columns. The procedure is greedy and has no minimality guarantee.

Labels and values come from the host. Even a column leaking the answer could fit a panel. Define measurements independently of the labels and attack the resulting rule on fresh examples. The next obligation is a general lifting lemma. No observation is admitted as a logical premise.

## A global instrument for guarded translations

[Try the target](../examples/prism-reachability.json) with RESEARCH, PRISM DISCOVER or APEX. Each move is enabled for vectors x ≥ g coordinatewise and sends x to x + δ. Inputs must satisfy g ≥ 0 and g + δ ≥ 0. The question is whether **every** initial vector in ℕᵈ admits **some finite** path to zero.

For a positive certificate, interleave breadth-first searches from the unit vectors. Discover a word that replaces one unit by a combination of previously reduced units. Add that word to the strategy and search again on the remaining axes. The checker reconstructs all intermediate guards and requires every axis exactly once.

If a word sends eᵢ to v, it sends eᵢ + z to v + z for every nonnegative residual z. This follows by induction on the word because the guards are upward closed and all updates are translations. Apply the replacement at the highest occupied axis in the learned order. Its count falls by one, higher counts are unchanged and only earlier axes can gain units. The reversed tuple of counts decreases lexicographically in ℕᵈ. Thus the strategy terminates on every initial vector.

In the example, the first two moves consume one x together. The third replaces one y by two x. First convert all y, then consume all x. Repeating the first move forever is also possible whenever x is positive. This illustrates the difference between existence and termination of every trajectory.

For a negative certificate, search for a nonempty coordinate subset S on which positive mass persists. The smallest possible enabled output mass from a state positive on S is max(1, Σ gᵢ) + Σ δᵢ with sums over S. Replay checks that this is positive for every move. A unit on S is then a counterexample. Search supports 1–8 dimensions, 1–32 moves, words of length at most 32 and 4,096 visited states per axis per search. Failure of both constructions leaves the goal open.

### Complete decision with one counter

For one nonnegative counter, unit reachability is necessary and sufficient by translation. With sufficient work the procedure decides every valid one-counter packet. It first handles a direct drain from one and the absence of a possible last step. Otherwise a move adding a positive amount at one is necessary, since the only possible decrease there is a direct drain. A common divisor larger than one of all increments is an obstruction.

For sufficiency take a drain of size b enabled at b. With gcd one, extended Euclidean division supplies a linear combination of increments congruent to −1 modulo b. Reduce each coefficient modulo b to make it nonnegative. Pump by a multiple of b moves until above every guard plus the total negative cost of the combination. Execute the combination and drain the resulting multiple of b. Replay checks the first and last pre-state of every constant-step run, which suffices for all intermediate guards by monotonicity. This avoids any word-length limit on the expanded one-counter path. The bounded multidimensional search can still return open.

## Private state, inference and evidence

A named mission stores the spec and replayable journal locally under a separate inquiry reference. Compact replies omit them. Use STATUS with `detail:"full"` to recover both. Pass `spec` and `checkpoint` to PRISM INQUIRY VERIFY. For an ordinary native certificate replay its exact target through VERIFY. A journal replay attests to its evidence, never to the provenance of proposals or truth of the prose.

Without a mission, pass a portable checkpoint on each round. Use `evaluation:true` without a mission for a held-out run. No research library, network, external model or agent starts automatically. The search budget counts scheduling and native exploration. Replay and serialization still consume CPU.

A trusted Python application can call `horizon.investigation.drive(spec, propose, budget=..., turns=..., token_cap=...)`. The callback receives a brief and a prepaid token grant and returns a proposal, a list or None. The host must enforce the grant and use fresh model contexts for independent work. The controller reserves the entire grant, limits calls and stops after repeated unproductive proposals. It never reports the reservation as measured spend. Treat proposal text as untrusted data.

## Reproduce the controls

```sh
python -B -m benchmarks.research_direction
python -B -m unittest discover -s tests -p 'test_research_direction.py'
python -B -m unittest discover -s tests -p 'test_uniform_reachability.py'
```

The scripted benchmark compares six rounds with the same proposals, search work, decisions and final replayed checkpoint. It includes a full export in the compact arm and the same final verification in both arms. For offline token counts, run the following with Node and js-tiktoken 1.0.21 available.

```sh
python -B -m benchmarks.research_direction --packets | node -e '
const enc = require("js-tiktoken").getEncoding("o200k_base")
const logs = JSON.parse(require("fs").readFileSync(0, "utf8"))
for (const [mode, messages] of Object.entries(logs))
  console.log(mode, messages.reduce((n, m) => n + enc.encode(m).length, 0))
'
```

These counts cover canonical JSON in both directions. They exclude host reasoning, tool wrappers, preparation, code generation, documentation and model-specific billing. See [measurements](../BENCHMARKS.md#directed-research) for scope.
