# Exact Fourier analysis of radial heat

Run `FRONTIER FOURIER HEAT` with
`{"fourier37_spec":{"dimension":4,"profile":[9,3,1,3,9],"steps":3}}`.
Each entry is a nonnegative rational temperature at one Hamming weight. Use an
integer or a numerator/positive-denominator pair. The verifier accepts the
same specification and the returned certificate through `FRONTIER VERIFY`.

This is heat on the finite hypercube restricted to **radial temperature
profiles**, not a general transform on arbitrary functions or a theorem
prover for unrestricted Fourier analysis. The one-step operator keeps half of
the current temperature and averages the rest over neighbors:

\[
(T f)(j)=\tfrac12 f(j) + \tfrac{j}{2d} f(j-1)
          + \tfrac{d-j}{2d} f(j+1).
\]

Missing boundary terms have coefficient zero. The radial stationary weight
of layer \(j\) is \(2^{-d}\binom dj\). The real Krawtchouk modes are coefficients
of \((1-u)^j(1+u)^{d-j}\). Their squared norms under this stationary measure
are \(\binom dm\), and their eigenvalues are \(1-m/d\).

The solver evaluates the binomial coefficient formula and projects the input
onto the modes with exact rational arithmetic. Independent replay checks the
integer mode table against its three-term recurrence, its full weighted Gram
matrix, and the eigen-equations. It runs heat directly in layer space to
recheck the final profile, then independently checks mass conservation,
Parseval, and the variance. If \(m_*\) is the first nonzero nonconstant mode,
the variance at time \(t\) is at most its initial variance times
\((1-m_*/d)^{2t}\). A constant profile remains constant. A single occupied
nonconstant mode realizes equality, as does time zero. The finite
diagonalization establishes the iteration law for that exact dimension;
the requested numerical endpoint is separately checked.

In the example, the only nonconstant mode has degree two, eigenvalue
one-half, and initial variance six. After three steps the exact variance is
\(3/32\), equal to the certified bound. This illustrates a known method,
not a new theorem. The tests also compare to direct heat on every vertex of
small cubes.

Bounds: dimensions 1–32, steps 0–64 and exact rational inputs of at most 64
bits per integer component. The logical allowance is a conservative finite
count, not a runtime estimate. Insufficient allowance yields an open result
with no certificate.
