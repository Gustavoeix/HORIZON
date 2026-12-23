"""Existence of a coloring of N avoiding translated partial words."""
from .ir import digest
from .logic import Fuel, Limit, need

KIND = "infinite_avoidance"


def parse(p):
    need(set(p)=={"kind","colors","patterns"} and p["kind"]==KIND)
    colors, patterns = p["colors"], p["patterns"]
    need(type(colors) is int and 2<=colors<=8)
    alphabet = "01234567"[:colors]
    need(type(patterns) is list and len(patterns)<=128)
    need(all(type(s) is str and 1<=len(s)<=128 and set(s)<=set(alphabet+"?") for s in patterns))
    need(sum(map(len,patterns))<=2048)
    return alphabet, patterns


def machine(alphabet, patterns, fuel):
    """Each bit represents a matching nonempty prefix ending here."""
    starts = ends = 0
    masks = dict.fromkeys(alphabet,0)
    bit = 1
    for pattern in patterns:
        starts |= bit
        for token in pattern:
            fuel.take()
            for color in alphabet if token=="?" else token:
                masks[color] |= bit
            bit <<= 1
        ends |= bit >> 1

    def edges(state):
        for color in alphabet:
            fuel.take()
            nxt = ((state<<1) | starts) & masks[color]
            if not nxt & ends:
                yield color,nxt
    return edges


def discover(p, *, budget):
    fuel = Fuel(budget)
    try:
        alphabet,patterns = parse(p)
        edges = machine(alphabet,patterns,fuel)
        # Iterative DFS. A back edge gives a repeatable block. Otherwise
        # postorder computes the maximum remaining safe length at each state.
        stack = [(0,edges(0))]
        active = {0:0}
        path = []
        rank = {}
        heights = [0]
        while stack:
            state,choices = stack[-1]
            edge = next(choices,None)
            if edge is None:
                rank[state] = heights.pop()
                del active[state]
                stack.pop()
                if stack:
                    path.pop()
                    heights[-1] = max(heights[-1],1+rank[state])
                continue
            color,nxt = edge
            if nxt in active:
                period = "".join(path[active[nxt]:])+color
                return dict(work=fuel.used,certificate=dict(contract=digest(p),period=period))
            if nxt in rank:
                heights[-1] = max(heights[-1],1+rank[nxt])
                continue
            if len(stack)+len(rank)>=8192:
                raise Limit("state cap")
            active[nxt] = len(stack)
            path.append(color)
            stack.append((nxt,edges(nxt)))
            heights.append(0)
        return dict(work=fuel.used,certificate=dict(contract=digest(p),height=rank[0],states=len(rank)))
    except (ValueError,TypeError,KeyError) as exc:
        return dict(work=fuel.used,certificate=None,reason=str(exc))


def verify(p,c):
    """Check periods directly or reconstruct the prefix graph with sets."""
    try:
        alphabet,patterns = parse(p)
        need(type(c) is dict and c["contract"]==digest(p))
        fuel = Fuel(2000000)
        if "period" in c:
            word = c["period"]
            need(set(c)=={"contract","period"} and type(word) is str and 1<=len(word)<=8192)
            need(set(word)<=set(alphabet))
            for s in patterns:
                for i in range(len(word)):
                    for j,token in enumerate(s):
                        fuel.take()
                        if token not in ("?",word[(i+j)%len(word)]):
                            break
                    else:
                        return dict(accepted=False)
            return dict(accepted=True,polarity="proof",work=fuel.used,scope="periodic coloring of N")
        need(set(c)=={"contract","height","states"} and type(c["height"]) is int and
             type(c["states"]) is int and 0<=c["height"]<c["states"]<=8192)
        starts = frozenset((i,0) for i in range(len(patterns)))
        level = {starts}
        seen = set()
        for _ in range(c["height"]+1):
            need(level)
            seen.update(level)
            need(len(seen)<=c["states"])
            following = set()
            for state in level:
                for color in alphabet:
                    extended = set()
                    for i,j in state:
                        fuel.take()
                        if patterns[i][j] in ("?",color):
                            if j+1==len(patterns[i]):
                                break
                            extended.add((i,j+1))
                    else:
                        following.add(starts | extended)
            level = following
        need(not level and len(seen)==c["states"])
        return dict(accepted=True,polarity="refutation",work=fuel.used,
                    scope="every coloring of N hits a pattern",longest_safe_length=c["height"])
    except (ValueError,KeyError,TypeError):
        return dict(accepted=False)
