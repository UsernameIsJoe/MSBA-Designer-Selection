"""Evaluate frozen M2 + location probabilities and identify the next experiment."""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from msba_dsp.research.model_diagnostics import build

if __name__ == "__main__":
    build(ROOT)
