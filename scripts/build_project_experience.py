"""Evaluate prior portfolio scope/scale from collected dated snapshots."""
from pathlib import Path
import sys
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'src'))
from msba_dsp.research.project_experience import build
if __name__=='__main__':build(ROOT)
