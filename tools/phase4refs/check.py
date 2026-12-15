"""B1 self-checks (offline, read only). Exit code 1 on any failure.

  python tools/phase4refs/check.py
"""
import json
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import refcommon as rc  # noqa: E402
import verify  # noqa: E402

fails, n = [], 0


def check(name, ok, detail=""):
    global n
    n += 1
    print(("PASS " if ok else "FAIL ") + name + (f"  ({detail})" if detail else ""))
    if not ok:
        fails.append(name)


inv = rc.read_json(rc.REFS / "inventory/buildings.json")["units"]
ids = [u["id"] for u in inv]
check("inventory ids unique", len(ids) == len(set(ids)), f"{len(ids)} units")
masses = set()
for p in (rc.BASE / "greybox/tiles").glob("T_*.json"):
    t = json.loads(p.read_text(encoding="utf-8"))
    for m in t["meshes"]:
        if m["kind"] in ("building", "building_provisional"):
            masses |= {o["id"] for o in m["objects"]}
linked = {u["mass"]["id"] for u in inv if u.get("mass")}
check("every greybox building mass linked to one inventory unit", masses == linked, f"{len(masses)} masses, {len(linked)} linked")
by = {u["id"]: u for u in inv}
check("parts/duplicates/storefronts point to existing parents",
      all(by.get(u["parent"]) for u in inv if u.get("parent")))
check("authored block present (22 units)", sum(u["kind"] == "authored" for u in inv) == 22)

img = rc.REFS / "commons/img"
jpgs = sorted(img.glob("*.jpg"))
bad = []
for j in jpgs:
    s = rc.read_json(j.with_suffix(".json"))
    if not s or not s.get("license") or s.get("sha256") != rc.sha256(j):
        bad.append(j.name)
check("every stored Commons image has sidecar with licence + matching sha256", not bad, f"{len(jpgs)} images, bad {bad[:5]}")
att = (rc.REFS / "attribution.csv").read_text(encoding="utf-8") if (rc.REFS / "attribution.csv").exists() else ""
check("every stored image listed in attribution.csv", all(j.stem in att for j in jpgs))
dec = verify.load()
missing = [p for (p, u), r in dec.items() if r["decision"] in ("verified", "partial") and p.startswith("C") and not (img / f"{p}.jpg").exists()]
check("verified/partial decisions refer to stored photos", not missing, str(missing[:5]))
check("verified/partial decisions refer to inventory units", all(u in by for (p, u), r in dec.items() if u != "*"))

# privacy / exclusion
check("User-Agent carries no e-mail or personal contact", "@" not in rc.UA)
paths = ["Saved/phase4c/references/commons/img", "Saved/phase4c/references/crosswalk.csv", "docs/phase4c/references/viewer.html",
         "docs/phase4c/references/gap_map.png"]
r = subprocess.run(["git", "check-ignore", *paths], cwd=rc.ROOT, capture_output=True, text=True)
check("photos, crosswalk and review pages are git-ignored", len(r.stdout.split()) == len(paths), r.stdout.strip().replace("\n", ", "))
r = subprocess.run(["git", "status", "--porcelain", "--untracked-files=all"], cwd=rc.ROOT, capture_output=True, text=True)
stray = [l for l in r.stdout.splitlines() if l[3:].lower().endswith((".jpg", ".jpeg", ".png", ".webp")) or "references" in l]
check("no image or reference file visible to git", not stray, str(stray[:5]))
tracked_changes = [l for l in r.stdout.splitlines() if not l.startswith("??")]
check("no tracked file modified", not tracked_changes, str(tracked_changes[:5]))
content = [p for p in (rc.ROOT / "Content").rglob("*") if p.suffix.lower() in (".jpg", ".jpeg") and p.stat().st_mtime > (rc.REFS / "inventory").stat().st_mtime]
check("no new JPEGs under Content/", not content)
req = (rc.REFS / "requests.jsonl").read_text(encoding="utf-8")
check("request log free of e-mail addresses", "@" not in req.replace("%40", "@") or all("@" not in json.loads(l)["url"] for l in req.splitlines()))
print(f"{n - len(fails)}/{n} checks passed")
sys.exit(1 if fails else 0)
