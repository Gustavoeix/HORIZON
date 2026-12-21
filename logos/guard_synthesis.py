"""Infer guards as well as affine leaves; output remains sample-fit evidence.

On the supplied distinct integer abscissas, find a minimum-piece contiguous
segmentation into exact integer-affine fits (within max_pieces). Break ties
deterministically. An interpolant has no authority outside those samples.
No dynamic execution, single-point lookup tables, or guessed breakpoints on
unseen samples. Splits use the first observed abscissa of their right branch.
"""
from .procedure import compile_function


def guarded_fit(pairs, budget, max_pieces=3):
    if not isinstance(pairs, (tuple, list)) or not 1 <= len(pairs) <= 96:
        raise ValueError("1..96 integer observations required")
    if type(max_pieces) is not int or not 1 <= max_pieces <= 6:
        raise ValueError("max_pieces must be 1..6")
    if type(budget) is not int or budget < 0:
        raise ValueError("invalid synthesis budget")
    xy = {}
    for p in pairs:
        if (not isinstance(p, (tuple, list)) or len(p) != 2
                or any(type(v) is not int or v.bit_length() > 64 for v in p)):
            raise ValueError("guarded synthesis needs bounded integer pairs")
        x,y = p
        if x in xy and xy[x] != y:
            return {"reason": "conflicting outputs", "spent": 0}
        xy[x] = y
    xs = sorted(xy)
    n = len(xs)
    best = {0: ()}
    spent = 0
    for lo in range(n-1):
        if lo not in best or len(best[lo]) == max_pieces:
            continue
        # Each leaf needs two *distinct* observations: interpolation from
        # a singleton is deliberately not admitted into this grammar.
        dx = xs[lo+1]-xs[lo]
        dy = xy[xs[lo+1]]-xy[xs[lo]]
        if spent >= budget:
            return {"reason": "budget", "spent": spent}
        spent += 1
        if dy % dx:  # No integer slope can fit this interval.
            continue
        m = dy // dx
        b = xy[xs[lo]] - m*xs[lo]
        for hi in range(lo+1,n):
            if spent >= budget:
                return {"reason": "budget", "spent": spent}
            spent += 1
            if m*xs[hi]+b != xy[xs[hi]]:
                break
            path = best[lo] + ((xs[lo],m,b),)
            if hi+1 not in best or len(path) < len(best[hi+1]):
                best[hi+1] = path
    if n not in best:
        return {"reason": "no admissible fit", "spent": spent}
    pieces = best[n]

    def leaf(m,b):
        prod = 0 if m == 0 else "x" if m == 1 else ("mul",m,"x")
        return b if m == 0 else prod if b == 0 else ("add",prod,b)

    prog = leaf(*pieces[-1][1:])
    for i in range(len(pieces)-2,-1,-1):
        prog = ("if", ("lt","x",pieces[i+1][0]), leaf(*pieces[i][1:]), prog)
    return {"program": compile_function(prog), "spent": spent,
            "pieces":len(pieces), "distinct_observations":n,
            "scope":"sample_fit_only"}
