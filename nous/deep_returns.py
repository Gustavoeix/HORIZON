"""Offline cost-to-go regression on persisted expert trajectories only."""

from .deep_graph import load, save
from collections import Counter
import math


def vector(state, actions, a, paths):
    # Share features between related choices in the hierarchy.
    return [
        level + "|" + f
        for level in paths[a]
        for f in state + ["choices=" + str(min(6, len(actions)))]
    ]


def train():
    model = load("model.json.gz")
    paths = {a: s["path"] for a, s in model["catalog"].items()}
    episodes = load("states.json.gz")
    values = {}
    counts = Counter()
    targets = []
    for i, steps in enumerate(episodes):
        future = 0.0
        for j in reversed(range(len(steps))):
            state, options, label, index, costs = steps[j]
            # Negative cost is an observed contraction, positive cost opens prerequisites.
            future = costs[label] + 0.9 * future
            targets.append((i, j, future))
            counts[label] += 1
    for epoch in range(2):
        for i, j, y in targets:
            state, opts, a, _, _ = episodes[i][j]
            keys = vector(state, opts, a, paths)
            error = y - sum(values.get(k, 0) for k in keys)
            for k in keys:
                values[k] = values.get(k, 0) + 0.08 * error / len(keys)
        if not all(math.isfinite(v) for v in values.values()):
            raise ArithmeticError("nonfinite value")
        save(
            "cost.json.gz",
            dict(values=values, support=counts, discount=0.9, epochs=epoch + 1),
        )
    save("returns.json.gz", targets)
    print(len(targets), len(values))


if __name__ == "__main__":
    train()
