"""Local, incremental, host-mediated paper ingestion. No downloader."""

import itertools
import json
import re
from pathlib import Path

from .core import cycle, digest


def select(papers, n):
    groups = {}
    for paper in papers:
        groups.setdefault(paper["area"], []).append(paper)
    ordered = [p for row in itertools.zip_longest(*groups.values()) for p in row if p]
    if len(set(x["id"] for x in ordered)) != len(ordered):
        raise ValueError("duplicate paper")
    if n is not None and not 0 < n <= len(ordered):
        raise ValueError("count")
    return ordered[:n]


def segment(mem, root, file):
    path = (root / file).resolve()
    if not path.is_relative_to(root) or path.suffix.lower() not in {
        ".tex",
        ".lean",
        ".md",
        ".txt",
        ".pdf",
    }:
        raise ValueError("source")
    stat = path.stat()
    key = "file:" + str(path)
    stamp = [stat.st_size, stat.st_mtime_ns, stat.st_ctime_ns]
    old = mem.get(key, {})
    if old.get("stamp") == stamp:
        return old["index"]
    if path.suffix.lower() == ".pdf":
        from pypdf import PdfReader

        text = "\n\n".join(page.extract_text() for page in PdfReader(path).pages)
    else:
        text = path.read_text(encoding="utf8")
    index = []
    for section in re.split(
        r"\n\s*\n|(?=\\begin\{|^theorem |^lemma )", text, flags=re.M
    ):
        for start in range(0, len(section), 3000):
            piece = section[start : start + 3000]
            if not piece.strip():
                continue
            h = digest(piece)
            index.append(h)
            mem.db.execute(
                "insert or ignore into state values(?,?)",
                ("chunk:" + h, json.dumps(piece)),
            )
    if not index:
        raise ValueError("empty source")
    mem.put(key, dict(stamp=stamp, index=index))
    return index


def advance(mem, command, data, n=None):
    if data.get("authorization") != command:
        raise PermissionError("explicit authorization for this exact command required")
    job = mem.get("job")
    mem.record("authorization", dict(command=command, count=n))
    if command != "NOUS LEARNING RESUME":
        if job and job["status"] != "complete":
            raise ValueError("resume current job")
        papers = select(data["papers"], n)
        if not papers:
            raise ValueError("empty")
        job = dict(
            root=str(Path(data["root"]).resolve()),
            papers=papers,
            cursor=0,
            status="active",
        )
    elif not job:
        raise ValueError("no job")
    while job["cursor"] < len(job["papers"]):
        p = job["papers"][job["cursor"]]
        chunks = {f: segment(mem, Path(job["root"]), f) for f in p["files"]}
        if not chunks:
            raise ValueError("no files")
        key = "done:" + digest([p["id"], chunks])
        if not mem.get(key):
            annotation = data.get("annotations", {}).get(p["id"])
            if not annotation:
                job.update(status="review", chunks=chunks)
                break
            allowed = {h for hashes in chunks.values() for h in hashes}
            if not annotation.get("proofs"):
                raise ValueError("proof required")
            for proof in annotation["proofs"]:
                if proof["source"] not in allowed:
                    raise ValueError("provenance")
                if "horn" in proof:
                    from .horn import check, solve

                    if not check(proof["horn"], proof["certificate"]):
                        raise ValueError("invalid deduction")
                    solve(mem, proof["horn"], train=True)
                else:
                    cycle(mem, proof["problem"], demonstration=proof["certificate"])
            mem.put(key, annotation)
            mem.record("paper", dict(id=p["id"], chunks=chunks))
        job["cursor"] += 1
        job.pop("chunks", None)
        job["status"] = "checkpoint"
        if job["cursor"] < len(job["papers"]):
            break
    if job["cursor"] == len(job["papers"]):
        job["status"] = "complete"
    mem.put("job", job)
    return status(mem)


def status(mem):
    job = mem.get("job", {})
    return dict(
        status=job.get("status", "idle"),
        cursor=job.get("cursor", 0),
        total=len(job.get("papers", [])),
        chunks=job.get("chunks", {}),
    )
