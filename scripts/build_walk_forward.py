"""Run the nested walk-forward comparison on local data."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from msba_dsp.models.walk_forward import main

if __name__ == "__main__":
    main()
