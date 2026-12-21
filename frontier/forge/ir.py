"""FORGE's bounded contract IR and shared AND/OR obligation frontier.

The semantic kernel for the legacy quantified MIR is unchanged. In this IR the
`kind` of a contract selects a concrete typed mathematical language. The full
input (including every guard) is part of the key. A rule name, a cache key, or
an open dependency is never a theorem.
"""
from __future__ import annotations

from dataclasses import dataclass
import hashlib
import heapq
import json


def wire(value):
    """Canonical JSON; do not round reals, coerce object keys or erase guards."""
    stack = [(value, 0)]
    count = 0
    while stack:
        item, depth = stack.pop()
        count += 1
        if depth > 60 or count > 100000:
            raise ValueError("FORGE contract nesting/size limit")
        kind = type(item)
        if kind is dict:
            if any(type(k) is not str or len(k) > 1024 for k in item):
                raise ValueError("object keys must be strings")
            stack.extend((v, depth + 1) for v in item.values())
        elif kind in (list, tuple):
            stack.extend((v, depth + 1) for v in item)
        elif item is None or kind is bool:
            pass
        elif kind is str:
            if len(item) > 32768:
                raise ValueError("string limit")
        elif kind is int:
            if item.bit_length() > 4096:
                raise ValueError("integer limit")
        else:
            raise ValueError("exact JSON only: write rational numbers as strings")
    encoded = json.dumps(value, sort_keys=True, ensure_ascii=True,
                         separators=(",", ":"), allow_nan=False)
    if len(encoded) > 4000000:
        raise ValueError("FORGE wire limit")
    return encoded


def digest(value):
    return hashlib.sha256(wire(value).encode("ascii")).hexdigest()


@dataclass(frozen=True)
class Obligation:
    key: str
    kind: str
    payload: str

    @classmethod
    def parse(cls, data):
        if type(data) is dict and "kind" not in data and any(k in data for k in ("objects","relations","target")):
            payload = wire(data)
            return cls(hashlib.sha256(payload.encode("ascii")).hexdigest(), "structural", payload)
        if type(data) is not dict or type(data.get("kind")) is not str:
            raise ValueError("a mathematical obligation requires an explicit kind")
        if not (0 < len(data["kind"]) <= 128):
            raise ValueError("invalid obligation kind")
        payload = wire(data)
        return cls(hashlib.sha256(payload.encode("ascii")).hexdigest(), data["kind"], payload)

    def data(self):
        return json.loads(self.payload)


@dataclass(frozen=True)
class Route:
    goal: str
    rule: str
    needs: tuple
    cost: int
    key: str


class ObligationGraph:
    """An OR of routes per goal, each a conjunction of prerequisite nodes.

    Routes are eligible only when all prerequisite nodes have independent
    certificates. Rejected routes do not block alternatives. A pure cycle has
    no root in the frontier. Mutating a caller's original input cannot change
    an interned node. The planner intentionally does not merge merely similar
    theorem statements.
    """

    def __init__(self):
        self.nodes = {}
        self.checked = {}
        self.routes = {}
        self.waiting = {}
        self.pending = {}
        self.agenda = []
        self.rejected = {}
        self.attempted = set()
        self.serial = 0

    def intern(self, data):
        node = Obligation.parse(data)
        if len(self.nodes) >= 4096 and node.key not in self.nodes:
            raise ValueError("obligation DAG node bound")
        self.nodes.setdefault(node.key, node)
        return node.key

    def add(self, goal, rule, needs=(), cost=1):
        if goal not in self.nodes or any(k not in self.nodes for k in needs):
            raise ValueError("unknown proof obligation")
        if type(cost) is not int or cost < 1 or not isinstance(rule, str):
            raise ValueError("invalid route")
        if len(self.routes) >= 16384:
            raise ValueError("obligation DAG route bound")
        # Preserve ordered premises for reconstruction while sharing equal work.
        needs = tuple(needs)
        key = digest([goal, rule, needs])
        if key in self.routes:
            return key
        route = Route(goal, rule, needs, cost, key)
        self.routes[key] = route
        missing = set(needs).difference(self.checked)
        self.pending[key] = len(missing)
        for child in missing:
            self.waiting.setdefault(child, []).append(key)
        if not missing:
            self._push(route)
        return key

    def _push(self, route):
        self.serial += 1
        heapq.heappush(self.agenda, (route.cost, self.serial, route.key))

    def pop(self):
        while self.agenda:
            _, _, key = heapq.heappop(self.agenda)
            route = self.routes[key]
            if route.goal not in self.checked and key not in self.attempted:
                self.attempted.add(key)
                return route
        return None

    def reject(self, route, reason):
        self.rejected[route.key] = str(reason)[:256]

    def submit(self, route, certificate, checker):
        """Only this callback boundary releases dependents, not producer labels."""
        if route.key not in self.attempted or self.pending.get(route.key) != 0:
            raise ValueError("route not eligible")
        if route.goal in self.checked:
            return False
        if checker(self.nodes[route.goal].data(), certificate) is not True:
            self.reject(route, "certificate rejected by independent replay")
            return False
        self.checked[route.goal] = json.loads(wire(certificate))
        for key in self.waiting.pop(route.goal, ()):
            self.pending[key] -= 1
            if self.pending[key] == 0:
                self._push(self.routes[key])
        return True
