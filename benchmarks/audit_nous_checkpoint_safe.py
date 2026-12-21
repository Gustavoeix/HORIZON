"""Read only the pinned legacy checkpoint's aggregate metadata and one safe source locator.

This is not a corpus importer. It does not emit proof text, action sequences, or model weights.
"""
import argparse
from collections import Counter
import gzip
from hashlib import sha1,sha256
import json
from pathlib import Path
import re

BLOB="0cf14995ce6e916f883fbd17c4d4d02e74704f54"
GZIP_SHA="e86498105d102346cfa62d0bee94462af4e04850097e73c253665e9416dc1e21"
EXPECTED_MANIFEST_SHA="d00d10972a9fd6adf7402b3188d7e094412ec82e087b7286db781daa5635d10d"
EXPECTED_METRICS_SHA="8640e67067328097603fea83ac9e5f9a556578a616deaddd243b7b2c8178d206"
SOURCE_REVISION="25d68c071b4859f800ddbe07a3d51f37830104d2"
SAFE_ID="M336"
SAFE_SOURCE="preprints/L1-Embeddings-of-Graphs-of-Bounded-Treewidth-September-23-2026/build/02-cut-laws.tex"
SAFE_BLOB="37305e19574ff62ea248fe2b255cb94d726bffba"

def audit(directory):
    directory=Path(directory)
    data=(directory/"756.json.gz").read_bytes()
    receipt=(directory/"756.json.sha256").read_text().strip()
    manifest=(directory/"manifest-756.json").read_bytes()
    metrics=(directory/"metrics-756.json").read_bytes()
    assert (len(data),sha256(data).hexdigest(),receipt)==(1943940,GZIP_SHA,GZIP_SHA)
    assert sha1(f"blob {len(data)}\0".encode()+data).hexdigest()==BLOB
    assert sha256(manifest).hexdigest()==EXPECTED_MANIFEST_SHA
    assert sha256(metrics).hexdigest()==EXPECTED_METRICS_SHA
    # Bound decompression and output. Legacy weights and records are never used.
    with gzip.open(directory/"756.json.gz","rb") as f:
        raw=f.read(32<<20)
        if f.read(1): raise ValueError("legacy checkpoint exceeds audit limit")
    c=json.loads(raw); m=json.loads(manifest); scores=json.loads(metrics)
    rows=c["structural_traces"]
    assert all(type(t) is list and len(t)==4 and type(t[0]) is str
               and re.fullmatch("[0-9a-f]{64}",t[1]) and t[2] in ("lean","tex")
               and isinstance(t[3],list) for t in rows)
    documents=Counter(t[0] for t in rows)
    files={p["id"]:p for p in m}
    assert set(files)==set(documents)
    assert len(m)==len(files)==756 and len(rows)==24749
    assert c["structural_status"]==scores["status"]
    assert scores["status"]["revision"]==SOURCE_REVISION
    safe=files[SAFE_ID]
    assert SAFE_SOURCE in safe["files"] and safe["family"]=="089"
    return {
        "git_blob":BLOB,"compressed_sha256":GZIP_SHA,"source_revision":SOURCE_REVISION,
        "manifest_count":len(m),"unique_manuscript_ids":len(files),
        "manifest_families":len({p["family"] for p in m}),
        "manifest_file_references":sum(len(p["files"]) for p in m),
        "structural_rows":len(rows),"row_kinds":dict(Counter(t[2] for t in rows)),
        "distinct_digest_labels":len({t[1] for t in rows}),
        "distinct_rows":len({json.dumps(t,separators=(",",":")) for t in rows}),
        "status_scope":"historical manifest/trace records, not independent proof or scientific verification",
        "approved_paper_level_locator":{
           "manuscript_id":SAFE_ID,"family":safe["family"],"historical_trace_rows":documents[SAFE_ID],
           "source_path":SAFE_SOURCE,"source_git_blob":SAFE_BLOB,"line_range":[103,166],
           "role":"local marginal compatibility implies a global jointly consistent measure by separator conditioning",
           "span_caveat":"the reviewed source lemma is not asserted to align to a particular historical trace digest",
        },
    }

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("checkpoint_directory")
    print(json.dumps(audit(p.parse_args().checkpoint_directory),indent=2))

