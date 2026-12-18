from graph import Engine
from scripts.generate_demo_data import seed, Vault, Doc


def test_review(tmp_path):
    v = Vault(tmp_path)
    seed(v)
    g = Engine(v)
    s = g.run(
        "Equipment inspection interval",
        False,
        dict(id="C26", action="Approved", sync=True),
    )
    assert s["pending"] and "15 days" in s["delta"]["result"]["answer"]
    g.conn.close()
    g = Engine(v)
    closed = g.run(
        thread=s["thread"], review=dict(note="Keep open issue", decision="Dismiss")
    )
    assert not closed["pending"] and closed["report"]["status"] != "Verified"
    s = g.run("Umbrella allocation", False)
    assert s["pending"] and s["iteration"] == 2
    v.save(
        Doc(
            id="U",
            version="1",
            title="Loans",
            issuer="Banyan",
            issued="2025-01-01",
            approval="Approved",
        ),
        "u.txt",
        b"Umbrella allocation requires 2 tokens.",
    )
    s = g.run(thread=s["thread"], review=dict(note="Added U", decision="Resolve"))
    assert s["report"]["status"] == "Verified"
    assert len(s["history"]) < 28


def test_live_ollama():
    import os, pytest

    if os.getenv("PRAHARI_LIVE") != "1":
        pytest.skip("Set PRAHARI_LIVE=1 to require Ollama")
    from services.llm_service import select

    assert select(
        "Select the row about inspection.",
        {"rows": ["Tea.", "Inspection every 10 days."]},
    ) == [1]
    assert select(
        "Select the row about inspection.",
        {"rows": ["Inspection every 10 days.", "Tea."]},
    ) == [0]
