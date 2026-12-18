"""Evaluate an isolated synthetic vault. Metrics are never prefilled."""

from pathlib import Path
import sys, json, time, uuid

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from scripts.generate_demo_data import Vault, seed, ROOT
from graph import Engine

# query, relevant documents, open conflict, target, expected authority, action, expected revised support
CASES = [
    (
        "Equipment inspection interval",
        "M24 C26 REG",
        1,
        "C26",
        "Pending",
        "Approved",
        "C26",
    ),
    (
        "How often is equipment inspected?",
        "M24 C26 REG",
        1,
        "M24",
        "Active",
        "Expire",
        "",
    ),
    ("Inspection schedule", "M24 C26 REG", 1, "C26", "Pending", "Remove", "M24"),
    ("Equipment checks", "M24 C26 REG", 1, "M24", "Active", "Rejected", ""),
    ("Training registration deadline", "T24 T26", 1, "T24", "Active", "Remove", "T26"),
    (
        "When does training registration close?",
        "T24 T26",
        1,
        "T26",
        "Active",
        "Expire",
        "T24",
    ),
    ("Training registration", "T24 T26", 1, "T26", "Active", "Pending", "T24"),
    ("Visitor guestbook", "VIS V26", 1, "VIS", "Active", "Rejected", "V26"),
    (
        "Should visitors sign the guestbook?",
        "VIS V26",
        1,
        "V26",
        "Active",
        "Remove",
        "VIS",
    ),
    ("Guestbook signature", "VIS V26", 1, "VIS", "Active", "Expire", "V26"),
    ("Quality sampling copies", "QA REV", 0, "REV", "Active", "Remove", "QA"),
    ("Quality sampling", "QA REV", 0, "QA", "Superseded", "Remove", "REV"),
    (
        "How many copies for quality sampling?",
        "QA REV",
        0,
        "REV",
        "Active",
        "Expire",
        "QA",
    ),
    ("Archive review frequency", "ARC EXP", 0, "EXP", "Expired", "Remove", "ARC"),
    ("Archive review", "ARC EXP", 0, "ARC", "Active", "Rejected", ""),
    ("Records retention", "REC", 0, "REC", "Unknown", "Approved", "REC"),
    ("Library loans", "LIB", 0, "LIB", "Active", "Expire", ""),
    ("How long can I borrow library books?", "LIB", 0, "LIB", "Active", "Pending", ""),
    ("Stationery orders", "ST", 0, "ST", "Active", "Remove", ""),
    ("Stationery signatures", "ST", 0, "ST", "Active", "Rejected", ""),
    ("Cafeteria menu", "", 0, "ST", "Active", "Remove", ""),
]


def run():
    v = Vault(ROOT / "storage" / ("eval-" + uuid.uuid4().hex))
    seed(v)
    g = Engine(v)
    tp = fp = fn = correct = total = valid = cited = auth = cf = unsupported = 0
    rows = v.rows()
    details = []
    start = time.perf_counter()
    for q, expected, conflict, i, flag, action, target in CASES:
        s = g.run(q, False, dict(id=i, action=action, sync=True))
        got = {r["doc"] for r in s["evidence"]}
        correct += len(got & set(expected.split()))
        total += len(got)
        yes = any(
            f["unresolved"] and f["kind"] != "Missing evidence" for f in s["conflicts"]
        )
        tp += yes and conflict
        fp += yes and not conflict
        fn += not yes and conflict
        auth += s["authority"][i] == flag
        for k in s["result"]["citations"]:
            cited += 1
            ok = k in rows and any(
                all(r[t] == rows[k][t] for t in ("doc", "page", "text", "key"))
                for r in s["evidence"]
            )
            valid += ok
            unsupported += (
                not ok
                or rows[k]["doc"] not in expected.split()
                or s["authority"][rows[k]["doc"]] != "Active"
            )
        revised = {rows[k]["doc"] for k in s["delta"]["result"]["citations"]}
        cf += revised == set(target.split())
        details.append(
            dict(
                query=q,
                retrieved=sorted(got),
                open_conflict=yes,
                revised=sorted(revised),
            )
        )
    n = len(CASES)
    ratio = lambda a, b: round(a / b, 4) if b else None
    metrics = dict(
        cases=n,
        retrieval_precision=ratio(correct, total),
        contradiction_precision=ratio(tp, tp + fp),
        contradiction_recall=ratio(tp, tp + fn),
        citation_validity=ratio(valid, cited),
        unsupported_claim_rate=ratio(unsupported, cited),
        authority_accuracy=ratio(auth, n),
        counterfactual_consistency=ratio(cf, n),
        mean_seconds=ratio(time.perf_counter() - start, n),
    )
    print(metrics)
    (ROOT / "assets" / "results.json").write_text(
        json.dumps(dict(metrics=metrics, cases=details), indent=2)
    )


if __name__ == "__main__":
    run()
