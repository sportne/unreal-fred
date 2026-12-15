"""Record human/agent visual verification decisions for photo <-> unit associations (append-only, resumable).

Decisions (one JSON object per line in Saved/phase4c/references/verify/decisions.jsonl):
  verified    the unit is clearly visible and identified: street, camera orientation and footprint/massing agree
              (principal facade unless note says otherwise)
  partial     the unit is identifiable but only a side/corner/upper part is visible, or heavily occluded
  rejected    the geometric/text candidate is not what the photo shows (wrong building, not visible, interior, etc.)
  ambiguous   cannot tell from this photo
  photo_unusable   (unit = '*') not a street-level exterior (detail, interior, event close-up, aerial, mislocated)
The latest decision for a (photo, unit) pair wins.

  python tools/phase4refs/verify.py add --file <batch.json>     list of {photo, unit, decision, note}
  python tools/phase4refs/verify.py show [--photo C123]
"""
import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import refcommon as rc  # noqa: E402

F = rc.REFS / "verify/decisions.jsonl"
OK = {"verified", "partial", "rejected", "ambiguous", "photo_unusable", "mislocated"}
# mislocated (unit '*'): the photo's coordinates are wrong (e.g. a generic district point), so every geometric
# candidate is rejected; explicit per-unit decisions (identified by title + form) still apply.


def load():
    out = {}
    if F.exists():
        for line in F.read_text(encoding="utf-8").splitlines():
            if line.strip():
                r = json.loads(line)
                out[(r["photo"], r["unit"])] = r
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["add", "show"])
    ap.add_argument("--file")
    ap.add_argument("--photo")
    ap.add_argument("--by", default="B1 implementer (visual check of 1280 px thumbnail + mini-map)")
    a = ap.parse_args()
    if a.cmd == "add":
        rows = json.loads(Path(a.file).read_text(encoding="utf-8"))
        inv = {u["id"] for u in rc.read_json(rc.REFS / "inventory/buildings.json")["units"]}
        F.parent.mkdir(parents=True, exist_ok=True)
        with open(F, "a", encoding="utf-8") as f:
            for r in rows:
                assert r["decision"] in OK, r
                assert r["unit"] == "*" or r["unit"] in inv, f"unknown unit {r['unit']}"
                r = dict(r, t=rc.now(), by=r.get("by", a.by))
                f.write(json.dumps(r, ensure_ascii=False) + "\n")
        print(f"added {len(rows)} decisions")
    else:
        for (p, u), r in sorted(load().items()):
            if not a.photo or p == a.photo:
                print(p, u, r["decision"], r.get("note", "")[:90])


if __name__ == "__main__":
    main()
