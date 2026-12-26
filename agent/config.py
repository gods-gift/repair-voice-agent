"""Settings, read from .env."""
import os
from pathlib import Path

from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parent.parent
load_dotenv(ROOT / ".env")

POSTGRES_URL = os.getenv("POSTGRES_URL", "postgresql://repair:repair@127.0.0.1:5433/repair")
MONGO_URL = os.getenv("MONGO_URL", "mongodb://127.0.0.1:27018")
OLLAMA_MODEL = os.getenv("OLLAMA_MODEL", "qwen2.5:3b")

SLOTS = ["09-11", "11-13", "14-16", "16-18"]
SLOT_WORDS = {"09-11": "9 to 11 am", "11-13": "11 am to 1 pm", "14-16": "2 to 4 pm", "16-18": "4 to 6 pm"}

MAX_DIALS = 2   # no answer or wrong key: try once more, then a human takes over
MAX_TURNS = 4   # follow-up questions before we stop bothering the customer
