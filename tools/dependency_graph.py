import networkx as nx
from pyvis.network import Network


def render(s):
    g = nx.DiGraph()
    d = s.get("delta", {})
    ev = {r["key"]: r for r in s["evidence"]}
    for e in s["dependencies"] + d.get("added", []):
        a, b, rel = e
        inferred = (
            b.startswith("Conflict ")
            and int(b.split()[1]) < len(s["conflicts"])
            and s["conflicts"][int(b.split()[1])]["inferred"]
        )
        color = (
            "#b34738"
            if e in d.get("removed", [])
            else "#448438"
            if e in d.get("added", [])
            else "#888f83"
        )
        g.add_edge(a, b, label=rel, color=color, dashes=inferred)
    net = Network(
        height="550px",
        width="100%",
        directed=True,
        cdn_resources="in_line",
        bgcolor="#f7f6ef",
    )
    for k in g:
        if k in ev:
            r = ev[k]
            label = f"{r['doc']} · p{r['page']} · #{k.split(':')[-1]}"
            color = "#96b8aa"
        else:
            label = k
            color = (
                "#dc8f7e"
                if k.startswith("Conflict ")
                else "#efcb87"
                if k.startswith("Missing ")
                else "#b8b4cf"
                if k.startswith("approval:")
                else "#91a66a"
                if k == "Conclusion"
                else "#bfd1da"
            )
        net.add_node(
            k,
            label=label,
            color=color,
            borderWidth=6 if k in d.get("affected", []) else 1,
        )
    for a, b, m in g.edges(data=True):
        net.add_edge(a, b, **m)
    net.repulsion(node_distance=195)
    html = net.generate_html()
    import re

    html = re.sub(
        r"<link[^>]*>|<script[^>]+src=[^>]+>\s*</script>", "", html, flags=re.I
    )
    import json

    details = {}
    for k in g:
        r = ev.get(k, {})
        i = r.get("doc", k.removeprefix("approval:"))
        m = s["docs"].get(i, {})
        details[k] = dict(
            source=m.get("title", k),
            page=r.get("page"),
            passage=r.get("text"),
            approval=m.get("approval"),
            status=s["authority"].get(i),
            scenario=d.get("authority", {}).get(i),
            related=[ev.get(j, {}).get("text", j) for j in nx.all_neighbors(g, k)],
        )
    payload = json.dumps(details).replace("<", r"\u003c")
    inspector = (
        """<pre style="white-space:pre-wrap" id="detail">Select a node for evidence</pre>
    <script>const detailMap="""
        + payload
        + """;
    network.on("click", e=>document.getElementById("detail").textContent =
      JSON.stringify(detailMap[e.nodes[0]] || {},null,2));</script>"""
    )
    return html.replace("</body>", inspector + "</body>")
