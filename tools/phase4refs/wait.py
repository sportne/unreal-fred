"""Progress helper: poll the request log for up to --minutes, print request/cache counts, exit early if idle > 3 min."""
import argparse
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import refcommon as rc  # noqa: E402

ap = argparse.ArgumentParser()
ap.add_argument("--minutes", type=float, default=8)
a = ap.parse_args()
log = rc.REFS / "requests.jsonl"
t0 = time.time()
last_n, last_change = -1, time.time()
while time.time() - t0 < a.minutes * 60:
    n = sum(1 for _ in open(log, encoding="utf-8")) if log.exists() else 0
    if n != last_n:
        last_n, last_change = n, time.time()
    elif time.time() - last_change > 180:
        print("idle > 3 min")
        break
    time.sleep(15)
api = len(list((rc.REFS / "commons/api").glob("*.json")))
img = len(list((rc.REFS / "commons/img").glob("*.jpg"))) if (rc.REFS / "commons/img").exists() else 0
print(f"{time.strftime('%H:%M:%S')} requests {last_n}, cached api {api}, images {img}")
