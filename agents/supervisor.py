from services.llm_service import select


def advise(s, node, prompt, rows):
    if not s["ai"] or not rows:
        return {}
    picks = select(prompt, {"query": s["query"], "rows": rows[:12]})
    return {"selections": {**s.get("selections", {}), node: picks}}


def supervise(s, v):
    plans = [
        "Verify a requirement",
        "Check revisions and authority",
        "Compare conflicting instructions",
    ]
    a = advise(s, "Supervisor", "Choose the single closest query intent.", plans)
    choice = a.get("selections", {}).get("Supervisor", [])
    return {
        "plan": "Scenario" if s.get("scenario") else plans[choice[0] if choice else 0],
        **a,
    }


def route(s):
    if s.get("review"):
        return "Retrieval" if s["review"].get("refresh") else "Report"
    if s["result"]["missing"] and s["iteration"] < 2:
        return "Retrieval"
    return "Human" if s["result"]["review"] else "Report"
