"""Trusted Lean rendering of supplied finite positive-ground-Horn certificates.

No external proof text, Lean option, tactic, identifier, import, or executable
path is taken from a mission. The model is a valuation of uninterpreted atoms.
"""
from hashlib import sha256
import json
from pathlib import Path
import tempfile

from frontier.limited import run
from .premise_minimization import SCOPE, parse, verify

MAX_SOURCE_BYTES = 262144


def _digest(value):
    data = json.dumps(value, ensure_ascii=True, separators=(",", ":"), sort_keys=True)
    return sha256(data.encode("ascii")).hexdigest()


def _conjunction(parts):
    return " ∧ ".join([*parts, "True"])


def _components(parts):
    return "⟨" + ", ".join([*parts, "True.intro"]) + "⟩" if parts else "True.intro"


def _unpack(lines, original, names):
    root = original
    for i, name in enumerate(names):
        lines.append(f"  have {name} := And.left {original}")
        if i + 1 < len(names):
            tail = f"{root}Tail{i}"
            lines.append(f"  have {tail} := And.right {original}")
            original = tail


def _render(parsed, certificate):
    facts, rules, goal = parsed
    names = sorted(set(facts) | {goal} | {x for ps, q in rules for x in (*ps, q)})
    n = {atom: i for i, atom in enumerate(names)}

    def hold(atom, v="v"):
        return f"holds {v} {n[atom]}"

    lines = ["set_option maxHeartbeats 3000000", "set_option maxRecDepth 4096",
             "namespace FrontierHornCertificate", "def holds (v : Nat → Bool) (i : Nat) : Prop := v i = true"]
    checks = []

    def checked(name):
        checks.append(f"FrontierHornCertificate.{name}")

    def bases(name, atoms):
        v = "v" if atoms else "_v"
        lines.append(f"def {name} ({v} : Nat → Bool) : Prop := " +
                     _conjunction([hold(a) for a in atoms]))

    ids = [f"clause{i}" for i in range(len(rules))]
    for clause, (ps, q) in zip(ids, rules):
        lines.append(f"def {clause} (v : Nat → Bool) : Prop := " + " → ".join(hold(a) for a in (*ps, q)))
    v = "v" if ids else "_v"
    lines.append(f"def theory ({v} : Nat → Bool) : Prop := " + _conjunction([f"{clause} v" for clause in ids]))
    bases("originalPremises", facts)

    def emit_model(index, given, pred, true_atoms):
        model = f"valuation{index}"
        witness = f"counterfactual{index}" if index != "Original" else "originalCountermodel"
        non_entailment = f"deletionNotEntails{index}" if index != "Original" else "originalNotEntails"
        selected = set(true_atoms)
        if selected:
            lines.extend([f"def {model} (i : Nat) : Bool :=", "  match i with"])
            lines.extend(f"  | {i} => true" for i in sorted(n[a] for a in selected))
            lines.append("  | _ => false")
        else:
            lines.append(f"def {model} (_ : Nat) : Bool := false")
        clause_proofs = []
        for ps, q in rules:
            if q in selected:
                proof = f"(fun {' '.join('_' for _ in ps)} => rfl)" if ps else "rfl"
            else:
                # Since the original clause holds in this countermodel, at
                # least one antecedent is definitionally false. Invoking that
                # antecedent is a term of the same false equality as the head.
                j = next(i for i, p in enumerate(ps) if p not in selected)
                binders = " ".join("bad" if i == j else "_" for i in range(len(ps)))
                proof = f"(fun {binders} => bad)"
            clause_proofs.append(proof)
        conjuncts = _components(clause_proofs)
        facts_conj = _components(["rfl"] * len(given))
        lines.extend([
            f"theorem {witness} : ∃ v : Nat → Bool, theory v ∧ {pred} v ∧ ¬ ({hold(goal)}) := by",
            f"  exact ⟨{model}, {conjuncts}, {facts_conj}, fun impossible => Bool.noConfusion impossible⟩",
            f"theorem {non_entailment} : ¬ (∀ v : Nat → Bool, theory v → {pred} v → {hold(goal)}) := by",
            "  intro entails",
            f"  obtain ⟨v, hr, hp, noGoal⟩ := {witness}",
            "  exact noGoal (entails v hr hp)"
        ])
        checked(witness)
        checked(non_entailment)

    if certificate["kind"] == "countermodel":
        emit_model("Original", facts, "originalPremises", certificate["model"])
    else:
        retained = certificate["retained"]
        bases("retainedPremises", retained)
        rh = "rules" if rules else "_rules"
        fh = "h" if retained else "_h"
        lines.append(f"theorem retainedEntails (v : Nat → Bool) ({rh} : theory v) "
                     f"({fh} : retainedPremises v) : {hold(goal)} := by")
        _unpack(lines, "rules", [f"r{i}" for i in range(len(rules))])
        _unpack(lines, "h", [f"f{i}" for i in range(len(retained))])
        premise_names = {a: f"f{i}" for i, a in enumerate(retained)}
        for i in certificate["proof"]:
            ps, q = rules[i]
            parent_terms = "".join(" " + premise_names[a] for a in ps)
            lines.append(f"  have s{i} : {hold(q)} := r{i}{parent_terms}")
            premise_names[q] = f"s{i}"
        lines.append(f"  exact {premise_names[goal]}")
        checked("retainedEntails")
        fh = "h" if facts else "_h"
        lines.append(f"theorem originalEntails (v : Nat → Bool) (rules : theory v) "
                     f"({fh} : originalPremises v) : {hold(goal)} := by")
        _unpack(lines, "h", [f"f{i}" for i in range(len(facts))])
        original_names = {a: f"f{i}" for i, a in enumerate(facts)}
        lines.append("  exact retainedEntails v rules " + _components([original_names[a] for a in retained]))
        checked("originalEntails")
        for i, atom in enumerate(retained):
            given = [a for a in retained if a != atom]
            pred = f"deletionPremises{i}"
            bases(pred, given)
            emit_model(i, given, pred, certificate["deletions"][atom])

    lines.append("end FrontierHornCertificate")
    lines.extend(f"#print axioms {name}" for name in checks)
    return "\n".join(lines) + "\n", names, checks


