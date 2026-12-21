"""Explicit literature intake and evidence-based triage. No automatic novelty claims."""

import re, time, sqlite3, json
from datetime import date
from collections import Counter
from html.parser import HTMLParser
from urllib.parse import urlencode, urlsplit
from urllib.request import Request, build_opener

if __package__:
    from .hermes import digest, require, text, strings
else:
    import runpy
    from pathlib import Path

    portable = runpy.run_path(str(Path(__file__).with_name("hermes.py")))
    digest, require, text, strings = (
        portable[k] for k in ("digest", "require", "text", "strings")
    )

SOURCES = {
    "arxiv": {"arxiv.org", "export.arxiv.org"},
    "jis": {"cs.uwaterloo.ca", "www.cs.uwaterloo.ca"},
    "oeis": {"oeis.org"},
    "erdos": {"www.erdosproblems.com", "erdosproblems.com"},
    "crossref": {"api.crossref.org"},
}


class Extract(HTMLParser):
    def __init__(self):
        super().__init__()
        self.parts = []
        self.skip = False

    def handle_starttag(self, tag, attrs):
        if tag in ("script", "style"):
            self.skip = True

    def handle_endtag(self, tag):
        if tag in ("script", "style"):
            self.skip = False

    def handle_data(self, data):
        if not self.skip:
            self.parts.append(data.strip())


def search_urls(query):
    query = text(query, 160)
    return [
        {
            "source": "arxiv",
            "url": "https://export.arxiv.org/api/query?"
            + urlencode(dict(search_query="all:" + query, max_results=5)),
        },
        {
            "source": "crossref",
            "url": "https://api.crossref.org/works?"
            + urlencode({"query.bibliographic": query, "rows": 5}),
        },
        {
            "source": "oeis",
            "url": "https://oeis.org/search?" + urlencode(dict(q=query, fmt="json")),
        },
    ]


def retrieve(db, source, url):
    if __package__:
        from .providers import FixedHost
    else:
        from urllib.request import HTTPRedirectHandler

        class FixedHost(HTTPRedirectHandler):
            def redirect_request(self, *args):
                raise ValueError("redirect rejected")

    parsed = urlsplit(url)
    require(
        parsed.scheme == "https"
        and parsed.netloc in SOURCES[source]
        and len(url) <= 1024,
        "unsupported remote origin",
    )
    now = time.time()
    prev = db.execute(
        "select body from scans where url=? and at>?", (url, now - 86400)
    ).fetchone()
    if prev:
        return prev[0]
    require(
        not db.execute(
            "select 1 from scans where source=? and at>?", (source, now - 3)
        ).fetchone(),
        "source cooldown",
    )
    with build_opener(FixedHost).open(
        Request(url, headers={"User-Agent": "ARITHMOS/3.0 literature metadata"}),
        timeout=8,
    ) as stream:
        data = stream.read(1000001)
    require(
        len(data) <= 1000000 and not data.startswith(b"%PDF"),
        "supply an excerpt for PDF or large sources",
    )
    body = data.decode("utf-8")
    db.execute("insert or replace into scans values(?,?,?,?)", (url, source, now, body))
    db.commit()
    return body


