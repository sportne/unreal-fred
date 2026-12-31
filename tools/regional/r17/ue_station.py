"""Run via PythonScript with FRED_BRIDGES=apply or verify. See README.md."""
from pathlib import Path
import sys

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import ue_collision
import ue_bridges

if not __debug__:
    raise RuntimeError("Assertions required")
ue_bridges.main()
ue_collision.main()
