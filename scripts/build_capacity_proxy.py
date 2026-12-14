"""Run capacity proxy tests; staff-dependent variants are retrospective sensitivities."""
import sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'src'))
from msba_dsp.research.capacity_proxy import build
if __name__=='__main__':
    build(ROOT)
