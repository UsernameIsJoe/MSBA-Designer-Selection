"""Test four proposed history additions and finalist timing against M2 + location."""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from msba_dsp.research.finalist_patterns import build

if __name__ == "__main__":
    build(ROOT)
