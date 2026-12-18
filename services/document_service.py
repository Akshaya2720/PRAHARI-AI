from config import STORE
from models import Doc
from tools.pdf_parser import parse
from tools.vector_store import Index
import sqlite3, json, threading
from contextlib import contextmanager


class Vault:
    def __init__(self, path=STORE):
        self.path = path
        path.mkdir(exist_ok=True, parents=True)
        self.lock = threading.RLock()
        with self.db() as db:
            db.executescript("""
            CREATE TABLE IF NOT EXISTS docs(id TEXT PRIMARY KEY,hash TEXT UNIQUE,meta TEXT,rows TEXT);
            CREATE TABLE IF NOT EXISTS events(time TEXT,thread TEXT,agent TEXT,event TEXT,docs TEXT,result TEXT);
            CREATE TABLE IF NOT EXISTS cases(thread TEXT PRIMARY KEY,state TEXT);
            """)
        self.index = Index(path / "vectors")

    @contextmanager
    def db(self):
        db = sqlite3.connect(self.path / "vault.db", timeout=10)
        try:
            with db:
                yield db
        finally:
            db.close()

    def all(self):
        with self.db() as db:
            return {
                i: dict(json.loads(m), hash=h)
                for i, h, m in db.execute("SELECT id,hash,meta FROM docs")
            }

    def rows(self):
        with self.db() as db:
            return {
                r["key"]: r
                for (rows,) in db.execute("SELECT rows FROM docs")
                for r in json.loads(rows)
            }

    def save(self, m: Doc, name=None, body=None):
        with self.lock, self.db() as db:
            if name is None:
                if not db.execute(
                    "UPDATE docs SET meta=? WHERE id=?", (m.model_dump_json(), m.id)
                ).rowcount:
                    raise ValueError("Missing document")
                return
            digest, title, rows = parse(name, body, m.id)
            try:
                db.execute(
                    "INSERT INTO docs VALUES(?,?,?,?)",
                    (m.id, digest, m.model_dump_json(), json.dumps(rows)),
                )
            except sqlite3.IntegrityError as e:
                raise ValueError(
                    "Duplicate SHA-256 or ID. Assign a unique ID per revision."
                ) from e
            self.index.put(rows)

    def delete(self, i):
        with self.lock, self.db() as db:
            keys = [k for k, r in self.rows().items() if r["doc"] == i]
            db.execute("DELETE FROM docs WHERE id=?", (i,))
            if keys:
                self.index.collection.delete(ids=keys)

    def rebuild(self):
        with self.lock:
            keys = self.index.collection.get(include=[])["ids"]
            if keys:
                self.index.collection.delete(ids=keys)
            rows = list(self.rows().values())
            for i in range(0, len(rows), 100):
                self.index.put(rows[i : i + 100])
