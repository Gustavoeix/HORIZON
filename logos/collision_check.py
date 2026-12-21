"""Independent kernel. No imports from the synthesizer."""

from sympy import Matrix
from sympy.matrices.normalforms import hermite_normal_form
from .morphe import key


def scope(lengths):
    if (
        type(lengths) != list
        or not lengths
        or any(type(n) != int or n % 2 or not 4 <= n <= 20 for n in lengths)
        or lengths != sorted(set(lengths))
    ):
        raise ValueError("strictly increasing even targets in [4,20]")
    return lengths


def verify(lengths, proof):
    scope(lengths)
    seen = set()

    def visit(rel):
        h = key(rel)
        if h in seen:
            return True
        seen.add(h)
        w = proof.get(h)
        if type(w) != list:
            return False
        basis = hermite_normal_form(Matrix(rel).T) if rel else Matrix.zeros(2, 0)

        def zero(v):
            if v == (0, 0):
                return True
            if basis.cols == 0:
                return False
            if basis.cols == 1:
                a, b = map(int, basis)
                return a * v[1] == b * v[0] and (v[0] % a == 0 if a else v[1] % b == 0)
            x, y = v
            a, c, b = map(int, (basis[0, 0], basis[0, 1], basis[1, 1]))
            return y % b == 0 and (x - c * (y // b)) % a == 0

        if not w:
            return any(zero(v) for v in [(1, 0), (0, 1), (1, -1)])
        if len(w) not in lengths or any(type(i) != int or i not in range(3) for i in w):
            return False
        offsets = set()
        u = [0, 0]
        for i, s in enumerate(w):
            if s:
                u[s - 1] += 1 if i % 2 == 0 else -1
            x = y = 0
            for j in range(i, len(w) - 1):
                x += (-1) ** j * (w[j] == 1)
                y += (-1) ** j * (w[j] == 2)
                if (j - i) % 2:
                    offsets.add(max((x, y), (-x, -y)))
        # Include intervals ending at the final edge via closure and complements.
        return zero(tuple(u)) and all(
            not zero(d) and visit(sorted(rel + [d])) for d in sorted(offsets)
        )

    return (
        type(proof) == dict and len(proof) <= 10000 and visit([]) and seen == set(proof)
    )
