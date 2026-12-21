"""Run only synthetic tests against an ephemeral database."""

import json
import tempfile
from pathlib import Path

from nous.harness import invoke


def run():
    root = Path(__file__).resolve().parents[1]

    def read(name):
        return json.loads((root / "examples" / f"{name}.json").read_text())

    with tempfile.TemporaryDirectory() as folder:

        def call(command, data=None):
            return invoke("NOUS " + command, data, folder)

        before = call("BENCHMARK", read("benchmark"))
        call("RESEARCH", read("curriculum"))
        after = call("BENCHMARK", dict(read("benchmark"), before=before))
        return dict(
            before=before,
            after=after,
            operators=call("OPERATORS"),
            diagnostics=call("DIAGNOSTICS"),
        )


if __name__ == "__main__":
    print(json.dumps(run(), indent=2, ensure_ascii=False))
