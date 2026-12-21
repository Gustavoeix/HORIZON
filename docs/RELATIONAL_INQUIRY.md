# Inventing an auxiliary representation

This operator starts from a typed relational description, not from a catalog
entry naming a proof to retrieve. It asks: **which composition of the available
observations retains the entire target?** Without supplied observations it
asks: **which unnamed local construction can be defined once and reused?**
A natural-language claim is not an input to this checker.

## Worked example

    {"kind":"relational_view_invention","signature":{"arc":2},
     "target":{"head":["a","e"],"body":[["arc","a","b"],["arc","b","c"],
              ["arc","c","d"],["arc","d","e"]]},
     "views":{},"max_atoms":2}

Here the goal says that an arbitrary binary relation admits a four-step walk
from `a` to `e`. No auxiliary object or desired rewrite is supplied. The
search invents `D(s,t) := exists u. arc(s,u) and arc(u,t)` and returns
`exists c. D(a,c) and D(c,e)`. It discovers the internal and boundary
variables by their occurrences, not by the predicate or variable names.
Replacing `views` with an explicit dictionary restricts plans to compositions
of those views. Unary labels, directed/non-symmetric relations, mixed arities,
joins, repeated variables and Boolean target queries are supported. Another
control invents “owns a blue object” for two unrelated owners; it does not
match a remembered graph-path rule.

## Search and correctness

1. With no named views, enumerate connected fragments of two or three
   different atoms. Canonicalize each up to variable naming and atom order,
   retaining precisely the observable/referenced boundary. Pack equal
   fragments at disjoint occurrences, invent their shared auxiliary
   definition, and keep original atoms outside the replaced sites.
2. With a supplied vocabulary, match each view against the target's canonical
   facts. Enumerate only calls supported by these matches. Try a structural
   cover (rarest remaining fact first) before a size-bounded subset search.
   An indexed homomorphism search orders the remaining obligations dynamically.
3. Expand each candidate. **Fresh existential variables are mandatory for
   every use.** Produce two explicit maps, between the original atom pattern
   and the expansion, that fix all distinguished variables. The separate
   checker performs no search: it checks the complete signature, goal,
   source identity, legal vocabulary, definition, original/free variables,
   capture-avoiding expansion and both maps. Such a map from pattern A to B
   proves `B => A` by composing it with a satisfying assignment of B; the
   reverse map gives the other inclusion. Thus the result is equivalent for
   every interpretation of the declared relation symbols, not just the tested
   finite databases. This is the classical conjunctive-query homomorphism
   principle, not a new theorem. The invention is relative to the inputs.
4. A pair of observations `exists y.R(x,y)` and `exists y.S(y,z)` alone
   cannot warrant `exists y.(R(x,y) and S(y,z))`: their private witnesses
   may differ. A cover of both predicates is then rejected, not promoted.

API: `frontier.forge.ideas54.discover(problem,budget=10000)` and
`verify(problem,certificate)`. A verified plan contains both complete witness
maps; `open` is inconclusive. Work counts explicit candidate, matching and
mining steps, not time, tokens or byte allocations. A 24-atom walk with a
two-step view has 23 eligible calls. The guarded cover finds one 12-call
rewrite with 129 logical work units and only one submitted candidate instead
of exhaustively considering the `2^23-1` subsets. This is a constructed control,
not a runtime comparison against an optimized query-rewriting system.

## Limits

Positive conjunctive queries with set semantics, one universe, no constants,
inequalities, negation, bag semantics, recursion, domain axioms or new proof
of an arbitrary mathematical conjecture. At most 24 target atoms and
up to 16 named views, each with at most 12 atoms. The motif miner does not
claim exhaustiveness, global minimum description length, physical runtime
speedup of the new plan, scientific novelty or general creativity. Index
construction and certificate replay have syntax caps independent of the
search counter. `max_atoms` bounds the proposed plan, not the source target.

**Measured proposal ablation.** The test suite disables the cover heuristic
on a 12-atom path, keeping the same candidate vocabulary, dynamic indexed
joins, head filter, work budget (20,000), certificate producer and verifier.
Size-ordered enumeration and cover-first both return an equivalent 6-call
plan. The former submits 207 candidate plans (1,833 work units); the latter
submits 1 (63 units). These are deterministic operation counts, not tokens.
