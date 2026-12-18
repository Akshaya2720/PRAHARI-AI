import re
from agents.supervisor import advise


def words(t):
    return {
        w.rstrip("s")
        for w in re.findall("[a-z]{3,}", t.lower())
        if w
        not in "what how the for are does every when should require required requires must with often many current approved which and interval days rule".split()
    }


def retrieve(s, v):
    q = s["query"]
    n = s.get("iteration", 0) + 1
    docs = v.all()
    rows = v.rows()
    hits = v.index.search(
        q, 48 if n > 1 or s.get("plan", "").startswith("Compare") else 20
    )
    chosen = {
        k
        for k, d in hits.items()
        if k in rows
        and d >= max(hits.values()) - 0.25
        and (d >= 0.44 or (d >= 0.15 and words(q) & words(rows[k]["text"])))
        and not rows[k]["text"].startswith("Fictional |")
    }
    # Keep exact multi-term matches even when ANN has not yet surfaced a new upload.
    terms = words(q)
    if len(terms) >= 2:
        chosen.update(
            k
            for k, r in rows.items()
            if terms <= words(r["text"]) and not r["text"].startswith("Fictional |")
        )
    ids = {rows[k]["doc"] for k in chosen}
    for k, r in rows.items():
        if any(r["text"].startswith("Approval for " + i + ":") for i in ids):
            chosen.add(k)
    ev = [
        dict(rows[k], score=hits.get(k))
        for k in sorted(chosen, key=lambda x: (-hits.get(x, -1), x))
    ][:24]
    a = advise(
        s,
        "Retrieval",
        "Select passages directly answering the query.",
        [r["text"] for r in ev],
    )
    return dict(docs=docs, evidence=ev, iteration=n, **a)
