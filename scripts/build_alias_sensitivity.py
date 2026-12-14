"""Retest unchanged M2 + location with documented spelling variants pooled."""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from msba_dsp.research.alias_sensitivity import build

if __name__ == "__main__":
    build(ROOT)