def invoke(request, *, lean_binary=None):
    """Render and optionally replay; the Lean binary is trusted host config only.

    A proof/countermodel must be present; this operation never calls the solver.
    Omitting the binary produces evidence for later audit, not an E5 verdict.
    """
    if type(request) is not dict or not {"spec", "certificate"} <= set(request) or set(request) - {
        "spec", "certificate", "seconds", "receipt"
    }:
        return dict(status="rejected", reason="exact Horn spec and supplied certificate required")
    seconds = request.get("seconds", 20)
    if type(seconds) is not int or not 1 <= seconds <= 120:
        return dict(status="rejected", reason="wall/CPU budget must be integer seconds in [1,120]")
    spec, cert = request["spec"], request["certificate"]
    try:
        checked = verify(spec, cert)
        if checked not in {"proved", "refuted"}:
            return dict(status="rejected", reason="certificate does not replay for this exact Horn spec")
        source, names, checks = _render(parse(spec), cert)
    except (ValueError, TypeError, RecursionError):
        return dict(status="rejected", reason="unrecognized Horn spec or certificate")
    if len(source.encode("utf-8")) > MAX_SOURCE_BYTES:
        return dict(status="resource_limit", reason="generated source exceeds bounded runner size", scope=SCOPE)
    binding = {"spec_sha256": _digest(spec), "certificate_sha256": _digest(cert),
               "source_sha256": sha256(source.encode("utf-8")).hexdigest()}
    if "receipt" in request and (type(request["receipt"]) is not dict or request["receipt"] != binding):
        return dict(status="rejected", reason="receipt does not bind this exact spec, certificate, and source")
    result = dict(status="lean_generated", lean_source=source,
                  scope=SCOPE, conclusion=checked, locally_replayed=True,
                  kernel_checked=False, receipt=binding,
                  statement_ids=checks, atom_indices={label: i for i, label in enumerate(names)},
                  original_premises=spec["facts"].copy(), goal=spec["goal"])
    if cert["kind"] == "minimal":
        result.update(retained_premises=cert["retained"].copy(), minimality="inclusion, not minimum cardinality")
    if lean_binary is None:
        return result
    try:
        path = Path(lean_binary)
        if not path.is_absolute() or not path.is_file():
            return dict(result, status="unavailable", reason="trusted Lean binary not installed")
        with tempfile.TemporaryDirectory(prefix="frontier-horn-lean-") as workdir:
            tool = run([str(path), "-j1", "--stdin"], source, workdir,
                       seconds=seconds, memory_mib=8192)
    except OSError:
        return dict(result, status="unavailable", reason="trusted Lean binary could not launch")
    if tool["status"] != "finished":
        return dict(result, status=tool["status"])
    expected = [f"'{name}' does not depend on any axioms" for name in checks]
    audit = [line.strip() for line in tool["stdout"].splitlines() if line.strip()]
    if tool["code"] != 0 or tool["stderr"].strip() or audit != expected:
        return dict(result, status="lean_unverified",
                    diagnostics=(tool["stdout"] + "\n" + tool["stderr"]).strip()[:3000])
    return dict(result, status="lean_verified", kernel_checked=True, axioms=[], level="E5")
