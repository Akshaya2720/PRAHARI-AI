from datetime import date
import re
from agents.supervisor import advise


def record(r):
    return re.fullmatch(
        r"Approval for ([\w-]+): (Approved|Pending|Rejected)\.?", r["text"], re.I
    )


def classify(docs, ev, override=""):
    def status(m):
        if m["approval"] != "Approved":
            return m["approval"]
        today = date.today().isoformat()
        if not m["issued"] or not m["issuer"].strip():
            return "Incomplete"
        if m["issued"] > today:
            return "Future"
        if m["expiry"] and m["expiry"] < today:
            return "Expired"
        return "Active"

    flags = {i: status(m) for i, m in docs.items()}
    for r in ev:
        a = record(r)
        if a and flags.get(r["doc"]) == "Active":
            i = a[1]
            if (
                i in docs
                and i != override
                and docs[i]["approval"].lower() != a[2].lower()
            ):
                flags[i] = "Disputed"
    for i, m in docs.items():
        old = m["supersedes"]
        if old in docs and flags[i] == "Active" and flags[old] == "Active":
            if (
                m["issuer"] == docs[old]["issuer"]
                and m["issued"] >= docs[old]["issued"]
            ):
                flags[old] = "Superseded"
    return flags


def authority(s, v):
    flags = classify(s["docs"], s["evidence"])
    a = advise(
        s,
        "Authority",
        "Flag metadata rows with missing approval, dates or issuer.",
        [s["docs"][r["doc"]] for r in s["evidence"]],
    )
    return dict(authority=flags, **a)
