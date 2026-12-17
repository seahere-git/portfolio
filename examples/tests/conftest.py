import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
for name in ("data-pipeline", "rag", "ai-workflow"):
    sys.path.insert(0, str(ROOT / name))
