"""Paired controls. Run both policies on identical contracts with the same caps."""
from time import perf_counter
from statistics import median
from horizon.atlas import run
from frontier.forge.engine import verify
from frontier.forge.ir import digest
from benchmarks.path_sum import cases


def compare():
    rows = {}
    for i,(positive,target) in enumerate(cases()):
        group = "shifts" if i < 40 and positive else "conflicts" if i < 40 else "shears"
        for policy in (("gain","direct") if (i//2)%2 else ("direct","gain")):
            start = perf_counter()
            out = run(dict(conjecture="Common polynomial potential",target=target,
                           policy=policy,budget=100,attempts=5,patience=2))
            elapsed = (perf_counter()-start)*1000
            expected = "proved" if positive else "refuted"
            cert = out["evidence"].get(digest(target))
            if out["target_status"] != expected or not verify(target,cert)["accepted"]:
                raise AssertionError((i, policy, out["trace"]))
            rows.setdefault((group,policy),[]).append((out["spent"],elapsed))
    for key, values in sorted(rows.items()):
        print(*key,len(values),sum(x for x,_ in values),round(median(y for _,y in values),3))


if __name__ == "__main__":
    compare()