def scan(requests, cache="heuresis.sqlite"):
    require(isinstance(requests, list) and 0 < len(requests) <= 10, "1..10 entries")
    out = []
    db = sqlite3.connect(cache)
    try:
        db.execute(
            "create table if not exists scans(url text primary key, source text, at real, body text)"
        )
        seen = set()
        for item in requests:
            for entry in search_urls(item["query"]) if "query" in item else [item]:
                source, url = entry["source"], text(entry["url"], 1024)
                require(url.startswith("https://"), "expected https reference")
                if url in seen:
                    continue
                seen.add(url)
                try:
                    supplied = "excerpt" in entry
                    body = (
                        text(entry["excerpt"], 100000)
                        if supplied
                        else retrieve(db, source, url)
                    )
                    records = []
                    if source in ("crossref", "oeis") and body.lstrip().startswith(
                        ("{", "[")
                    ):
                        parsed = json.loads(body)
                        if source == "crossref":
                            message = parsed.get("message", {})
                            articles = message.get("items", [message])
                            for article in articles[:8]:
                                records.append(
                                    {
                                        k: article[k]
                                        for k in (
                                            "DOI",
                                            "title",
                                            "published",
                                            "update-to",
                                            "relation",
                                        )
                                        if k in article
                                    }
                                )
                        else:
                            articles = (
                                parsed
                                if isinstance(parsed, list)
                                else parsed.get("results", [])
                            )
                            records = [
                                dict(number=a.get("number"), title=a.get("name"))
                                for a in articles[:8]
                            ]
                    elif source == "arxiv" and "<entry>" in body:
                        import xml.etree.ElementTree as ET

                        try:
                            root = ET.fromstring(body)
                        except ET.ParseError as exc:
                            raise ValueError("invalid feed") from exc
                        for article in root.findall("{*}entry")[:8]:
                            records.append(
                                {
                                    k: article.findtext("{*}" + k)
                                    for k in ("id", "title", "published", "updated")
                                }
                            )
                    parser = Extract()
                    parser.feed(body)
                    content = " ".join(" ".join(parser.parts).split())
                    hits = list(
                        re.finditer(
                            r"\b(conjectur\w*|open problem|unsolved|question \d+|disprov\w*|erratum|counterexample|correction)\b",
                            content,
                            re.I,
                        )
                    )
                    excerpts = [
                        content[max(0, h.start() - 80) : h.end() + 320]
                        for h in hits[:6]
                    ]
                    out.append(
                        dict(
                            source=source,
                            url=url,
                            origin="supplied" if supplied else "retrieved",
                            snapshot=digest(body),
                            status="UNCERTAIN",
                            leads=excerpts,
                            records=records,
                            sections=extract(content),
                            references=list(
                                dict.fromkeys(
                                    re.findall(
                                        r"(?:10\.\d{4,9}/[^\s\"<>]+|arXiv:\d{4}\.\d+|A\d{6})",
                                        content,
                                        re.I,
                                    )
                                )
                            )[:16],
                        )
                    )
                except (
                    ValueError,
                    OSError,
                    KeyError,
                    AttributeError,
                    TypeError,
                ) as exc:
                    out.append(
                        dict(
                            source=source,
                            url=url,
                            status="UNAVAILABLE",
                            reason=str(exc)[:150],
                        )
                    )
    finally:
        db.close()
    return out


def extract(content):
    """Tentative statement boundaries, retaining locations in normalized text."""
    marks = list(
        re.finditer(
            r"\b(definition|definição|conjecture|conjectura|open problem|question|theorem|lemma|proof|remark|erratum|correction|counterexample)\s*(?:no\.?\s*)?(?:\d+(?:\.\d+)*)?\s*[.:]?",
            content,
            re.I,
        )
    )
    sections = []
    for i, m in enumerate(marks[:20]):
        end = marks[i + 1].start() if i + 1 < len(marks) else len(content)
        sections.append(
            dict(
                kind=m[1].casefold(),
                offset=m.start(),
                excerpt=content[m.start() : min(end, m.start() + 1200)].strip(),
                truncated=end - m.start() > 1200,
            )
        )
    return sections


def follow(item, cache="heuresis.sqlite"):
    """Explicit second pass. Alternative names are supplied by the reader."""
    names = [text(item["title"], 100), *strings(item.get("aliases", []))]
    require(len(names) <= 3, "at most two equivalent formulations")
    # One request per provider. Do not silently bypass the provider cooldown.
    terms = [text(n, 100) for n in dict.fromkeys(names)]
    query = " OR ".join('"' + n + '"' for n in terms)
    urls = [
        dict(
            source="arxiv",
            url="https://export.arxiv.org/api/query?"
            + urlencode(
                dict(
                    search_query=" OR ".join('all:"' + n + '"' for n in terms),
                    max_results=8,
                    sortBy="submittedDate",
                    sortOrder="descending",
                )
            ),
        ),
        dict(
            source="crossref",
            url="https://api.crossref.org/works?"
            + urlencode(
                {
                    "query.bibliographic": query
                    + " solution correction counterexample",
                    "rows": 8,
                    "sort": "published",
                    "order": "desc",
                }
            ),
        ),
    ]
    return dict(queries=terms, records=scan(urls, cache), status="REVIEW_REQUIRED")


