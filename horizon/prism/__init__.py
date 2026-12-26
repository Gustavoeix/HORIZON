"""PRISM public entry points. Preserve the existing certificate format."""
from frontier.forge.engine import research, verify
from frontier.forge.accelerate55 import compute as apex

__all__ = ["research", "verify", "apex", "resolve_once"]


def resolve_once(problem, propose, *, budget, host_work, token_cap):
    """Explicit trusted Python host only. The host enforces the prepaid cap."""
    from frontier.forge.engine import MAX_BUDGET
    from .structural import compile_proof

    if (problem.get("kind") != "shared_horn_proof" or "proposal" in problem
            or not callable(propose) or type(budget) is not int or not 0 <= budget <= MAX_BUDGET
            or any(type(x) is not int or x <= 0 for x in (host_work, token_cap))):
        raise ValueError("expected one host, a bounded work grant and an unproposed Horn task")
    return compile_proof(problem, budget, host=(propose, host_work, token_cap))
