"""ARITHMOS atlas executable deductions, separate from mission state."""
import argparse
from importlib import import_module
import json
from pathlib import Path
import sys

OPERATORS = {
    "glue": ("glue", "fixed_input_path_fragments"),
    "reserve": ("reserve", "finite_graph_partitions_conditional_on_child_bounds"),
    "induction": ("induction", "observed_scope_and_universal_obligations"),
}


def run(operator, data):
    if operator not in OPERATORS or type(data) is not dict:
        raise ValueError("unknown operator or non-object inputs")
    name, scope = OPERATORS[operator]
    return {"operator": operator, "scope": scope, "auto_closes": False,
            "global_proof_credit": False, "launches": False,
            "result": import_module('.'+name, __package__).solve(data)}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("operator", choices=OPERATORS)
    p.add_argument("input", help="path to structured JSON or - for stdin")
    a = p.parse_args()
    try:
        data = json.load(sys.stdin) if a.input == "-" else json.loads(Path(a.input).read_text(encoding="utf-8"))
        print(json.dumps(run(a.operator, data), indent=2, ensure_ascii=False, allow_nan=False))
    except (TypeError, ValueError, OSError, KeyError) as e:
        p.exit(2, f"Invalid input; no mathematical result: {e}\n")


if __name__ == "__main__":
    main()