def recurrence_text(params):
    require(
        type(params) == dict
        and set(params) == {"a", "b", "first", "second", "avoid"}
        and all(type(v) == int and abs(v) <= 10000 for v in params.values()),
        "integer recurrence parameters required",
    )
    return "For n >= 0, u(n+2) = ({a})u(n+1) + ({b})u(n), u(0) = {first}, u(1) = {second}. For every n >= 0, u(n) != {avoid}.".format(
        **params
    )


def modular_probe(params, cache):
    """Reduce avoidance to arithmetic progressions using exact finite-state cycles."""
    from math import isqrt, lcm

    a, b, x, y, target = (params[k] for k in ("a", "b", "first", "second", "avoid"))
    family = digest([a, b, x, y])
    disc = a * a + 4 * b
    structural = {
        "discriminant": disc,
        "integer_roots": disc >= 0 and isqrt(disc) ** 2 == disc,
    }

    def report(kind, **kw):
        return dict(outcome=kind, mechanism=family, structure=structural, **kw)

    seq = [x, y]

    def term(n):
        while len(seq) <= n:
            seq.append(a * seq[-1] + b * seq[-2])
        return seq[n]

    for n in range(8):
        if term(n) == target:
            return report("WITNESS", index=n, value=target)
    # Check simple invariant cones before investing in congruences.
    left, right = term(6), term(7)
    if abs(right) > abs(target):
        if abs(a) >= abs(b) + 1 and abs(right) >= abs(left):
            return report(
                "ESCAPE",
                index=7,
                pair=[left, right],
                reason="Reverse triangle inequality preserves |next| >= |current| > |target|.",
            )
        if a >= 1 and b >= 0 and left * right >= 0:
            return report(
                "ESCAPE",
                index=7,
                pair=[left, right],
                reason="Both states have the same weak sign, preserved with nondecreasing magnitude.",
            )
    offset, period = 0, 1
    residues = [0]
    laws = []
    for modulus in (2, 3, 5, 7, 11):
        key = (family, modulus)
        if key not in cache:
            seen = {}
            u, v = x % modulus, y % modulus
            while (u, v) not in seen:
                seen[u, v] = len(seen)
                u, v = v, (a * v + b * u) % modulus
            cache[key] = (seen[u, v], len(seen) - seen[u, v], [i for i, j in seen])
        start, cycle, values = cache[key]
        new = lcm(period, cycle)
        if new > 4096:
            continue
        for n in range(offset, start):
            if term(n) == target:
                return report("WITNESS", index=n, value=target)
        offset = max(offset, start)
        possible = {
            i % cycle
            for i in range(start, len(values))
            if values[i] == target % modulus
        }
        allowed = set(residues)
        candidates = [
            i for i in range(new) if i % period in allowed and i % cycle in possible
        ]
        if len(candidates) * period == len(residues) * new:
            continue
        period, residues = new, candidates
        laws.append(
            dict(modulus=modulus, start=start, period=cycle, residues=sorted(possible))
        )
        if not residues:
            return report("MODULAR_PROOF", prefix=offset, laws=laws)
        # Attack the first exact terms in surviving classes rather than dense enumeration.
        for i in residues[:6]:
            n = offset + (i - offset) % period
            if n <= 160 and term(n) == target:
                return report("WITNESS", index=n, value=target)
    if not laws:
        return report("NO_REDUCTION")
    return report(
        "REDUCTION",
        prefix=offset,
        period=period,
        surviving=len(residues),
        first_classes=residues[:12],
        laws=laws,
        sufficient="Exclude equality on each surviving progression from the prefix onward.",
    )


