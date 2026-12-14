"""Run corrected-data model ablations, then check whether to proceed to errors."""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from msba_dsp.research.contribution_audit import build

if __name__ == "__main__":
    build(ROOT)
