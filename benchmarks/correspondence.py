"""Independent finite controls for synthesized changes of variables."""
import json
from fractions import Fraction
from itertools import product
from pathlib import Path

from frontier.forge.correspondence import extension, verify
from horizon.harness import invoke


def oracle(problem, verdict):
    equations = problem["equations"]
    theory = verdict["theory"]
    edges = theory["incidence"]
    width = len(edges)
    n = max(map(max,edges))+1
    root = theory["moments"][0]
    tests = strict = 0
    for q, binary in [(2,False),(3,False),(4,False),(4,True)]:
        def add(xs):
            if not binary:
                return sum(xs) % q
            value = 0
            for x in xs:
                value ^= x
            return value

        def solutions():
            for x in product(range(q),repeat=width):
                if all(not add(t if binary and w%2 else 0 if binary else w*t
                               for w,t in zip(row,x)) for row in equations):
                    yield x

        counts = dict.fromkeys(solutions(), 0)
        for y in product(range(q),repeat=n):
            image = tuple(add(y[v] for v in edge) for edge in edges)
            counts[image] += 1
        if len(set(counts.values())) != 1 or min(counts.values()) < 1:
            raise AssertionError("image or fiber mismatch")

        for mask in range(1<<q):
            subset = {x for x in range(q) if mask >> x & 1}
            actual = Fraction(sum(set(x) <= subset for x in counts),len(counts))
            extensions = []
            reduced = {}
            for b in product(range(q),repeat=len(root["boundary"])):
                labels = dict(zip(root["boundary"],b))
                hits = 0
                for x in product(range(q),repeat=len(root["interiors"])):
                    labels.update(zip(root["interiors"],x))
                    hits += all(add(labels[v] for v in edges[i]) in subset for i in root["prototype"])
                forms = theory["quotient"]["coefficients"]
                key = tuple(add(t if binary and w%2 else 0 if binary else w*t for w,t in zip(row,b))
                            for row in forms)
                if reduced.setdefault(key,hits) != hits:
                    raise AssertionError("rooted statistic lost information")
                extensions.append(Fraction(hits,q**len(x)))
            mean = sum(extensions)/len(extensions)
            variance = sum((x-mean)**2 for x in extensions)/len(extensions)
            copies = root["copies"]
            moment = sum(x**copies for x in extensions)/len(extensions)
            baseline = Fraction(len(subset),q)**width
            lower = baseline + mean**(copies-2)*variance
            if moment != actual or lower > actual:
                raise AssertionError("transferred inequality failed")
            tests += 1
            strict += int(lower > baseline)
    return dict(cases=tests, strict_improvements=strict)


def report():
    root = Path(__file__).resolve().parents[1]/"examples"
    cube = json.loads((root/"prism-correspondence.json").read_text())["prism"]
    systems = [dict(kind="additive_density", equations=[[1]*n+[-1]*n]) for n in (2,3)]
    rows = []
    for p in [*systems,cube]:
        r = invoke("RESEARCH",dict(evaluation=True,prism=p))
        c = r["certificate"]
        v = invoke("VERIFY",dict(prism=p,certificate=c))
        if not v["accepted"]:
            raise AssertionError("replay rejected")
        row = dict(problem=p, work=r["work"], certificate=c, replay=v, oracle=oracle(p,v))
        if "prediction" in c["receipt"]:
            target, proof = extension(p,c["receipt"])
            checked = verify(target,proof)
            row["generated"] = dict(problem=target, receipt=proof, oracle=oracle(target,checked))
        rows.append(row)
    analogy = invoke("RESEARCH",json.loads((root/"research-analogy.json").read_text()))
    erdos = invoke("RESEARCH",json.loads((root/"inquiry54_erdos60.json").read_text()))
    return dict(systems=rows, analogy=analogy, erdos60=erdos)


if __name__ == "__main__":
    print(json.dumps(report(),indent=2))