def infer_recurrence(values):
    """Fit to a prefix, reserve the final three values. No universal claim."""
    from fractions import Fraction

    require(
        isinstance(values, list)
        and 8 <= len(values) <= 80
        and all(type(x) == int and abs(x) <= 10**80 for x in values),
        "supply 8..80 bounded exact terms",
    )
    triples = list(zip(values[1:], values, values[2:]))
    training = triples[:-3]
    for i, (x, y, z) in enumerate(training):
        for u, v, w in training[i + 1 :]:
            det = x * v - y * u
            if not det:
                continue
            a, b = Fraction(z * v - y * w, det), Fraction(x * w - z * u, det)
            if not all(a * m + b * n == p for m, n, p in training):
                return None
            return dict(
                a=str(a),
                b=str(b),
                tested=3,
                holdout=all(a * m + b * n == p for m, n, p in triples[-3:]),
                scope="finite hypothesis only",
            )
    return None


def pilot(item, cache):
    params = item.get("recurrence")
    if params is not None:
        require(
            recurrence_text(params) == item["original"],
            "pilot does not match the statement",
        )
        return modular_probe(params, cache)
    task = item.get("task")
    if task and task["kind"] == "positivity":
        if __package__:
            from .positivity import statement, attack
        else:
            module = runpy.run_path(str(Path(__file__).with_name("positivity.py")))
            statement, attack = module["statement"], module["attack"]
        require(statement(task) == item["original"], "statement mismatch")
        result = attack(task)
        return dict(
            outcome={
                "failed": "INCONCLUSIVE",
                "proof": "POSITIVE",
                "counterexample": "WITNESS",
            }[result["kind"]],
            result=result,
        )
    if task and __package__:
        if task["kind"] == "identity":
            from .identities import Identity
            from .discovery import derive

            require(
                Identity.model_validate(task).text() == item["original"],
                "identity mismatch",
            )
            result = derive(task)
            return dict(
                outcome="WITNESS" if result.get("witness") else "IDENTITY",
                argument=result["argument"],
            )
        if task["kind"] == "orbit":
            from .discovery import direct_orbit, orbit_data
            from .hermes import encode
            from .invention import display, value

            require(
                item["original"]
                == "For every n >= 0, the specified orbit satisfies goal = 0. "
                + encode(task["data"]),
                "orbit mismatch",
            )
            p, start, a, b = orbit_data(task)
            x, y = start
            for n in range(6):
                if value(p, x, y):
                    return dict(outcome="WITNESS", index=n, point=[x, y])
                x, y = value(a, x, y), value(b, x, y)
                if max(x.bit_length(), y.bit_length()) > 256:
                    break
            closure = direct_orbit(task)
            if closure:
                return dict(outcome="INVARIANT", cofactor=display(closure[1][0][0]))
            return dict(outcome="NO_REDUCTION")
    if "samples" in item:
        hypothesis = infer_recurrence(item["samples"])
        if hypothesis:
            return dict(
                outcome="EMPIRICAL" if hypothesis["holdout"] else "FALSIFIED_FIT",
                hypothesis=hypothesis,
            )
    # External arguments are preserved for adversarial inspection, never auto-promoted.
    attack = item.get("argument")
    if attack:
        return dict(
            outcome="ASSISTED_REVIEW",
            **{
                k: text(attack[k])
                for k in ("reduction", "lifting", "attack", "remaining")
            },
        )
    return dict(outcome="NO_PILOT")


