from agents.supervisor import advise
from agents.authority import record
from models import Report


def verify(rows, ev, flags, conflicts, blocked=""):
    valid = lambda r: all(
        rows.get(r["key"], {}).get(k) == r[k] for k in ("doc", "page", "text")
    )
    bad = [r["key"] for r in ev if not valid(r) or r["key"] == blocked]
    eligible = [
        r
        for r in ev
        if not record(r) and r["key"] not in bad and flags.get(r["doc"]) == "Active"
    ]
    if any(flags.get(r["doc"]) in ("Unknown", "Incomplete", "Disputed") for r in ev):
        bad.extend(
            r["key"]
            for r in ev
            if flags.get(r["doc"]) in ("Unknown", "Incomplete", "Disputed")
            and r["key"] not in bad
        )
    missing = [] if eligible else ["No applicable approved passage"]
    if bad:
        missing.append(
            "Check missing metadata, disputed authority or challenged citations"
        )
    issue = any(c["unresolved"] for c in conflicts)
    review = bool(missing or issue)
    status = (
        "Insufficient evidence"
        if missing
        else "Review required"
        if issue
        else "Verified"
    )
    clash = any(
        c["unresolved"] and len(set(c["sources"]) & {r["key"] for r in eligible}) >= 2
        for c in conflicts
    )
    if clash:
        answer = "Applicable passages disagree. No single conclusion."
    elif eligible:
        answer = ("Provisional · " if review else "") + " ".join(
            dict.fromkeys(r["text"] for r in eligible)
        )
    else:
        answer = "No supported conclusion."
    return Report(
        status=status,
        answer=answer,
        citations=[r["key"] for r in eligible],
        unsupported=bad,
        missing=missing,
        review=review,
    ).model_dump()


def verifier(s, v):
    if s.get("review", {}).get("refresh"):
        return {}
    result = verify(v.rows(), s["evidence"], s["authority"], s["conflicts"])
    a = advise(
        s,
        "Verifier",
        "Select exact excerpts that answer the query. Exclude unrelated statements.",
        [r["text"] for r in s["claims"]],
    )
    if s["ai"] and result["citations"]:
        selected = {
            s["claims"][i]["key"] for i in a.get("selections", {}).get("Verifier", [])
        }
        if not set(result["citations"]).issubset(selected):
            result.update(
                review=True,
                status="Insufficient evidence",
                answer="Source relevance requires review.",
                citations=[],
            )
            result["missing"].append("Model did not corroborate source relevance")
    return dict(result=result, **a)
