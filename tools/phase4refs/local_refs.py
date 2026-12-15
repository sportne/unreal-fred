"""B1 step 2a: inventory project-local photographs (no search outside this repository).

Scans only known reference folders inside the project (Saved/, docs/reference) for photographs, merges the existing
R01-R64 catalog (Saved/phase3f5/audit/catalog/manifest.json) and the per-folder source notes, and records
path, sha256, size, credit, date, source, rights status and the authored-block units the earlier evidence ties them to.

Renders/screenshots of our own model (Saved/alley, docs/phase*/images, *.png review pages) are excluded: they are
not photographs of the city.

Output: Saved/phase4c/references/local/local_photos.json
  python tools/phase4refs/local_refs.py [--list]
"""
import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import refcommon as rc  # noqa: E402

PHOTO_DIRS = ["docs/reference/photos", "Saved/phase3d-ends", "Saved/phase3f/ref", "Saved/phase3f2/brick", "Saved/phase3f3/corner",
              "Saved/phase3k/evidence", "Saved/phase3k2", "Saved/phase3l/refs", "Saved/research/review"]
EXT = {".jpg", ".jpeg", ".webp", ".png", ".heic"}
SKIP_NAMES = {"home.png", "grade.png", "laser.png", "ovtest.png", "samples.png"}   # our own review renders

# Subject -> authored unit links, from the prior evidence notes (3D ends, 3K, 3K.2, 3L). Only links stated there.
SUBJECT_LINKS = [
    ("town hall", ["B:AUTH:OldTownHall"]), ("museum", ["B:AUTH:OldTownHall"]), ("arcade", ["B:AUTH:OldTownHall"]),
    ("princess anne frontage", ["B:AUTH:OldTownHall"]), ("church", ["B:AUTH:St_Georges"]), ("st. george", ["B:AUTH:St_Georges"]),
    ("alley", ["B:AUTH:Alley_South", "B:AUTH:922_Caroline"]),
]
FILE_LINKS = {   # filename -> units, per Saved/phase3k2/*/evidence.md and Saved/phase3d-ends/*/sources.txt
    "deli24.jpg": ["B:AUTH:William_06", "B:AUTH:William_West"], "galvin2025.jpg": ["B:AUTH:William_West"],
    "shop1.jpg": ["B:AUTH:George_Low"], "shop9.jpg": ["B:AUTH:Caroline_05"], "shop9b.jpg": ["B:AUTH:Caroline_05"],
    "ant0.jpg": ["B:AUTH:Caroline_05"], "project-55.jpeg": ["B:AUTH:St_Georges"], "project-43.jpeg": ["B:AUTH:St_Georges"],
    "grave23a.jpeg": ["B:AUTH:St_Georges"], "grave23b.jpeg": ["B:AUTH:St_Georges"], "church17.jpg": ["B:AUTH:St_Georges"],
    "church22.jpg": ["B:AUTH:St_Georges"], "hall17.jpg": ["B:AUTH:OldTownHall"], "umw-intersection.jpg": ["B:AUTH:OldTownHall"],
    "thumb.jpg": ["B:AUTH:OldTownHall"], "commons.jpg": ["B:AUTH:OldTownHall"], "umw-rear.jpg": ["B:AUTH:OldTownHall"],
    "dhr2014.jpg": ["B:AUTH:OldTownHall"], "activated.jpg": ["B:AUTH:St_Georges", "B:AUTH:OldTownHall"],
}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--list", action="store_true")
    a = ap.parse_args()
    cat = {}
    for r in rc.read_json(rc.ROOT / "Saved/phase3f5/audit/catalog/manifest.json", []):
        cat[(rc.ROOT / r["path"]).resolve()] = r
    notes = {}
    for d in PHOTO_DIRS:
        for p in (rc.ROOT / d).rglob("*"):
            if p.name in ("sources.txt", "evidence.md", "crosswalk.md"):
                notes.setdefault(p.parent.resolve(), []).append(str(p.relative_to(rc.ROOT)).replace("\\", "/"))
    rows, seen = [], {}
    for d in PHOTO_DIRS:
        base = rc.ROOT / d
        if not base.exists():
            continue
        for p in sorted(base.rglob("*")):
            if p.suffix.lower() not in EXT or p.name in SKIP_NAMES or "browser" in p.parts or "playwright" in p.parts:
                continue
            if p.suffix.lower() == ".png" and p.parent.name not in ("refs",):
                continue   # PNGs elsewhere are page renders / screenshots / our renders
            h = rc.sha256(p)
            rel = str(p.relative_to(rc.ROOT)).replace("\\", "/")
            if h in seen:
                seen[h]["copies"].append(rel)
                continue
            c = cat.get(p.resolve(), {})
            subj = (c.get("subject") or "").lower()
            links = list(FILE_LINKS.get(p.name, []))
            for kw, us in SUBJECT_LINKS:
                if kw in subj:
                    links += us
            owner = p.parent.name == "refs" and "phase3l" in rel and p.suffix.lower() == ".png"
            aerial = p.name in ("ortho.jpg", "downtown.jpg", "college.jpg", "central.jpg", "overview.jpg", "overview2500.jpg", "drone2500.jpg")
            row = dict(id=c.get("id") or f"L{len(rows) + 1:03d}", path=rel, sha256=h, bytes=p.stat().st_size, copies=[],
                       credit=c.get("credit"), date=c.get("date"), subject=c.get("subject"), scope=c.get("scope"),
                       notes=notes.get(p.parent.resolve(), []),
                       kind="aerial/overview (not street level)" if aerial else "owner-supplied screenshot (apparently Google street imagery)" if owner else "street/landmark photo",
                       rights="private visual reference only; reuse rights unverified (see notes)" if not owner else
                              "owner-supplied 12-13 Dec 2026; apparently Google imagery; private comparison only, never redistribute",
                       links=sorted(set(links)), link_basis="prior evidence notes (block passes 3D-3L)" if links else None,
                       status="existing_local")
            seen[h] = row
            rows.append(row)
    rc.write_json(rc.REFS / "local/local_photos.json", dict(generated=rc.now(), scope="project folders only: " + ", ".join(PHOTO_DIRS),
                                                            photos=rows))
    street = [r for r in rows if r["kind"].startswith("street")]
    print(f"{len(rows)} unique local images ({sum(len(r['copies']) for r in rows)} duplicate copies); street/landmark {len(street)}, "
          f"owner screenshots {sum(r['kind'].startswith('owner') for r in rows)}, aerial {sum(r['kind'].startswith('aerial') for r in rows)}; "
          f"linked to authored units {sum(bool(r['links']) for r in rows)}; units covered {len({u for r in rows for u in r['links']})}")
    if a.list:
        for r in rows:
            print(r["id"], r["path"], r["kind"][:12], r["links"], (r["credit"] or "")[:40])


if __name__ == "__main__":
    main()
