"""Diagnostics: print schemas of the local Overture extracts used by inventory.py (read only)."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import refcommon  # noqa: E402,F401  (sets sys.path)

sys.path.append(str(refcommon.ROOT / "Saved/research/review/overturelib"))
import pyarrow.parquet as pq  # noqa: E402

R = refcommon.ROOT / "Saved/research/review"
for n in ("building", "address", "place", "building_part"):
    f = pq.ParquetFile(R / f"{n}.parquet")
    print(n, f.metadata.num_rows, f.schema_arrow.names)
for n, cols in (("address", None), ("building", ["id", "names", "class", "subtype", "sources", "geometry"])):
    for r in pq.read_table(R / f"{n}.parquet", columns=cols).slice(0, 2).to_pylist():
        print(n, {k: (v if k != "geometry" else str(v)[:40]) for k, v in r.items()})
