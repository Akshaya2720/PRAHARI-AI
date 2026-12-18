import streamlit as st
from models import Doc
from tools.pdf_parser import parse
from datetime import date


def editor(v, i=None):
    m = v.all().get(i, {})
    f = None
    title = ""
    if not i:
        f = st.file_uploader("PDF, TXT or Markdown · 8 MiB", type=["pdf", "txt", "md"])
        if not f:
            return
        _, title, rows = parse(f.name, f.getvalue(), "preview")
        st.text("\n".join(r["text"] for r in rows[:4]))
    with st.form("metadata" + str(i)):
        a, b, c = st.columns(3)
        uid = a.text_input("Unique ID", i or "", disabled=bool(i))
        title = b.text_input("Title", m.get("title", title or (f.name if f else "")))
        version = c.text_input("Revision", m.get("version", "1"))
        issuer = a.text_input("Issuing authority", m.get("issuer", ""))
        issued = b.date_input(
            "Issue date", date.fromisoformat(m["issued"]) if m.get("issued") else None
        )
        expiry = c.date_input(
            "Expiry date", date.fromisoformat(m["expiry"]) if m.get("expiry") else None
        )
        options = ["Unknown", "Pending", "Approved", "Rejected"]
        approval = a.selectbox(
            "Approval", options, options.index(m.get("approval", "Unknown"))
        )
        old = b.text_input("Supersedes ID", m.get("supersedes", ""))
        if st.form_submit_button(
            "Save metadata" if i else "Index document", type="primary"
        ):
            meta = Doc(
                id=uid,
                title=title,
                version=version,
                issuer=issuer,
                issued=issued,
                expiry=expiry,
                approval=approval,
                supersedes=old,
            )
            v.save(meta, f.name if f else None, f.getvalue() if f else None)
            st.rerun()


def vault(v, docs, flags):
    with st.expander("Index a document", expanded=not docs):
        editor(v)
    a, b = st.columns([2, 1])
    q = a.text_input("Search title or ID")
    status = b.selectbox("Effective status", ["All"] + sorted(set(flags.values())))
    shown = {
        i: dict(m, status=flags[i])
        for i, m in docs.items()
        if q.lower() in (i + m["title"]).lower() and status in ("All", flags[i])
    }
    if shown:
        st.dataframe(
            [{k: x for k, x in m.items() if k != "hash"} for m in shown.values()],
            hide_index=True,
            width="stretch",
        )
        i = st.selectbox("Inspect revision", list(shown))
        st.caption("SHA-256 · " + docs[i]["hash"])
        for r in v.rows().values():
            if r["doc"] == i:
                st.text(f"Page {r['page']}   {r['text']}")
        with st.expander("Edit metadata"):
            editor(v, i)
        if st.checkbox(
            "Remove " + i + " from index and vault. Historical cases retain excerpts."
        ):
            if st.button("Delete document"):
                v.delete(i)
                st.rerun()
