import os
from pathlib import Path
from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parent
load_dotenv(ROOT / ".env")
os.environ.update(ANONYMIZED_TELEMETRY="False", HF_HUB_DISABLE_TELEMETRY="1",
                  LANGCHAIN_TRACING_V2="false", LANGSMITH_TRACING="false", HF_HUB_OFFLINE="1")
STORE = ROOT / "storage"
STORE.mkdir(exist_ok=True)
MODEL = os.getenv("PRAHARI_MODEL","qwen2.5:3b")
TIMEOUT = int(os.getenv("PRAHARI_TIMEOUT","90"))
CPU = os.getenv("PRAHARI_CPU") == "1"
