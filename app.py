import streamlit as st
from config import MODEL, ROOT
import pandas as pd
import json, sqlite3
from services.document_service import Vault
from services.llm_service import status
from agents.authority import classify
from graph import Engine
from views.vault import vault, editor
from views.dashboard import dashboard
from views.results import evidence, comparison, conflicts
from tools.dependency_graph import render

st.set_page_config(page_title="PRAHARI AI", layout="wide")
st.markdown(
    """<style>
.block-container {padding:3.2rem 3.8rem 4rem;max-width:1500px}
[data-testid=stSidebar] {min-width:255px;max-width:255px}
[data-testid=stSidebar] [role=radiogroup] label{padding:.39rem .6rem;width:100%;border-radius:5px}
[data-testid=stSidebar] [role=radiogroup] label:has(input:checked){background:#41513e}
[data-testid=stSidebar] [role=radiogroup] label>div:first-child{display:none}
[data-testid=stVerticalBlockBorderWrapper]{background:#fffefa}
h1{letter-spacing:-1.4px;font-size:2.15rem} h3{font-size:1.1rem}
[data-testid=stMetricValue]{font-family:monospace;color:#465839}
</style>""",
    unsafe_allow_html=True,
)


@st.cache_resource
def engine():
    return Engine(Vault())


def main():
    g = engine()
    v = g.v
    docs = v.all()
    flags = classify(docs, list(v.rows().values()))
    cases = g.cases()
    pages = [
        "Command Centre",
        "Document Vault",
        "Intelligence Query",
        "Agent Monitor",
        "Contradiction Analysis",
        "Counterfactual Lab",
        "Evidence Graph",
        "Human Review",
        "Audit Logs",
        "System Settings",
    ]
    with st.sidebar:
        st.markdown("## PRAHARI AI")
        st.caption("Intelligence Verified. Decisions Secured.")
        st.divider()
        page = st.radio("Workspace", pages, label_visibility="collapsed")
        st.divider()
        ready = status()
        st.badge(MODEL + " · " + ready, color="green" if ready == "Ready" else "orange")
        ai = st.toggle("Use local LLM", value=True, key="ai")
        if not ai:
            st.caption("Rules + semantic retrieval only")
    st.caption("PRAHARI   /   RESEARCH WORKSPACE     •     LOCAL ONLY")
    st.title(page)
    st.caption(
        "Independent educational prototype. Use only fictional or public unclassified material. Never upload sensitive or classified documents."
    )
    st.divider()
    p = pages.index(page)

    def run(**kwargs):
        live = st.empty()
        g.observer = lambda name: live.info("Running  /  " + name)
        try:
            g.run(**kwargs)
        finally:
            g.observer = None
        st.rerun()

    if p == 0:
        return dashboard(cases, flags)
    if p == 1:
        return vault(v, docs, flags)
    if p in (2, 5):
        q = st.text_input(
            "Verification question",
            "How often is equipment inspection required?",
            max_chars=400,
        )
        scenario = {}
        if p == 5:
            if not docs:
                st.info("Index a document first.")
                return
            a, b = st.columns(2)
            i = a.selectbox(
                "Document",
                list(docs),
                index=list(docs).index("C26") if "C26" in docs else 0,
            )
            act = b.selectbox(
                "Simulate",
                [
                    "Approved",
                    "Pending",
                    "Rejected",
                    "Unknown",
                    "Expire",
                    "Remove",
                    "Challenge",
                ],
            )
            scenario = dict(id=i, action=act)
            if act == "Challenge":
                rows = {k: r for k, r in v.rows().items() if r["doc"] == i}
                scenario["key"] = st.selectbox(
                    "Unverifiable passage",
                    list(rows),
                    format_func=lambda k: rows[k]["text"][:90],
                )
            elif act not in ("Expire", "Remove"):
                scenario["sync"] = st.checkbox(
                    "Assume an updated register replaces the previous entry"
                )
        if st.button("Run comparison" if p == 5 else "Verify evidence", type="primary"):
            run(q=q, ai=ai, scenario=scenario)
    if p == 8:
        with v.db() as db:
            logs = pd.read_sql("SELECT * FROM events ORDER BY rowid DESC", db)
        st.download_button("Export CSV", logs.to_csv(index=False), "audit.csv")
        st.dataframe(logs, width="stretch", hide_index=True)
        return
    if p == 9:
        st.text("Ollama   127.0.0.1:11434   /   " + ready)
        st.code("ollama pull " + MODEL)
        if st.button("Rebuild local vector index"):
            v.rebuild()
            st.success("Rebuilt")
        path = ROOT / "assets/results.json"
        if path.exists():
            st.subheader("Synthetic benchmark · rules and MiniLM")
            st.json(json.loads(path.read_text())["metrics"])
            st.caption("Bundled run unless regenerated with python scripts/evaluate.py")
        return
    if p == 3:
        st.graphviz_chart(
            "digraph {rankdir=LR;node [shape=box style=rounded];"
            + "".join(
                f'"{e.source}" -> "{e.target}";' for e in g.graph.get_graph().edges
            )
            + "}"
        )
    selected = {
        s["thread"]: s
        for s in cases
        if (p == 3 or "result" in s)
        and (p != 7 or s["pending"])
        and (p != 5 or s.get("delta"))
    }
    if not selected:
        st.info("No matching workflows.")
        return
    s = selected[
        st.selectbox(
            "Case history",
            list(selected),
            format_func=lambda k: k[:8] + "   /   " + selected[k]["query"],
        )
    ]
    st.caption(
        ("Local LLM" if s["ai"] else "Rules only")
        + "   /   "
        + s.get("plan", "Stopped")
        + "   /   "
        + s["thread"]
    )
    if p == 3:
        st.dataframe(s["history"], width="stretch", hide_index=True)
        if s["pending"]:
            st.warning("Human review · Waiting")
        if s["errors"]:
            st.error("Failed  /  " + str(s["errors"]))
        st.caption(
            "Model selections are zero-based row indices. See Audit Logs for failures."
        )
        st.json(s.get("selections", {}))
        with v.db() as db:
            events = pd.read_sql(
                "SELECT agent,event,time,result FROM events WHERE thread=? ORDER BY rowid DESC",
                db,
                params=[s["thread"]],
            )
        st.dataframe(events, hide_index=True, width="stretch")
    elif p == 4:
        conflicts(s)
    elif p == 5:
        comparison(s)
    elif p == 6:
        st.caption(
            "Blue documents · teal claims · lilac approvals · olive conclusion · coral conflicts · amber gaps. Dashed edges indicate model inference. Green adds and red removes dependencies."
        )
        st.components.v1.html(render(s), height=810, scrolling=True)
    else:
        evidence(s)
        if s.get("review"):
            st.text(s["review"]["decision"] + " · " + s["review"]["note"])
        if p == 7:
            with st.expander("Supply additional evidence"):
                editor(v)
            decision = st.radio(
                "Record disposition",
                ["Unresolved", "Resolve", "Dismiss"],
                horizontal=True,
            )
            note = st.text_area("Justification", max_chars=600)
            if st.button(
                "Resume and recheck", type="primary", disabled=not note.strip()
            ):
                run(thread=s["thread"], review=dict(decision=decision, note=note))


try:
    main()
except sqlite3.OperationalError:
    st.error(
        "Database unavailable. Close competing writers, check disk space and retry."
    )
except (ValueError, RuntimeError) as exc:
    st.text(str(exc))
except Exception as exc:
    st.error(
        type(exc).__name__
        + " · Check storage, run scripts/prepare.py, rebuild the index and retry. Inspect Audit Logs."
    )
