"""Diagnostics: area and kind statistics of the B1 building inventory."""
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import refcommon as rc  # noqa: E402

inv = rc.read_json(rc.REFS / "inventory/buildings.json")["units"]
by = {u["id"]: u for u in inv}
for kind in ("part", "building", "storefront", "duplicate"):
    a = sorted(u["area_m2"] for u in inv if u["kind"] == kind and u["zone"] == "play")
    if a:
        print(kind, len(a), "area p10/p50/p90", a[len(a) // 10], a[len(a) // 2], a[9 * len(a) // 10])
parts = [u for u in inv if u["kind"] == "part" and u["zone"] == "play"]
print("part parent kinds", Counter(by[u["parent"]]["kind"] for u in parts))
print("buildings w/ address", sum(1 for u in inv if u["photo_target"] and u["addresses"]), "of", sum(1 for u in inv if u["photo_target"]))
print("play targets w/ address", sum(1 for u in inv if u["photo_target"] and u["addresses"] and u["zone"] == "play"))
for u in [u for u in inv if u["kind"] == "storefront"][:5]:
    print(u["id"], u["addresses"], u["place_names"], u["frontage"]["street"] if u["frontage"] else None)
for u in [u for u in inv if u["kind"] == "authored"]:
    print(u["id"], u["area_m2"], u["addresses"][:4], u["frontage"]["street"] if u["frontage"] else None)
