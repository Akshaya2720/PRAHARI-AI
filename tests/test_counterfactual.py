from agents.counterfactual import simulate, classify, compare
from tests.test_contradiction import sample
from copy import deepcopy


def test_scenario():
    d, e = sample()
    e = [dict(r, page=1) for r in e[:3]]
    flags = classify(d, e)
    s = dict(
        docs=d,
        evidence=e,
        authority=flags,
        conflicts=compare(e, flags, d)[1],
        ai=False,
        scenario=dict(id="C26", action="Approved", sync=True),
    )
    original = deepcopy(s)

    class Source:
        def rows(self):
            return {r["key"]: r for r in e}

    out = simulate(s, Source())
    assert "30 days" in out["baseline"]["answer"]
    assert "15 days" in out["delta"]["result"]["answer"]
    assert not out["delta"]["result"]["review"] and s == original
    s["scenario"]["sync"] = False
    assert simulate(s, Source())["delta"]["result"]["review"]


def test_challenge_and_expiry():
    d, e = sample()
    e = [dict(r, page=1) for r in e[:3]]
    flags = classify(d, e)

    class Source:
        def rows(self):
            return {r["key"]: r for r in e}

    for action in ("Expire", "Challenge", "Remove", "Rejected"):
        s = dict(
            docs=d,
            evidence=e,
            authority=flags,
            conflicts=compare(e, flags, d)[1],
            ai=False,
            scenario=dict(id="M24", action=action, key="M24"),
        )
        r = simulate(s, Source())["delta"]["result"]
        assert r["review"] and r["citations"] == []
