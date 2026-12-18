from agents.authority import classify
from agents.contradiction import compare
from scripts.generate_demo_data import DATA


def sample():
    docs = {
        i: dict(
            approval=status,
            issuer="Fiction",
            issued="2026-01-01",
            expiry=expiry,
            supersedes=old,
        )
        for i, _, _, status, old, expiry in DATA
    }
    ev = [dict(doc=i, key=i, text=line) for i, _, line, *_ in DATA]
    return docs, ev


def test_types():
    d, e = sample()
    f = classify(d, e)
    assert (f["C26"], f["M24"], f["EXP"], f["QA"]) == (
        "Pending",
        "Active",
        "Expired",
        "Superseded",
    )
    assert {x["kind"].split()[0] for x in compare(e, f, d)[1]} == {
        "Temporal",
        "Numerical",
        "Procedural",
        "Missing",
    }
    d["C26"]["approval"] = "Approved"
    assert classify(d, e)["C26"] == "Disputed"
