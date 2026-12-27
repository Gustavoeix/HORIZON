"""Public bibliographic search. Only explicit search strings leave the host."""
import json
from urllib.parse import urlencode
from urllib.request import urlopen

FACETS = ("literature", "known_proofs", "failed_attempts", "equivalences",
          "applicable_theorems", "algebraic", "analytic", "combinatorial",
          "geometric", "invariants", "special_cases", "generalizations",
          "counterexamples", "connections", "obstacles")


def search(request):
    if set(request) - {"queries", "limit"}:
        raise ValueError("send only explicit public queries and limit")
    queries, limit = request.get("queries"), request.get("limit", 10)
    if (type(queries) is not list or not 1 <= len(queries) <= 6 or
            type(limit) is not int or not 1 <= limit <= 50):
        raise ValueError("expected 1–6 queries and 1–50 results per query")
    for q in queries:
        if type(q) is not str or not 1 <= len(q.strip()) <= 240:
            raise ValueError("invalid public search string")
    papers, failures = {}, []
    for q in dict.fromkeys(queries):
        params = urlencode({"query.bibliographic": q, "rows": limit,
                            "select": "DOI,title,published,reference"})
        try:
            with urlopen("https://api.crossref.org/works?" + params, timeout=8) as r:
                items = json.loads(r.read(2500000))["message"]["items"]
            for item in items[:limit]:
                doi = item["DOI"].lower()
                if doi in papers or not item.get("title"):
                    continue
                refs = [ref["DOI"].lower() for ref in item.get("reference", []) if ref.get("DOI")]
                papers[doi] = dict(title=item["title"][0][:500], url="https://doi.org/"+doi,
                                   query=q, references=refs[:30])
        except (OSError, ValueError, KeyError, TypeError, AttributeError, IndexError):
            failures.append(q)
    return dict(records=list(papers.values()), failed_queries=failures,
                scope="Crossref metadata only. Review hypotheses and proofs against the cited text.")


def match(catalog, nodes, relevant, conjecture):
    """Give the host a short reading queue, never additional axioms."""
    import re
    if type(catalog) is not list or len(catalog) > 500:
        raise ValueError("expected up to 500 bibliographic records")

    def terms(text):
        return set(re.findall(r"[^\W\d_]{4,}", text.casefold())) - {
            "with", "from", "that", "this", "some", "sobre", "para", "como", "uma", "conjecture"}

    topics = {k:terms(nodes[k].get("statement","")) for k in sorted(relevant)}
    topics["conjecture"] = terms(conjecture)
    queue = {}
    for paper in catalog:
        if type(paper) is not dict or any(type(paper.get(k)) is not str for k in ("title","url")):
            raise ValueError("expected title and url")
        words = terms(paper["title"])
        hits = {k:sorted(words & topic) for k,topic in topics.items() if words & topic}
        if hits:
            best = max(hits, key=lambda k:len(hits[k]))
            queue[paper["url"]] = dict(title=paper["title"],url=paper["url"], link=best,
                                       overlap=hits[best])
    return sorted(queue.values(),key=lambda x:(-len(x["overlap"]),x["url"]))[:20]


def reading_plan(conjecture, uncovered, bottlenecks):
    """Offline prompts. Sending search strings to Crossref is a separate action."""
    questions = (
        "Find a survey and trace its references to primary sources.",
        "Record theorem numbers, exact assumptions and what each proof establishes.",
        "Locate the first unjustified step or missing estimate in earlier approaches.",
        "Check both implications and any change of domain or quantifiers.",
        "Match the hypotheses of each candidate theorem against open obligations.",
        "Seek a normal form or an ideal capturing the constraints.",
        "Identify inequalities and where uniform control is needed.",
        "Encode the objects by a graph, counting argument or extremal family.",
        "Identify a geometric representation and justify the return map.",
        "Determine what admissible transformations preserve.",
        "Test the smallest nontrivial cases and isolate their extra assumptions.",
        "Relax one hypothesis and record the first failure.",
        "Try boundary cases and verify any witness on the original statement.",
        "Transfer a structure from another field and list missing bridge lemmas.",
        "Identify a necessary intermediate result shared by competing routes.")
    return [dict(facet=facet, question=prompt, focus=bottlenecks[:8],
                 suggested_query=conjecture[:190]+" "+facet.replace("_"," "))
            for facet,prompt in zip(FACETS,questions) if facet in uncovered]


