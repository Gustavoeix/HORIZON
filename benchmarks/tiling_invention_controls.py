"""Deterministic finite controls for polyomino constructions and obstructions."""
from functools import lru_cache
from random import Random
from itertools import product
import json

from logos.tiling_invention import invent_tiling, verify_tiling


def raw_oracle(board,tiles):
    board=frozenset(map(tuple,board))
    shift_x=range(min(x for x,y in board)-2,max(x for x,y in board)+3)
    shift_y=range(min(y for x,y in board)-2,max(y for x,y in board)+3)
    choices=set()
    for shape in tiles:
        for swap, sx, sy in product((False,True),(-1,1),(-1,1)):
            coordinates=[(sx*(y if swap else x),sy*(x if swap else y)) for x,y in shape]
            for dx,dy in product(shift_x,shift_y):
                candidate=frozenset((x+dx,y+dy) for x,y in coordinates)
                if candidate<=board:
                    choices.add(candidate)

    @lru_cache(None)
    def oracle(rem):
        if not rem:
            return True
        pivot=min(rem)
        return any(oracle(rem-p) for p in choices if pivot in p and p<=rem)
    return oracle(board)


def controls():
    rng=Random(271828)
    motifs=[
        [[[0,0],[1,0]]],
        [[[0,0],[1,0],[0,1]]],
        [[[0,0],[1,0],[2,0]]],
        [[[0,0],[1,0],[1,1],[2,1]]],
        [[[0,0],[1,0],[0,1]],[[0,0],[1,0],[2,0],[1,1]]],
    ]
    con=ref=tests=0
    small=[list(z) for z in product(range(3),repeat=2)]
    large=[list(z) for z in product(range(5),repeat=2)]
    boards=[[p for i,p in enumerate(small) if (mask>>i)&1] for mask in range(1,512)]
    boards.extend(rng.sample(large,rng.randrange(13,26)) for _ in range(120))
    for i,board in enumerate(boards):
        tiles=motifs[i%len(motifs)]
        s=dict(board=board,tiles=tiles,motion="dihedral")
        expected=raw_oracle(board,tiles)
        r=invent_tiling(s)
        assert r["status"]==("tileable" if expected else "untileable"),(s,r)
        assert verify_tiling(s,r["certificate"])["valid"]
        con+=expected;ref+=not expected;tests+=1
    return dict(
        controls=tests,raw_exact_cover_constructions=con,raw_exact_cover_refutations=ref,
        scope="finite tiling controls, no model or novel theorem claim",
    )


if __name__=="__main__":
    print(json.dumps(controls(),sort_keys=True))
