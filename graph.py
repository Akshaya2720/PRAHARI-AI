import json, sqlite3, time, uuid
from datetime import datetime, timezone
from langgraph.graph import StateGraph, START, END
from langgraph.checkpoint.sqlite import SqliteSaver
from langgraph.types import interrupt, Command
from state import State
from agents.supervisor import supervise, route
from agents.retrieval import retrieve
from agents.authority import authority
from agents.contradiction import detect
from agents.counterfactual import simulate
from agents.verifier import verifier


def human(s, v):
    answer = interrupt({"issue": s["result"], "thread": s["thread"]})
    if not answer["note"].strip():
        raise ValueError("Review justification required")
    return {"review": dict(answer, refresh=True)}


def report(s, v):
    return {"report": s["result"]}


NODES = {
    "Supervisor": supervise,
    "Retrieval": retrieve,
    "Authority": authority,
    "Contradiction": detect,
    "Counterfactual": simulate,
    "Verifier": verifier,
    "Human": human,
    "Report": report,
}
TOOLS = [
    "Intent",
    "Chroma + MiniLM",
    "Revision rules",
    "Passage comparison",
    "Replay",
    "SQLite citations",
    "Interrupt",
    "Report",
]


class Engine:
    def __init__(self, v):
        self.v = v
        self.observer = None
        self.conn = sqlite3.connect(
            v.path / "threads.db", check_same_thread=False, timeout=10
        )
        g = StateGraph(State)
        for i, (name, fn) in enumerate(NODES.items()):
            g.add_node(name, self.wrap(name, fn, i))
        names = list(NODES)
        for a, b in zip([START] + names[:5], names[:6]):
            g.add_edge(a, b)
        g.add_conditional_edges("Verifier", route, ["Retrieval", "Human", "Report"])
        g.add_edge("Human", "Verifier")
        g.add_edge("Report", END)
        self.graph = g.compile(checkpointer=SqliteSaver(self.conn))

    def log(self, s, name, event, result):
        refs = sorted({r["doc"] for r in s.get("evidence", [])})
        with self.v.db() as db:
            db.execute(
                "INSERT INTO events VALUES(?,?,?,?,?,?)",
                (
                    datetime.now(timezone.utc).isoformat(),
                    s["thread"],
                    name,
                    event,
                    ",".join(refs),
                    result,
                ),
            )

    def wrap(self, name, fn, i):
        def node(s):
            start = time.perf_counter()
            if self.observer:
                self.observer(name)
            self.log(s, name, "Running", "")
            try:
                changes = fn(s, self.v)
            except Exception as exc:
                from langgraph.errors import GraphInterrupt

                if isinstance(exc, GraphInterrupt):
                    raise
                self.log(s, name, "Failed", type(exc).__name__)
                raise
            if name == "Retrieval" and s.get("review"):
                changes["review"] = dict(s["review"], refresh=False)
            updated = {**s, **changes}
            dest = (
                route(updated)
                if name == "Verifier"
                else "Verifier"
                if name == "Human"
                else "End"
                if name == "Report"
                else list(NODES)[i + 1]
            )
            summary = {
                k: len(val) if isinstance(val, (dict, list)) else str(val)[:60]
                for k, val in changes.items()
            }
            if "result" in changes:
                summary["status"] = changes["result"]["status"]
            if name == "Human":
                summary["decision"] = updated["review"]["decision"]
            trace = dict(
                agent=name,
                status="Completed",
                seconds=round(time.perf_counter() - start, 3),
                input=f"{len(s.get('evidence', []))} passages · pass {s.get('iteration', 0)}",
                output=json.dumps(summary),
                tool=TOOLS[i] + (" + Qwen" if "selections" in changes else ""),
                next=dest,
            )
            self.log(updated, name, "Completed", trace["output"])
            return dict(changes, history=s.get("history", []) + [trace])

        return node

    def cases(self):
        with self.v.db() as db:
            return [
                json.loads(r[0])
                for r in db.execute("SELECT state FROM cases ORDER BY rowid DESC")
            ]

    def run(self, q="", ai=True, scenario=None, thread=None, review=None):
        with self.v.lock:
            tid = thread or uuid.uuid4().hex
            cfg = {"configurable": {"thread_id": tid}, "recursion_limit": 28}
            if thread:
                if not self.graph.get_state(cfg).next:
                    raise ValueError("Case already closed")
                if (
                    review["decision"] not in ("Resolve", "Dismiss", "Unresolved")
                    or not review["note"].strip()
                ):
                    raise ValueError("Record a decision and reason")
                inp = Command(resume=review)
            else:
                if not q.strip() or len(q) > 400:
                    raise ValueError("Enter a question up to 400 characters")
                inp = dict(
                    query=q,
                    thread=tid,
                    ai=ai,
                    scenario=scenario or {},
                    history=[],
                    iteration=0,
                    errors=[],
                )
            try:
                self.graph.invoke(inp, cfg)
                checkpoint = self.graph.get_state(cfg)
                state = dict(checkpoint.values, pending=bool(checkpoint.next))
                if checkpoint.next:
                    self.log(state, "Human", "Waiting", "Review required")
            except Exception as e:
                state = dict(
                    self.graph.get_state(cfg).values,
                    pending=False,
                    errors=[type(e).__name__],
                )
                self.log({"thread": tid}, "Graph", "Failed", type(e).__name__)
                if not thread:
                    self.store(tid, state)
                raise
            self.store(tid, state)
            return state

    def store(self, tid, state):
        with self.v.db() as db:
            db.execute(
                "INSERT OR REPLACE INTO cases VALUES(?,?)", (tid, json.dumps(state))
            )
