"""Run once online, before importing the offline application."""

from pathlib import Path
from sentence_transformers import SentenceTransformer

model = SentenceTransformer(
    "sentence-transformers/all-MiniLM-L6-v2", device="cpu", trust_remote_code=False
)
model.save(str(Path(__file__).resolve().parents[1] / "storage" / "encoder"))
