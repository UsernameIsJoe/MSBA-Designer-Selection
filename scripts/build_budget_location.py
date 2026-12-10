"""Rebuild budget/location features and nested walk-forward tests from saved data."""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from msba_dsp.research.budget_location import build

if __name__ == "__main__":
    build(ROOT)
