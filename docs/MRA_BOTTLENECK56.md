# APEX: conditional bottlenecks and alternative repairs

**Question.** Given explicit facts H, finite positive ground implications R,
prospective extra assumptions G, and target T, what can actually block the
current proof portfolio? Gaps are switches for *allowing assumptions*, not
claims that those assumptions are true and not bans on deriving them. This
is a statement about a declared portfolio, not intrinsic mathematical hardness.

`kind:reasoning_bottleneck` takes exactly the keys in this example:

```json
{"kind":"reasoning_bottleneck","hypotheses":["base"],"goal":"T",
 "gaps":["key","a","b","unused"],"rules":[
 {"id":"left","premises":["base","a","key"],"conclusion":"X"},
 {"id":"right","premises":["b","key"],"conclusion":"X"},
 {"id":"finish","premises":["X"],"conclusion":"T"}]}
```

Here every inclusion-minimal repair is `{key,a}` or `{key,b}`. The bottleneck
common to both is `key`; `a` and `b` are alternatives. Simultaneously withholding
both alternatives is also a minimal cut. `unused` is irrelevant. This does
not prove `key` or `T` from `base`. Use the selector's checked candidate
provenance to distinguish available insights from hypothetical repairs.
A gap may also be derived from other assumptions, in which case withholding
permission to assume it does **not** make it false.

**Receipt.** Each minimal repair includes a forward derivation. Each minimal
cut includes an original-rule countermodel containing all original facts and
every non-cut gap, but omitting the target. Every gap subset must either extend
a demonstrated repair or avoid every member of some demonstrated cut, never both.
The reader checks this partition and irredundancy independently of the proposal
algorithm. It rejects stale packets (complete contract digest), forged steps,
unclosed models, omitted alternatives, and unknown gaps. If the goal follows
already, the repair boundary is [∅] and the cut boundary is empty. If the goal
fails even with every gap, the cut boundary is [∅], with no mandatory singleton.

**Algorithm and scope.** The solver visits only the backward cone, uses an indexed
Horn closure, and skips supersets of a successful repair. Missing-gap cuts are
the complements of maximal failing sets. Input limits: 96 atoms, 96 primitive
rules, 10 distinct named gaps; at most 1,024 assignments. Exact boundaries can
be exponentially large. The tariff charges projected rule/premise visits, subset
decisions, and subset-neighbor tests. Parsing, capped indexing, receipt copying
and secondary replay are outside the search tariff. Exhaustion produces only
`open`, never a claim of necessity. A diagnostic receipt proves this conditional
analysis, not a missing premise or a theorem with no extra assumptions.

**Reproduce.** `python -B -m unittest discover -s tests -p test_bottleneck56.py`
independently compares both boundaries on 192 Horn portfolios to an oracle
enumerating every propositional interpretation. The suite also includes cyclic,
already-proved, unreachable, irrelevant and redundant cases, certificate mutation,
contract tampering and exact-budget boundaries. These tests concern the finite
contract; they do not establish research-level performance or host token gains.
