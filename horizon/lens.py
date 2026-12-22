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
