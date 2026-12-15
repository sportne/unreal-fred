"""Read the existing local Overture extracts (read-only) via the cached pyarrow library."""
import sys

from common import REVIEW, ROOT

LIB = ROOT / "Saved/research/review/overturelib"
if str(LIB) not in sys.path:
    sys.path.append(str(LIB))


def table(name, columns=None):
    import pyarrow.parquet as pq
    return pq.read_table(REVIEW / f"{name}.parquet", columns=columns)


if __name__ == "__main__":
    import pyarrow.parquet as pq
    import collections
    for n in ("building", "segment", "building_part"):
        f = pq.ParquetFile(REVIEW / f"{n}.parquet")
        print(n, f.metadata.num_rows, f.schema_arrow.names)
        t = f.read(columns=[c for c in ("bbox", "subtype", "class", "height", "num_floors", "sources") if c in f.schema_arrow.names])
        if "bbox" in t.column_names:
            b = t.column("bbox").to_pylist()
            xs = [v["xmin"] for v in b] + [v["xmax"] for v in b]
            ys = [v["ymin"] for v in b] + [v["ymax"] for v in b]
            print("  bbox", min(xs), min(ys), max(xs), max(ys))
        for c in ("subtype", "class"):
            if c in t.column_names:
                print(" ", c, collections.Counter(t.column(c).to_pylist()).most_common(25))
        if "height" in t.column_names:
            h = t.column("height").to_pylist()
            print("  height present", sum(v is not None for v in h), "of", len(h))
        if "sources" in t.column_names:
            s = collections.Counter(str((x or [{}])[0].get("dataset")) for x in t.column("sources").to_pylist())
            print("  sources", s.most_common(6))