def arxiv(entries):
    """Import bounded arXiv HTML math annotations from explicitly selected IDs."""
    from html.parser import HTMLParser
    from http.client import HTTPException
    import re
    import time

    class Reader(HTMLParser):
        def __init__(self):
            super().__init__()
            self.items = []
            self.seen = 0
            self.used = 0
            self.in_title = False
            self.title = ""

        def handle_starttag(self, tag, attrs):
            if tag == "title":
                self.in_title = True
            if tag == "math":
                self.seen += 1
                expr = dict(attrs).get("alttext") or ""
                if not any(x in expr for x in ("=",r"\ge",r"\le","≥","≤")):
                    return
                if not 1 <= len(expr) <= 1500 or "$" in expr or self.used+len(expr)>29000:
                    return
                self.items.append("$$"+expr+"$$")
                self.used += len(expr)+5

        def handle_endtag(self, tag):
            if tag == "title":
                self.in_title = False

        def handle_data(self, data):
            if self.in_title:
                self.title = (self.title+data)[:500]

    if type(entries) is not list or not 1 <= len(entries) <= 3:
        raise ValueError("select 1–3 public arXiv records per request")
    for entry in entries:
        if (type(entry) is not dict or set(entry)!={"id","domain"}
                or type(entry["id"]) is not str
                or not re.fullmatch(r"[0-9]{4}\.[0-9]{4,5}(?:v[1-9][0-9]{0,2})?",entry["id"])
                or type(entry["domain"]) is not str or not 1 <= len(entry["domain"].strip()) <= 120):
            raise ValueError("expected a modern arXiv ID and domain")
    papers, log = [], []
    for i,entry in enumerate(entries):
        if i:
            time.sleep(3)
        url = "https://arxiv.org/html/"+entry["id"]
        reader = Reader()
        try:
            with urlopen(url, timeout=10) as stream:
                html = stream.read(4000001)
            reader.feed(html[:4000000].decode("utf-8",errors="replace"))
            reader.close()
            log.append(dict(source=url, title=reader.title, math_tags=reader.seen,
                            extracted=len(reader.items),truncated=len(html)>4000000))
            if reader.items:
                papers.append(dict(source=url,domain=entry["domain"],text="\n".join(reader.items)))
        except (OSError,HTTPException,ValueError):
            log.append(dict(source=url,error="HTML unavailable"))
    return papers,log


def follow(request):
    """Best-first bibliography expansion on Crossref DOI edges, never arbitrary URLs."""
    from heapq import heappop, heappush
    import re
    from urllib.parse import quote
    from http.client import HTTPException

    if set(request)-{"queries","limit","seeds","depth","max_lookups","focus"}:
        raise ValueError("unknown citation parameters")
    depth,cap = request.get("depth",2),request.get("max_lookups",12)
    if type(depth) is not int or not 0<=depth<=5 or type(cap) is not int or not 1<=cap<=40:
        raise ValueError("depth 0–5 and 1–40 DOI lookups")
    seeds = request.get("seeds",[])
    focus = request.get("focus","")
    if type(seeds) is not list or len(seeds)>40 or type(focus) is not str or len(focus)>2000:
        raise ValueError("invalid seeds or local focus")
    def doi(x):
        if type(x) is str and re.fullmatch(r"10\.[0-9]{4,9}/[!-~]{1,180}",x.strip()):
            return x.strip().lower()
    def words(text):
        return set(re.findall(r"[^\W\d_]{4,}",text.lower()))
    if not all(doi(s) for s in seeds) or not (seeds or request.get("queries")):
        raise ValueError("supply public DOI seeds or search queries")
    results = search({k:request[k] for k in ("queries","limit") if k in request}) if "queries" in request else {}
    vocabulary = words(focus+" "+" ".join(request.get("queries",[])))
    records,queued,edges,errors = {},[],set(),[]
    def enqueue(key,level,priority):
        if key and level<=depth:
            heappush(queued,(0 if level==0 else 1,level-priority,level,key))
    def ingest(key,title,refs,level):
        score = len(words(title)&vocabulary)
        links = sorted({doi(r) for r in refs if doi(r) and doi(r)!=key})
        records[key] = dict(title=title,url="https://doi.org/"+key,depth=level,
                            overlap=score,references=links[:50])
        for ref in links[:50]:
            edges.add((key,ref))
            enqueue(ref,level+1,score)
    for record in results.get("records",[]):
        key = doi(record["url"].removeprefix("https://doi.org/"))
        if key:
            ingest(key,record["title"],record["references"],0)
    for s in seeds:
        enqueue(doi(s),0,0)
    seen = set(records)
    count = 0
    while queued and count<cap:
        _,_,level,key = heappop(queued)
        if key in seen:
            continue
        seen.add(key)
        count += 1
        try:
            with urlopen("https://api.crossref.org/works/"+quote(key,safe=""),timeout=6) as r:
                item = json.loads(r.read(2000000))["message"]
            if doi(item.get("DOI"))!=key:
                raise ValueError("DOI mismatch")
            title = item["title"][0]
            if type(title) is not str:
                raise ValueError("title missing")
            ingest(key,title[:500],[r.get("DOI") for r in item.get("reference",[])],level)
        except (OSError,HTTPException,ValueError,KeyError,TypeError,AttributeError,IndexError):
            errors.append(key)
    return dict(records=sorted(records.values(),key=lambda r:(-r["overlap"],r["depth"],r["url"])),
                edges=sorted(edges),failed_queries=results.get("failed_queries",[]),failed_dois=errors,
                lookups=count,pending=len({key for _,_,_,key in queued}-seen),
                scope="Crossref metadata and outgoing citations only. No proof status inferred.")


