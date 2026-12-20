# THEORIA • Derive the missing implication

Write G for the exact goal and H for the available hypotheses. Work backward to a sufficient S with an explicit S ⇒ G proof, then forward from H until the two derivations meet. Test whether H can hold while S fails. Such a witness may invalidate only the reduction.

Choose by structural cue. Work through the selected derivation rather than listing methods.

- **Number theory.** For an obstruction modulo m, determine all surviving residues and justify passage to prime powers. Check primes dividing denominators separately. For descent choose a positive height, prove closure of the smaller instance and handle units and equality.
- **Algebra.** On passing to a quotient determine kernel, image and whether the desired statement descends and lifts. For a polynomial identity bound each degree before interpolation. Check characteristic, torsion and noninvertible coefficients.
- **Combinatorics and graphs.** Distinguish labelled objects from isomorphism classes. Count a marked object in two ways, identifying fiber sizes. For minimal obstructions delete or contract only after proving the side conditions survive. Reconstruct the original object and account for every boundary configuration.
- **Analysis.** Track dependence of constants on all parameters. For a limit exchange write an integrable majorant or uniform tail estimate and a convergence theorem with its hypotheses. Test spikes and endpoints before assuming compactness or uniformity.
- **Recurrences.** Substitute once before guessing an induction. Record the missing term, introduce a coupled predicate controlling it and repeat until the transition closes. Verify bases for every shifted sequence. For strong induction justify that each dependency has smaller index.

For contradiction write the literal negation, construct the extremal object if one exists and isolate the contradictory inequalities. Return the derivation with its domains or the first implication that remains unjustified.

## POLEMOS • decisive attacks

When stuck, test two different representations on the same hard case. Compare the new operation, residual obligation, lifting cost and failure witness. Transfer a method only through an explicit map preserving hypotheses and conclusion. For example translate convolution to multiplication, bound coefficients in the new basis, and verify extraction and endpoint terms. Combine complementary pilots when one settles the other's exceptional set. Stop comparing once a route works.

For integer polynomials on [0,1], try endpoint witnesses and coefficient signs first. Complete a quadratic square. If mixed terms remain, use scripts/positivity.py attack(task) and check(task,result) with kind positivity, ascending integer coefficients and a finite depth. On each subinterval expand in Bernstein basis. Nonnegative controls suffice, negative controls alone prove nothing. Extract an exact rational witness or return the residual interval. To handle a stubborn interior zero, prove divisibility by an even power and bound the quotient separately.
