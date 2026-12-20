"""Release integrity and offline consolidation. No scientific evaluations."""

import json, hashlib, gzip
from .consolidate import ROOT, OUT, save


def integrity():
    manifest = json.loads((OUT / "manifest.json").read_bytes())
    for name, expected in manifest["files"].items():
        path = (ROOT / name).resolve()
        if (
            not path.is_relative_to(ROOT)
            or hashlib.sha256(path.read_bytes()).hexdigest() != expected
        ):
            raise ValueError("integrity: " + name)
    return dict(
        version=manifest["version"],
        status=manifest["status"],
        files=len(manifest["files"]),
    )


def consolidate(db):
    from .consolidate import fit
    from .contracts import induce

    if not (OUT / "contracts.json.gz").exists():
        induce(db)
    fit()
    learning = json.loads((OUT / "learning.json").read_bytes())
    if learning["cursor"] != 24749:
        raise ValueError("unfinished training")

    def read(name):
        return json.loads(gzip.decompress((ROOT / name).read_bytes()))

    if len(read("semantic/experimental.json.gz")["catalog"]) != 69:
        raise ValueError("schema count")
    contracts = read("release/contracts.json.gz")
    reports = dict(
        training=learning,
        induced=len(contracts["schemas"]),
        unparsed=len(contracts["unparsed"]),
        grounding=json.loads((ROOT / "grounding/report.json").read_bytes()),
        previous=json.loads((ROOT / "deep/summary.json").read_bytes()),
    )
    save("convergence.json", reports)
    files = {
        name: hashlib.sha256((ROOT / name).read_bytes()).hexdigest()
        for name in [
            "VERSION",
            "AGENTS.md",
            ".agents/skills/nous/SKILL.md",
            ".codex/config.toml",
            "README.md",
            "ARCHITECTURE.md",
            "RELEASE.md",
        ]
    }
    for folder in ["checkpoints", "semantic", "deep", "grounding", "release", "nous"]:
        for p in sorted((ROOT / folder).glob("*")):
            if (
                p.is_file()
                and p.suffix in (".py", ".gz", ".json", ".sha256")
                and p != OUT / "manifest.json"
            ):
                files[str(p.relative_to(ROOT))] = hashlib.sha256(
                    p.read_bytes()
                ).hexdigest()
    save(
        "manifest.json",
        dict(
            version="1.0.0",
            status="Scientific Validation Pending",
            base="c348f2f",
            files=files,
        ),
    )
    print(integrity())
