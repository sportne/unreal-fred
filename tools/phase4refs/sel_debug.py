"""Diagnostics: which titles the selector's type filter excludes, and why."""
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import refcommon as rc  # noqa: E402
import select_refs as s  # noqa: E402

md = rc.read_json(rc.REFS / "commons/meta.json")
c = Counter()
for t, m in md.items():
    mt = s.EXCLUDE_TITLE.search(t)
    if mt:
        c[mt.group(0).lower()] += 1
    elif not (m.get("mime") or "").startswith("image/"):
        c["mime:" + str(m.get("mime"))] += 1
print(c.most_common(30))
sel = rc.read_json(rc.REFS / "commons/selection.json")["selected"]
byt = {x["title"]: x for x in sel}
for t in sys.argv[1:]:
    if t.startswith("artist_of:"):
        tt = next(k for k in md if t[10:] in k)
        art = md[tt]["artist"]
        rows = [(k, byt[k]["photo_id"]) for k, v in md.items() if v.get("artist") == art and k in byt]
        print("artist:", art[:60], "selected:", len(rows))
        for k, pid in rows:
            print("  ", pid, k[5:90])
        continue
    tt = next((k for k in md if t in k), None)
    print(tt, md.get(tt, {}).get("mime"), s.EXCLUDE_TITLE.search(tt or ""))
