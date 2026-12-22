# Exact gate complexity of coordinate selection in affine products

**Research note.** The term below came from a finite table search in HORIZON. This note gives a mathematical proof extending the construction to an infinite family. Historical priority has not been assessed. The polynomial check is executable. The general implication from the polynomial criterion to the gate bound uses the proof in this note.

## The question

Let $A,B$ be nontrivial abelian groups of finite exponents $m,n$, respectively. Cyclic groups of these orders suffice. Write $F_t(a,b)=ta+(1-t)b$. On $A\times B$ the only allowed binary operation is

$$F((a,b),(c,d))=(F_u(a,c),F_v(b,d)).$$

Given two inputs $x=(a,b)$ and $y=(c,d)$, how many evaluations of $F$ are needed to return $(a,d)$ for all inputs? The cost model permits any straight-line circuit with fan-out, reuse of intermediate values and either order of arguments. Coordinate projections, inspection of labels and external arithmetic are unavailable.

## A family with any prescribed cost

**Theorem.** For any integers $u,v\ge2$ and $k\ge3$, put

$$Q_k(t)=t^{k-3}(t^3-t^2+t),\qquad m=Q_k(u)-1,\qquad n=Q_k(v).$$

For every pair of abelian groups of these exponents the minimum cost is **exactly $k$**. The same minimum holds for the opposite selector, by exchanging the inputs. The lower bound continues to hold even if arbitrary group elements may be supplied as fixed constants.

### Construction

Start with

$$z_1=F(x,y),\quad z_2=F(y,z_1),\quad z_3=F(z_1,z_2).$$

On either coordinate each wire has form $p(t)x+(1-p(t))y$. The first three coefficients are $t$, $t(1-t)$ and $t^2+t(1-t)^2=t^3-t^2+t$. For $j>3$ take $z_j=F(z_{j-1},y)$. This multiplies the coefficient by $t$. Thus the coefficient for $z_k$ acts as the identity on $A$ and as zero on $B$. This constructs the requested selector.

### Lower bound with shared subexpressions

Follow the coefficient of the first input through any circuit. On both coordinates it is the evaluation of the **same integer polynomial** $r$ at $u$ or $v$. Inputs have coefficients 1 and 0, and constants have coefficient 0. Every gate maps coefficients $a,b$ to $ta+(1-t)b$. Constant offsets have no effect because one can subtract two evaluations differing only in the first input.

Fix an integer $t\ge2$. Suppose the values of all coefficient wires so far span an interval $[L,U]$ of diameter $D$. A new value lies in $[L-(t-1)D,U+(t-1)D]$. It is a single point, so it can extend the old interval at only one end. The new diameter is at most $tD$. Initially the diameter is 1. After at most $k-1$ gates it is at most $t^{k-1}$. Both 0 and 1 remain in the interval, hence

$$|r(t)|\le t^{k-1},\qquad |r(t)-1|\le t^{k-1}.$$

For $t\ge2$,

$$Q_k(t)-t^{k-1}=t^{k-2}(t-1)^2\ge2.$$

Therefore $m>u^{k-1}$ and $n>v^{k-1}$. A selector would have $m\mid r(u)-1$ and $n\mid r(v)$ by the definition of group exponent. The diameter bounds force $r(u)=1$ and $r(v)=0$ as integers.

Finally $r(0)\in\{0,1\}$ because at zero each gate selects its second argument. Integer coefficients imply $u\mid r(u)-r(0)$ and $v\mid r(v)-r(0)$. The first forces $r(0)=1$ and the second forces $r(0)=0$. This contradiction proves the lower bound. It applies to circuits with reuse because the diameter argument counts each new wire once. $\square$

## A criterion for future discoveries

The same proof works for any constant-free $d$-gate program over one binary operation whose first-input coefficient $P$ satisfies $P(t)>t^{d-1}+1$ for all integers $t\ge2$. Set $Q_k(t)=t^{k-d}P(t)$ for $k\ge d$. The lower bound is unchanged.

PRISM tests a sufficient condition. The coefficients of $P(2+w)-(2+w)^{d-1}-1$ must be nonnegative with strictly positive constant term. AXIOM re-evaluates the circuit at $d+1$ distinct integers and checks both polynomial identities there. Each polynomial has degree at most $d$, so these checks suffice by interpolation. For the discovered program the residual is $1+5w+4w^2+w^3$.

## What was actually discovered

The [input](../examples/prism-hidden.json) supplies a scrambled binary operation on 35 labels. Its benchmark generator uses orders 5 and 7 with parameters 2 and 3. PRISM sees neither the labels' coordinates nor these parameters. It recovered two compatible partitions and the three-gate term above. On that input $P(2)=6$ and $P(3)=21$, so the term works. The main theorem with $u=2,v=3,k=3$ instead uses exponents **5 and 21**. These are distinct claims. The finite example motivates the construction without being the proof of the infinite result.

Run `python -B -m benchmarks.selector_family` to enumerate all ordered gate programs with $k-1$ gates for $k=3,4,5$ and $u,v=2,3,4,5$. Earlier outputs are checked as well. The small checks do not replace the proof.

## Exact cost on the original 35-element structure

For the original orders 5 and 7 and parameters 2 and 3, the same three gates are optimal. Here the general size bound for the second factor is insufficient. A separate argument uses the leading coefficient.

Suppose at most two gates suffice. The diameter estimate gives $-3\le r(2)\le4$ and $-8\le r(3)\le9$. The congruence $r(2)\equiv1\pmod5$ forces $r(2)=1$. Thus $r(0)=1$, so $r(3)\equiv1\pmod3$. Among the multiples of 7 in the second interval, only 7 has that residue.

As $r$ has degree at most two, $r(0)=r(2)=1$ forces $r(t)=1+c t(t-2)$. Then $r(3)=7$ gives $c=2$. But a two-gate coefficient polynomial has quadratic coefficient in $\{-1,0,1\}$. Indeed, in the last gate $b+t(a-b)$, each of $a,b$ is either a constant coefficient wire or the output of the same first gate. That first gate has slope in $\{-1,0,1\}$. The slope difference can never have magnitude two. This contradiction proves optimality even with shared wires and fixed constants.

The three-gate construction transfers through the label permutation. The two-gate exclusion above relies on the known benchmark generator. The finite verifier checks the learned projections and selector directly on the table.
