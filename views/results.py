import streamlit as st


def result(r):
    if r["status"] == "Verified":
        st.success(r["status"])
    elif r["status"] == "Insufficient evidence":
        st.error(r["status"])
    else:
        st.warning(r["status"])
    st.text(r["answer"])
    for m in r["missing"]:
        st.caption(m)


def evidence(s):
    result(s["result"])
    st.caption(
        "Cosine similarity measures retrieval relevance only. All excerpts reflect the run date."
    )
    for r in s["evidence"]:
        i = r["doc"]
        with st.expander(
            f"{i}  /  p. {r['page']}  /  {s['authority'][i]}  /  {r['score'] if r['score'] is not None else 'linked'}"
        ):
            st.text(s["docs"][i]["title"])
            st.text(r["text"])
            st.code(r["key"])
            if r["key"] in s["result"]["citations"]:
                st.badge("Cited")
    conflicts(s)


def conflicts(s):
    lookup = {r["key"]: r for r in s["evidence"]}
    if not s["conflicts"]:
        st.caption("No conflict detected in the retrieved passages.")
    for f in s["conflicts"]:
        with st.container(border=True):
            st.badge(f["kind"], color="red" if f["unresolved"] else "gray")
            st.caption(
                ("Model inference" if f["inferred"] else "Rule match")
                + " · "
                + ("Open" if f["unresolved"] else "Historical")
            )
            for k, t in zip(f["sources"], f["quotes"]):
                r = lookup[k]
                st.text(f"{r['doc']}  ·  p{r['page']}   {t}")


def comparison(s):
    d = s["delta"]
    st.text(s["query"])
    if d.get("warning"):
        st.warning(d["warning"])
        return
    st.caption(
        "Scenario  /  "
        + s["scenario"]["id"]
        + "  ·  "
        + s["scenario"]["action"]
        + ("  ·  register replaced" if s["scenario"].get("sync") else "")
    )
    for col, label, r in zip(
        st.columns(2), ["Original", "Counterfactual"], [s["baseline"], d["result"]]
    ):
        with col.container(border=True):
            st.subheader(label)
            result(r)
            st.caption(
                "Human review " + ("required" if r["review"] else "not required")
            )
    st.subheader("Affected passages")
    for r in s["evidence"]:
        if r["key"] in d["affected"]:
            st.text(r["doc"] + "   /   " + r["text"])
    if not d["affected"]:
        st.info("No retrieved passage was affected.")
    for name in ("added", "removed", "new"):
        with st.expander(
            {
                "added": "Added dependencies",
                "removed": "Removed dependencies",
                "new": "New conflicts",
            }[name]
            + f" · {len(d[name])}"
        ):
            st.json(d[name])
