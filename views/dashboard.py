import streamlit as st
import plotly.graph_objects as go
from collections import Counter


def dashboard(cases, flags):
    counts = Counter(flags.values())
    metrics = [
        ("Indexed documents", len(flags)),
        ("Active revisions", counts["Active"]),
        (
            "Open conflicts",
            sum(
                f["unresolved"]
                for s in cases
                if s["pending"]
                for f in s.get("conflicts", [])
            ),
        ),
        ("Pending reviews", sum(s["pending"] for s in cases)),
    ]
    for c, (label, n) in zip(st.columns(4), metrics):
        with c.container(border=True):
            st.metric(label, n)
    left, right = st.columns([1.65, 1])
    with left.container(border=True):
        st.subheader("Recent verification activity")
        if not cases:
            st.caption("Submit a question in Intelligence Query to begin.")
        for s in cases[:6]:
            x, y = st.columns([2, 1])
            x.text(s["query"])
            x.caption(
                s["thread"][:8]
                + "   /   "
                + str(len(s.get("evidence", [])))
                + " passages"
            )
            status = s.get("result", {}).get("status", "Failed")
            y.badge(
                "In review" if s["pending"] else status,
                color="orange"
                if s["pending"]
                else "green"
                if status == "Verified"
                else "red",
            )
        st.divider()
        a, b = st.columns(2)
        a.metric("Completed workflows", sum("report" in s for s in cases))
        b.metric(
            "Unsupported claims",
            sum(len(s.get("result", {}).get("unsupported", [])) for s in cases),
        )
    with right.container(border=True):
        st.subheader("Document status")
        if flags:
            chart = go.Figure(
                go.Pie(
                    labels=list(counts),
                    values=list(counts.values()),
                    hole=0.73,
                    sort=False,
                    marker_colors=[
                        "#506744",
                        "#d49d45",
                        "#9eaf88",
                        "#8f8273",
                        "#b95945",
                        "#6c8581",
                    ],
                    textinfo="none",
                )
            )
            chart.update_layout(
                height=270,
                margin=dict(t=12, b=0, l=0, r=0),
                legend=dict(orientation="h", y=-0.04),
                annotations=[
                    dict(text=str(len(flags)), font_size=32, showarrow=False, y=0.5)
                ],
                paper_bgcolor="rgba(0,0,0,0)",
            )
            st.plotly_chart(chart, theme=None, config={"displayModeBar": False})
            for name, n in counts.items():
                st.caption(f"{name}  ·  {n}")
