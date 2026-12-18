import re, itertools
from agents.authority import record
from agents.retrieval import words
from agents.supervisor import advise
from models import Finding


def compare(ev, flags, docs, override=""):
    claims = [r for r in ev if not record(r)]
    out = []

    def add(kind, rows, open_case, inferred=False):
        out.append(
            Finding(
                kind=kind,
                sources=[r["key"] for r in rows],
                quotes=[r["text"] for r in rows],
                unresolved=open_case,
                inferred=inferred,
            ).model_dump()
        )

    for r in ev:
        a = record(r)
        if (
            a
            and a[1] != override
            and a[1] in docs
            and a[2].lower() != docs[a[1]]["approval"].lower()
        ):
            for c in claims:
                if c["doc"] == a[1]:
                    add("Authority contradiction", [r, c], True)
        if flags[r["doc"]] in ("Unknown", "Incomplete"):
            add("Missing evidence", [r], True)
    for a, b in itertools.combinations(claims, 2):
        x, y = a["text"].lower(), b["text"].lower()
        if not words(x) & words(y):
            continue
        kind = None
        for pattern, label in [
            (r"\b\d{4}-\d\d-\d\d\b", "Temporal"),
            (r"\b\d+(?:\.\d+)?\b", "Numerical"),
        ]:
            u, w = re.findall(pattern, x), re.findall(pattern, y)
            if u and w and u != w:
                kind = label
                break
        neg = lambda t: bool(
            re.search(r"\b(not|never|forbidden|prohibited|cannot)\b", t)
        )
        if neg(x) != neg(y):
            kind = "Procedural"
        if kind:
            unresolved = all(
                flags[r["doc"]] not in ("Superseded", "Expired", "Rejected", "Future")
                for r in (a, b)
            )
            add(kind + " contradiction", [a, b], unresolved)
    return claims, out


def detect(s, v):
    claims, out = compare(s["evidence"], s["authority"], s["docs"])
    a = advise(
        s,
        "Contradiction",
        "Select the statements in incompatible pairs, ignoring approval records.",
        [r["text"] for r in claims],
    )
    picks = a.get("selections", {}).get("Contradiction", [])
    if len(set(picks)) == 2:
        pair = [claims[i] for i in picks]
        keys = [r["key"] for r in pair]
        if not any(set(f["sources"]) == set(keys) for f in out):
            out.append(
                Finding(
                    kind="Procedural contradiction",
                    sources=keys,
                    quotes=[r["text"] for r in pair],
                    unresolved=True,
                    inferred=True,
                ).model_dump()
            )
    return dict(claims=claims, conflicts=out, **a)
