from config import STORE, CPU
from functools import lru_cache


@lru_cache
def encoder():
    from sentence_transformers import SentenceTransformer

    try:
        return SentenceTransformer(
            str(STORE / "encoder"), local_files_only=True, device="cpu" if CPU else None
        )
    except RuntimeError:
        return SentenceTransformer(
            str(STORE / "encoder"), local_files_only=True, device="cpu"
        )


def embed(texts):
    model = encoder()
    try:
        return model.encode(texts, batch_size=8, normalize_embeddings=True).tolist()
    except RuntimeError:
        return (
            model.to("cpu")
            .encode(texts, batch_size=4, normalize_embeddings=True)
            .tolist()
        )


class Index:
    def __init__(self, path):
        import chromadb

        self.client = chromadb.PersistentClient(
            str(path), settings=chromadb.Settings(anonymized_telemetry=False)
        )
        self.collection = self.client.get_or_create_collection(
            "passages", embedding_function=None, metadata={"hnsw:space": "cosine"}
        )

    def put(self, rows):
        if rows:
            self.collection.upsert(
                ids=[r["key"] for r in rows],
                embeddings=embed([r["text"] for r in rows]),
            )

    def search(self, q, limit):
        if not self.collection.count():
            return {}
        hit = self.collection.query(
            query_embeddings=embed([q]), n_results=min(limit, self.collection.count())
        )
        return dict(zip(hit["ids"][0], [round(1 - d, 5) for d in hit["distances"][0]]))
