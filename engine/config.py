import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

def load():
    return json.loads((ROOT / "config.json").read_text(encoding="utf-8"))
