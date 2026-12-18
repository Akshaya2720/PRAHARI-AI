from copy import deepcopy
from agents.authority import classify, record
from agents.contradiction import compare
from agents.verifier import verify
from agents.supervisor import advise


def links(ev, docs, result, conflicts, flags):
    edges = []
    for r in ev:
        i, k = r["doc"], r["key"]
        edges.append((i, k, "Supports"))
        edges.append((i, "approval:" + i, "Requires approval"))
        if record(r):
            edges.append(("approval:" + record(r)[1], k, "Depends on"))
        if (
            docs[i]["supersedes"]
            and flags.get(i) == "Active"
            and flags.get(docs[i]["supersedes"]) == "Superseded"
        ):
            edges.append((i, docs[i]["supersedes"], "Supersedes"))
        if k in result["citations"]:
            edges.append(("Conclusion", k, "Depends on"))
    for n, f in enumerate(conflicts):
        for k in f["sources"]:
            edges.append((k, "Conflict " + str(n), "Contradicts"))
        if f["unresolved"]:
            edges.append(("Conflict " + str(n), "Conclusion", "Invalidates"))
    for m in result["missing"]:
        edges.append(("Conclusion", "Missing " + m, "Depends on"))
    return [list(x) for x in sorted(set(edges))]


def simulate(s, v):
    rows = v.rows()
    ev = deepcopy(s["evidence"])
    docs = deepcopy(s["docs"])
    base = verify(rows, ev, s["authority"], s["conflicts"])
    edges = links(ev, docs, base, s["conflicts"], s["authority"])
    out = dict(baseline=base, dependencies=edges, delta={})
    scenario = s.get("scenario")
    if not scenario:
        return out
    i, action = scenario["id"], scenario["action"]
    override = blocked = ""
    if i not in docs:
        return dict(
            out,
            delta=dict(
                result=base,
                affected=[],
                added=[],
                removed=[],
                authority=s["authority"],
                new=[],
                warning="Target deleted since previous run. Scenario no longer applicable.",
            ),
        )
    if action == "Remove":
        docs.pop(i, None)
        ev = [r for r in ev if r["doc"] != i]
    elif action == "Expire":
        docs[i]["expiry"] = "1900-01-01"
    elif action == "Challenge":
        blocked = scenario["key"]
    elif action in ("Approved", "Pending", "Rejected", "Unknown"):
        docs[i]["approval"] = action
        if scenario.get("sync"):
            override = i
            ev = [r for r in ev if not (record(r) and record(r)[1] == i)]
    else:
        raise ValueError("Unknown scenario")
    flags = classify(docs, ev, override)
    _, conflicts = compare(ev, flags, docs, override)
    for f in s["conflicts"]:
        if f["inferred"] and set(f["sources"]).issubset({r["key"] for r in ev}):
            conflicts.append(f)
    changed = verify(rows, ev, flags, conflicts, blocked)
    revised = links(ev, docs, changed, conflicts, flags)
    affected = [
        r["key"]
        for r in s["evidence"]
        if flags.get(r["doc"]) != s["authority"][r["doc"]]
        or r["key"] == blocked
        or r not in ev
    ]
    out["delta"] = dict(
        result=changed,
        affected=affected,
        added=[e for e in revised if e not in edges],
        removed=[e for e in edges if e not in revised],
        authority=flags,
        new=[f for f in conflicts if f not in s["conflicts"]],
    )
    out.update(
        advise(
            s,
            "Counterfactual",
            "Select conclusions that require review after the change.",
            [base, changed],
        )
    )
    return out
