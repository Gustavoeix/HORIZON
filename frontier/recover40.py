"""Offline reattachment to content-addressed source. Raw material stays local."""

import re, json, hashlib, gzip, sqlite3, sys
from pathlib import Path
from collections import Counter
from .praxis import ROOT
from logos.morphe import key

REV = "25d68c071b4859f800ddbe07a3d51f37830104d2"
patterns = {
    ".tex": r"\\begin\{(proof|lemma|theorem|proposition|definition|corollary|claim|hypothesis|assumption|thm|lem|prop|defn)\*?\}",
    ".lean": r"(?m)^\s*(?:(?:private|protected|noncomputable)\s+)*(theorem|lemma|def|instance|structure|abbrev|axiom)\s+",
    ".md": r"(?m)^(#{1,6}) ",
}


def parse(path, blob):
    data = path.read_bytes()
    if (
        hashlib.sha1(b"blob " + str(len(data)).encode() + b"\0" + data).hexdigest()
        != blob
    ):
        raise ValueError("source mismatch")
    raw = data.decode()
    ext = path.suffix
    if ext == ".tex":
        raw = re.sub(r"(?<!\\)%[^\n]*", "", raw).split(r"\begin{thebibliography}")[0]
    if ext == ".lean":
        raw = re.sub(r"(?s)/-.*?-/|--[^\n]*", "", raw)
    starts = list(re.finditer(patterns[ext], raw))
    for i, a in enumerate(starts):
        kind = a[1]
        body = raw[a.start() : starts[i + 1].start() if i + 1 < len(starts) else None]
        if ext == ".tex":
            body = body.split("\\end{" + kind)[0]
        norm = re.sub(
            r"\s+",
            " ",
            re.sub(r"\\(?:label|ref|eqref)\{[^}]*\}|\\(?:left|right)\b", "", body),
        ).strip()
        h = hashlib.sha256(json.dumps(norm, ensure_ascii=False).encode()).hexdigest()
        deps = (
            re.findall(r"\\(?:eqref|ref|cref|autoref)\{([^}]+)\}", body)
            if ext == ".tex"
            else re.findall(r"\b(?:apply|exact|using|from)\s+([\w.]+)", body)
        )
        yield h, dict(
            kind=kind,
            offset=a.start(),
            size=len(body),
            body=body,
            references=deps,
            binders=re.findall(
                r"(?:∀|∃|assume|suppose|let|variable)\s+[^.\n]{1,150}", body, re.I
            ),
            statement=body.split(":=")[0] if ext == ".lean" else None,
        )


def audit(root, tree, cache):
    base = ROOT / "legacy/checkpoints"
    records = json.load(gzip.open(base / "756.json.gz"))["structural_traces"]
    files = json.loads((base / "manifest-756.json").read_text())
    blobs = {
        s.split("\t")[1]: s.split()[2]
        for s in tree.read_text().splitlines()
        if "\t" in s
    }
    wanted = {(p, h) for p, h, *_ in records}
    hits = {}
    missing = set()
    c = sqlite3.connect(cache)
    c.execute("create table if not exists recovered(id primary key,data)")
    for p in files:
        for f in sorted(set(p["files"])):
            path = (root / f).resolve()
            if path.suffix not in patterns:
                continue
            if (
                not path.is_relative_to(root.resolve())
                or f not in blobs
                or not path.exists()
            ):
                missing.add(f)
                continue
            ident = key(
                [
                    REV,
                    p["id"],
                    f,
                    blobs[f],
                    key(Path(__file__).read_text().split("def audit")[0]),
                ]
            )
            entry = c.execute(
                "select data from recovered where id=?", (ident,)
            ).fetchone()
            if entry:
                rows = json.loads(entry[0])
            else:
                rows = {
                    h: dict(r, path=f, blob=blobs[f], revision=REV, area=p.get("area"))
                    for h, r in parse(path, blobs[f])
                    if (p["id"], h) in wanted
                }
                with c:
                    c.execute(
                        "insert into recovered values(?,?)", (ident, json.dumps(rows))
                    )
            for h, v in rows.items():
                hits[p["id"], h] = v
    for p in files:
        if any(i == p["id"] for i, _ in hits):
            continue
        for f in p["files"]:
            if not f.endswith(".tex") or f in missing:
                continue
            raw = (
                (root / f)
                .read_text()
                .split(r"\begin{document}")[-1]
                .split(r"\end{document}")[0]
            )
            raw = re.sub(r"(?<!\\)%[^\n]*", "", raw)
            offset = 0
            for body in re.split(r"\n\s*\n", raw):
                offset = raw.index(body, offset)
                h = hashlib.sha256(
                    json.dumps(" ".join(body.split()), ensure_ascii=False).encode()
                ).hexdigest()
                if (p["id"], h) in wanted:
                    hits[p["id"], h] = dict(
                        path=f,
                        blob=blobs[f],
                        offset=offset,
                        size=len(body),
                        kind="paragraph",
                        references=[],
                        body=body,
                        revision=REV,
                    )
                offset += len(body)
        with c:
            c.execute(
                "insert or replace into recovered values(?,?)",
                (
                    key([REV, p["id"], "fallback"]),
                    json.dumps({h: v for (i, h), v in hits.items() if i == p["id"]}),
                ),
            )
    c.close()
    links = [
        [p, h, v["path"], v["blob"], v["kind"], v["offset"], v["size"], key(v["body"])]
        for (p, h), v in sorted(hits.items())
    ]
    cache.with_suffix(".links.gz").write_bytes(
        gzip.compress(json.dumps(links).encode(), mtime=0)
    )
    return dict(
        revision=REV,
        inventory_sha256=hashlib.sha256(tree.read_bytes()).hexdigest(),
        structural=len(records),
        matched=sum((p, h) in hits for p, h, *_ in records),
        source_files=len({v["path"] for v in hits.values()}),
        papers=len({p for p, h in hits}),
        missing_files=len(missing),
        kinds=Counter(v["kind"] for v in hits.values()),
        with_references=sum(bool(v["references"]) for v in hits.values()),
        unmatched_papers=sorted({p for p, h, *_ in records if (p, h) not in hits}),
    )


if __name__ == "__main__":
    print(json.dumps(audit(*map(Path, sys.argv[1:])), indent=2))