def rank(items, limit=3, today=None):
    today = today or date.today()
    require(
        type(items) == list and len(items) <= 500 and 1 <= limit <= 20, "invalid batch"
    )
    families = Counter()
    candidates = {}
    for item in items:
        original = text(item["original"], 12000)
        key = digest(" ".join(original.split()))
        paper = text(item["paper"], 1000)
        checks = {}
        for ev in item.get("evidence", []):
            kind = ev["kind"]
            require(
                kind
                in ("primary", "solutions", "equivalence", "corrections", "related"),
                "unknown review category",
            )
            require(
                text(ev["url"], 1000).startswith("https://")
                and urlsplit(ev["url"]).hostname,
                "source needed",
            )
            text(ev["finding"])
            age = (today - date.fromisoformat(ev["date"])).days
            require(
                age >= 0
                and ev["verdict"] in ("open", "clear", "conflict", "solved", "unknown"),
                "invalid evidence",
            )
            checks.setdefault(kind, []).append((ev["verdict"], age, ev["url"]))
        conflict = any(
            v in ("conflict", "solved") for rows in checks.values() for v, _, _ in rows
        )
        needed = [
            k
            for k in ("primary", "solutions", "equivalence", "corrections", "related")
            if not any(
                v == ("open" if k == "primary" else "clear") and d <= 90
                for v, d, _ in checks.get(k, [])
            )
        ]
        if (
            len(
                {
                    urlsplit(u).hostname.removeprefix("www.")
                    for rows in checks.values()
                    for _, d, u in rows
                    if d <= 90
                }
            )
            < 2
        ):
            needed.append("independent reference")
        if any(
            v != ("open" if k == "primary" else "clear")
            for k, rows in checks.items()
            for v, _, _ in rows
        ):
            needed.append("unresolved evidence")
        status = "EXCLUDED" if conflict else "UNCERTAIN" if needed else "REPORTED_OPEN"
        if key in candidates:
            old = candidates[key]
            old["status"] = (
                "EXCLUDED" if "EXCLUDED" in (old["status"], status) else "UNCERTAIN"
            )
            old["missing"].append("reconcile duplicate sources")
            continue
        candidates[key] = dict(
            id=key,
            original=original,
            paper=paper,
            status=status,
            missing=needed,
            input=item,
            source_records=item.get("evidence", []),
        )
    cache = {}
    remaining = limit * 3
    for c in sorted(candidates.values(), key=lambda x: x["status"] != "REPORTED_OPEN"):
        item = c.pop("input")
        if c["status"] == "EXCLUDED" or not remaining:
            trial = {"outcome": "SKIPPED"}
        else:
            trial = pilot(item, cache)
            if trial["outcome"] != "NO_PILOT":
                remaining -= 1
        c["trial"] = trial
        if item.get("task"):
            c["task"] = item["task"]
        if trial["outcome"] == "REDUCTION" and c["status"] == "REPORTED_OPEN":
            c["problem"] = dict(
                original=c["original"],
                references=list(dict.fromkeys(e["url"] for e in c["source_records"])),
                obstacle="Residual index classes. "
                + json.dumps(trial["laws"], separators=(",", ":")),
                sufficient=trial["sufficient"]
                + " Prefix checked through indices below "
                + str(trial["prefix"])
                + ".",
            )
        family = trial.get("mechanism")
        if family:
            families[family] += 1
    for c in candidates.values():
        t = c["trial"]
        c["siblings"] = max(0, families[t.get("mechanism")] - 1)

    def order(c):
        t = c["trial"]
        return (
            c["status"] != "REPORTED_OPEN",
            t["outcome"] != "REDUCTION",
            t.get("surviving", 1) / t.get("period", 1),
            -c["siblings"],
            c["id"],
        )

    ordered = sorted(candidates.values(), key=order)

    def queue(outcomes, status=None):
        return [
            c["id"]
            for c in ordered
            if c["trial"]["outcome"] in outcomes
            and (not status or c["status"] == status)
        ][:limit]

    return dict(
        as_of=today.isoformat(),
        candidates=ordered,
        verify=queue({"REDUCTION"}, "UNCERTAIN"),
        deepen=queue({"REDUCTION"}, "REPORTED_OPEN"),
        explore=queue({"EMPIRICAL"}),
        audit=queue(
            {
                "ESCAPE",
                "MODULAR_PROOF",
                "WITNESS",
                "IDENTITY",
                "POSITIVE",
                "INVARIANT",
                "ASSISTED_REVIEW",
            }
        ),
        scope="Documentary status is supplied, not independently certified. Surviving residue density measures coverage only.",
    )


