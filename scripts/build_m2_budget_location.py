"""Test budget and location additions on the full tuned M2 model."""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from msba_dsp.research.budget_location import build_m2

if __name__ == "__main__":
    build_m2(ROOT)
