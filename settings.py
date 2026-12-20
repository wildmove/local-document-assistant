import os
import json
from pathlib import Path

ROOT = Path(os.environ.get("ASSISTANT_DATA","sample"))
CONFIG = json.loads((ROOT / "config.json").read_text(encoding="utf-8-sig"))
