"""Find inventory units by address / place-name substring (for manual linking of title-identified photos).

  python tools/phase4refs/lookup.py "1200 Caroline" "Lewis Store"
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import refcommon as rc  # noqa: E402

inv = rc.read_json(rc.REFS / "inventory/buildings.json")["units"]
for q in sys.argv[1:]:
    ql = q.lower()
    hits = [u for u in inv if any(ql in a.lower() for a in u.get("addresses", []) + u.get("place_names", []) + [u.get("label") or ""])]
    print(f"== {q}: {len(hits)}")
    for u in hits[:12]:
        print(" ", u["id"], u["kind"], u["zone"], u["area_m2"], "target" if u["photo_target"] else "-", u["addresses"][:3], u["place_names"][:2],
              (u.get("frontage") or {}).get("street"))
