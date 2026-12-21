"""Optional CPU tensor inference of trained Python DAG weights.

Kept outside the resource-limited worker. Nothing imports torch by default.
"""
from math import sqrt
from .graph_policy import DIMS, KEY, _embedding, _validate


def scores(policy, x, names):
    """Exact-model parity using CPU float64; no training or mutation."""
    if x is None or KEY not in policy:
        return {}
    _validate(x)
    import torch

    model = policy[KEY]
    names = [name for name in names if name in model["heads"]]
    if not names:
        return {}
    token_ids = [token for token,_ in x["nodes"]]
    def tensor(vals):
        return torch.tensor(vals,dtype=torch.float64,device="cpu")

    with torch.inference_mode():
        em = tensor([model["emb"].get(str(id),_embedding(id)) for id in token_ids])
        gates = tensor(model["rel"])
        hs = []
        for i,(_, arcs) in enumerate(x["nodes"]):
            prev = em[i]
            if arcs:
                # Ordered positions are trainable diagonal message gates.
                messages = torch.stack([gates[role]*hs[j] for role,j in arcs],dim=0)
                prev = prev + messages.sum(dim=0)/max(1.,sqrt(len(arcs)))
            hs.append(torch.tanh(prev))
        from math import log1p
        h = torch.cat((.8*hs[x["root"]] + .2*torch.stack(hs).mean(dim=0),
                       tensor([log1p(x["budget"])/12.,1.])))
        p = tensor([model["heads"][a]["p"] for a in names])
        c = tensor([model["heads"][a]["work"] for a in names])
        assert h.shape == (DIMS+2,)
        prob, work = torch.sigmoid((p@h).clamp(-24.,24.)),torch.sigmoid((c@h).clamp(-24.,24.))
        count = [model["heads"][a]["n"] for a in names]
        var = ((prob*(1.-prob)+.05)/(1.+tensor(count))).sqrt()
        return {a:(pi,wi,vi,n) for a,pi,wi,vi,n in
                zip(names,prob.tolist(), work.tolist(),var.tolist(),count,strict=True)}