def select(items, current=None, *, limit=3, today=None):
    """KAIROS. Never replace the locked target in place."""
    if __package__:
        from . import hermes as h
    else:
        from types import SimpleNamespace

        h = SimpleNamespace(**portable)
    excluded = set()
    if current is not None:
        old = h.unpack(current)
        if old.get("mode") != "autonomous" or old["phase"] != "REVIEW":
            return current
        excluded = set(old.get("previous", [])) | {
            digest(" ".join(old["problem"]["original"].split()))
        }
    pool = [x for x in items if digest(" ".join(x["original"].split())) not in excluded]
    board = rank(pool, limit, today)
    table = {x["id"]: x for x in board["candidates"]}
    for key in board["audit"] + board["deepen"]:
        c = table[key]
        if c["status"] != "REPORTED_OPEN":
            continue
        if "problem" in c:
            problem = c["problem"]
        else:
            problem = dict(
                original=c["original"],
                references=list(dict.fromkeys(e["url"] for e in c["source_records"])),
                obstacle="Audit the preliminary result against the original and all boundary cases.",
                sufficient="Reconstruct the proof or a witness with exact arithmetic.",
            )
            if "task" in c:
                problem["task"] = c["task"]
        s = h.unpack(h.start(problem))
        s.update(
            mode="autonomous",
            previous=sorted(excluded),
            pilot=c["trial"],
            initial=c["source_records"],
        )
        packet = h.seal(s)
        if __package__ and problem.get("task", {}).get("kind") in (
            "identity",
            "positivity",
        ):
            from .discovery import solve

            return solve(packet)
        return packet
    return current or dict(decision="need evidence", verify=board["verify"])


def consult(packet, stage, query, reason, *, fetch=scan, archive=None):
    """One explicit lookup. Return the updated packet, never cache a failed lookup."""
    if __package__:
        from . import hermes as h
    else:
        from types import SimpleNamespace

        h = SimpleNamespace(**portable)
    s = h.unpack(packet)
    q = " ".join(text(query, 500).split())
    require(stage in ("initial", "research", "final"), "unknown search phase")
    key = digest([stage, q])
    records = s.setdefault("literature", {})
    if key in records:
        return packet
    if stage == "initial":
        require(not s.get("initial") and not s["spent"], "initial search closed")
    elif stage == "research":
        require(
            reason["trigger"] in ("obstacle", "solution", "dependency"),
            "unjustified search",
        )
        text(reason["detail"])
        require(s["phase"] in ("THEORY", "REVIEW", "CANDIDATE"), "research closed")
        if digest(["initial", q]) in records and reason["trigger"] != "solution":
            return packet
    else:
        require(
            s["phase"] in ("AUDITED", "VERIFIED", "ASSISTED_REVIEW"),
            "premature final check",
        )
    rows = fetch([{"query": q}])
    require(
        rows
        and all(not r.get("error") and r.get("status") != "UNAVAILABLE" for r in rows),
        "incomplete lookup",
    )
    if archive is not None:
        archive(digest(rows), rows)
    records[key] = dict(
        leads=[r.get("leads", [])[:1] for r in rows],
        query=q,
        stage=stage,
        reason=reason,
        results=digest(rows),
        urls=list(dict.fromkeys(text(r["url"], 1024) for r in rows)),
        review="unassessed",
    )
    s.update(parent=packet["sha256"], revision=s["revision"] + 1)
    return h.seal(s)


if __name__ == "__main__":
    import sys

    with open(sys.argv[2], encoding="utf8") as f:
        request = json.load(f)
    print(
        json.dumps(
            {"rank": rank, "scan": scan, "follow": follow, "select": select}[
                sys.argv[1]
            ](request),
            ensure_ascii=False,
        )
    )
