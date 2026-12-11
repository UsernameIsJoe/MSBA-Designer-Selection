"""Run the predeclared small listwise MLP test on local audited features."""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from msba_dsp.research.mlp_benchmark import build

if __name__ == "__main__":
    build(ROOT)
