from .store import require, sha

ROLES = dict(
    THEORIA="prove lemma",
    GENESIS="invent construction",
    ANALYSIS="derive reduction",
    COMPUTATIO="find exact witness",
    EPISTEME="check literature",
    ELEGCHOS="attack proof",
)
NEXT = dict(
    CREATED=["READY"],
    READY=["RUNNING"],
    RUNNING=["WAITING", "COMPLETED", "SUSPENDED"],
    WAITING=["SUSPENDED", "RUNNING", "COMPLETED"],
    SUSPENDED=["RESUMED"],
    RESUMED=["RUNNING"],
    COMPLETED=[],
    TERMINATED=[],
)


def jobs(s):
    return {k[2:]: v for k, v in s.items() if k.startswith("j:")}


def active(s):
    return [
        v
        for v in jobs(s).values()
        if v["state"] in ("READY", "RUNNING", "WAITING", "RESUMED", "SUSPENDED")
    ]


def create(s, d):
    for k in ("goal", "strategy", "role", "success", "stop", "domain", "tools", "cost"):
        require(d.get(k) or k == "tools" and d[k] == [], k)
    require(d["role"] in ROLES and type(d["cost"]) == int and d["cost"] > 0)
    require(set(d["tools"]) <= set(s["tools"]), "tool unavailable")
    for x in d.get("deps", []):
        require("m:" + x in s)
    key = sha(
        [
            s["target"],
            " ".join(d["goal"].split()),
            d["strategy"],
            sorted(d.get("deps", [])),
        ]
    )
    require("j:" + key not in s, "duplicate route")
    s["j:" + key] = dict(
        spec=d, state="CREATED", parent="coordinator", history=["CREATED"], spent=0
    )
    return key


def rank(s, j):
    d = j["spec"]
    w = s["policy"]["weights"]
    stats = s.get("stats:" + d["domain"] + d["role"] + d["strategy"], [0, 0])
    return (
        d.get("relevance", 1)
        + d.get("closure", 1)
        + d.get("progress", 0)
        + w * (stats[0] + 1) / (stats[1] + 2)
    ) / (d["cost"] * (1 + d.get("overlap", 0)))


def ready(s):
    return sorted(
        [
            k
            for k, j in jobs(s).items()
            if j["state"] == "CREATED"
            and all(
                s["m:" + x]["status"] in ("audited", "verified")
                for x in j["spec"].get("deps", [])
            )
        ],
        key=lambda k: -rank(s, s["j:" + k]),
    )


def transition(s, k, to, d):
    j = s["j:" + k]
    old = j["state"]
    spec = j["spec"]
    require(
        to in NEXT[old] or to == "TERMINATED" and old not in ("TERMINATED", "COMPLETED")
    )
    if to == "READY":
        require(k in ready(s) and len(active(s)) < s["limit"], "no authorized slot")
        free = s["budget"] - s["spent"] - sum(x["allocation"] for x in active(s))
        j["allocation"] = min(free, spec["cost"] * (2 if spec.get("progress") else 1))
        require(j["allocation"] > 0, "budget")
        j["brief"] = dict(
            target=s["target"],
            specialty=ROLES[spec["role"]],
            spec=spec,
            allocation=j["allocation"],
            memory=[s["m:" + x] for x in spec.get("deps", [])],
            instructions=s["policy"]["prompt"] + " Never delegate.",
        )
    if to == "RUNNING":
        require(
            all(
                s["m:" + x]["status"] in ("verified", "audited")
                for x in spec.get("deps", [])
            ),
            "stale dependency",
        )
        require(
            d.get("native")
            and d.get("receipt")
            and all(x is j or x.get("native") != d["native"] for x in active(s)),
            "native confirmation required",
        )
        require(j.get("native", d["native"]) == d["native"])
        j["native"] = d["native"]
    if old != "CREATED" and to != "READY":
        require(d.get("receipt"), "host receipt required")
    if to in ("COMPLETED", "TERMINATED") and "allocation" in j:
        units = d.get("units", j["allocation"])
        require(type(units) == int and 0 <= units <= j["allocation"])
        s["spent"] += units
        j["spent"] = units
        j["tokens"] = d.get("tokens")
        if to == "COMPLETED":
            j["result"] = d["result"]
            j["order"] = 1 + sum(v["state"] == "COMPLETED" for v in jobs(s).values())
            m = s["m:" + d["result"]]
            require(m["source"] == k)
            stats = s.setdefault(
                "stats:" + spec["domain"] + spec["role"] + spec["strategy"], [0, 0]
            )
            stats[1] += 1
            stats[0] += int(m["status"] in ("verified", "audited"))
    j["state"] = to
    j["history"].append(dict(state=to, receipt=d.get("receipt")))
    return j