def on_obstacle(report,settings):
    """Use only explicit public seeds. Rank locally by the currently blocked obligation."""
    if type(settings) is not dict or set(settings)-{"queries","seeds","focus","depth","max_lookups","limit"}:
        raise ValueError("expected public literature settings")
    if report.get("target_status") in ("proved","refuted"):
        return dict(skipped="target already decided")
    if "literature" not in report or report.get("stop")=="attempt_limit" and not report.get("trace"):
        return dict(skipped="no completed investigation")
    attempts = report["literature"].get("bridges",{}).get("attempts",[])
    blocked = [a["goal"] for a in attempts if a["phase"]=="base" and a["status"]=="open"]
    for key in report["unavoidable"]:
        blocked.append(report["hypotheses"][key].get("statement",key))
    if not blocked:
        return dict(skipped="no recorded open obligation")
    focus = settings.get("focus","")
    if type(focus) is not str:
        raise ValueError("expected a local focus string")
    # follow uses focus locally. It transmits public queries and DOI identifiers only.
    out = follow(dict(settings,focus=(" ".join(reversed(blocked))+" "+focus)[:2000]))
    return dict(out,blocked=blocked)


def next_observation(problem, certificate, history):
    """Read a checked finite policy along a public observation history, offline.

    The caller must acquire observations through the specified channel. This
    function authenticates the policy, never the caller's observation claims.
    """
    from .prism import verify
    if (type(problem) is not dict or problem.get("kind") != "finite_guidance"
            or type(history) is not list or len(history)>12
            or not verify(problem, certificate)["accepted"]):
        raise ValueError("a replayed finite observation policy is required")
    node = certificate["receipt"]["tree"]
    price = 0
    for row in history:
        if (type(row) is not list or len(row)!=2 or "test" not in node or
                row[0]!=node["test"] or type(row[1]) is not str or row[1] not in node["branches"]):
            raise ValueError("observation outside the authorized branch")
        price += problem["tests"][row[0]][0]
        node = node["branches"][row[1]]
    if "test" in node:
        return {"test":node["test"],"spent":price,"next_price":problem["tests"][node["test"]][0]}
    j = node["deliver"]
    return {"instruction":j,"spent":price,"next_price":problem["prices"][j]}


def proof_view(problem, parsed, charge):
    """Local backward projection. No retrieval, inference or new assumptions."""
    from scale.strategy import cone

    seeds, goals, rules = parsed
    relevant = cone(seeds, rules, goals, charge)
    touched = set(goals)
    for prem, _, _ in relevant.values():
        touched.update(prem)
    return {
        "hypotheses": sorted(seeds & touched),
        "goals": list(goals),
        "rules": {i: [list(prem), head, cost] for i, (prem, head, cost) in relevant.items()},
        "max_cost": problem["max_cost"],
        **({"max_depth": problem["max_depth"]} if "max_depth" in problem else {}),
    }


def independent_goals(seeds, goals, rules):
    """Components of the full backward cone, including alternative producers.

    Seeds are available for free. Every other dependency connects its head
    to its inputs even if it was absent from the first successful trace.
    The caller prepays a linear scan of rules and incidences.
    """
    from collections import defaultdict
    from scale.strategy import cone

    live = cone(seeds, rules, goals, lambda n: None)
    neighbors = defaultdict(set)
    producers = defaultdict(list)
    for key, (premises, head, _) in live.items():
        producers[head].append(key)
        for atom in premises:
            if atom not in seeds:
                neighbors[head].add(atom)
                neighbors[atom].add(head)
    covered = set()
    targets = set(goals) - seeds
    parts = []
    for root in sorted(targets):
        if root in covered:
            continue
        todo, atoms = [root], {root}
        while todo:
            v = todo.pop()
            unseen = neighbors[v] - atoms
            atoms.update(unseen)
            todo.extend(unseen)
        covered.update(atoms)
        ids = sorted(i for atom in atoms for i in producers[atom])
        used = {x for i in ids for x in rules[i][0] if x in seeds}
        parts.append({"facts": sorted(used), "goals": sorted(atoms & targets),
                      "rules": {i: rules[i] for i in ids}})
    return parts
