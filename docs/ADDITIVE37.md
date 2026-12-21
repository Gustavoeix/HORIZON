# Exact additive method for bounded integer sets

Supply two explicit nonempty finite sets of ordinary integers. The method
certifies their sumset cardinality, representation multiplicities, additive
energy, and two lower bounds. It uses neither a modular group nor a hidden
set-recovery problem.

```python
from logos.additive37 import solve, verify

spec = {"A": [0,1,3,4,6], "B": [0,1,2,3,4]}
r = solve(spec)
assert verify(spec,r["certificate"]) == "proved"
assert r["sumset_size"] == 11
assert r["energy"] == 67
assert r["audit"]["cs_lower"] == 10
assert r["audit"]["path_lower"] == 11
```

## Independent counting certificates

For r(s) the number of ordered pairs with a+b=s, the additive energy is
the sum of r(s)^2. Cauchy–Schwarz gives the integer lower bound
ceil((|A||B|)^2 / E). The search builds its histogram directly over pairs;
replay independently heap-merges the sorted translates a+B. It checks
the energy by a different identity: every nonzero positive common
difference d contributes twice the product of the positive-difference
multiplicities of A and B. Zero differences contribute |A||B|. This
counts exactly those equalities a+b=a'+b' for which a-a'=b'-b.

## Constructive extra sums and a restricted inverse

Sort A and B, and walk the index grid from (0,0) to its opposite corner
with steps increasing one index. The sums along any such walk strictly
increase, giving |A|+|B|-1 distinct elements. A diagonal gadget stands
for two steps, increasing the first index and then the second. When
the two adjacent gaps are unequal, switching the order gives a second
middle sum. It lies strictly between the gadget endpoints, distinct
from the original middle and from every other point of the original
walk. Selected gadgets share no steps, so these open intervals are
disjoint and their extra values cannot coincide. A dynamic program
chooses the greatest number of such disjoint gadgets in this grammar.
Replay checks a concrete path and each extra sum rather than trusting
the optimizer. In the example the two extra witnesses are 2 and 6;
the bound is exact even though Cauchy–Schwarz falls short.

For minimum cardinality and both sets of size at least two, every
monotone path enumerates exactly the same increasingly ordered
sumset. At any grid cell admitting a diagonal step, compare two
complete paths that differ only in the order of those two steps:
their middle values must agree. Every adjacent gap of A must therefore
equal every adjacent gap of B, proving they are arithmetic progressions
with the same positive step. The converse follows by adding their
index intervals.

Let the defect be |A+B|−(|A|+|B|−1). If B is a progression of step d
and its number of gaps exceeds the defect, A can have at most defect
adjacent gaps different from d. Indeed, any k such gaps, with
k≤|B|−1, can be paired in order with k gaps of B; choose their
nonoverlapping diagonal gadgets and complete the path between them.
Each gives a new sum, so k cannot exceed the defect. Breaking A at
those exceptional gaps gives at most defect+1 consecutive progression
runs of step d. The rule also works with A and B interchanged. No inverse
classification is claimed when the hypothesis does not apply.

Sets contain at most 64 distinct integers each, of absolute value
at most 1,000,000. Search and replay share one logical work budget;
budget exhaustion returns open. This is an exact finite method and
a scoped inverse statement, not a new general additive theorem or
an Erdős solution.
