"""Phase 4C offline pipeline: single entry point (see tools/phase4c/PIPELINE.md).

python tools/phase4c/pipeline.py list                       stages, dependencies, inputs and outputs
python tools/phase4c/pipeline.py env [--check]              interpreter + package versions vs requirements.txt
python tools/phase4c/pipeline.py lock [--write]             hash pinned inputs (full list -> Saved/phase4c/cache/inputs.lock.json,
                                                            per-group summary -> tools/phase4c/inputs.lock.json)
python tools/phase4c/pipeline.py verify                     pinned inputs vs tools/phase4c/inputs.lock.json
python tools/phase4c/pipeline.py status [--out NAME]
python tools/phase4c/pipeline.py build  [--out NAME] [--stages a,b | --target world|docs|all] [--force] [--dry-run]
python tools/phase4c/pipeline.py tiles KEY[,KEY] --out NAME  rebuild tiles inside a full isolated build
python tools/phase4c/pipeline.py compare [A] B [--name N]   A defaults to the baseline (Saved/phase4c)

--out NAME is an isolated build root Saved/phase4c/builds/NAME (offline, pinned inputs, docs under <root>/docs).
Without --out the accepted baseline Saved/phase4c is used; building there additionally needs --baseline.
"""
import argparse
import fnmatch
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
BASE = ROOT / "Saved/phase4c"
BUILDS = BASE / "builds"
CACHE = BASE / "cache"
LOCK_SUMMARY = HERE / "inputs.lock.json"
LOCK_FULL = CACHE / "inputs.lock.json"
REQS = HERE / "requirements.txt"

# ---------------------------------------------------------------- pinned inputs (relative to ROOT)
INPUTS = {
    "raw_vgin_rcl": ["Saved/phase4c/raw/vgin_rcl/*"],
    "raw_vgin_bldg": ["Saved/phase4c/raw/vgin_bldg_outside/*"],
    "raw_narn_rail": ["Saved/phase4c/raw/narn_rail/*"],
    "raw_nbi": ["Saved/phase4c/raw/nbi/*"],
    "raw_nhd": ["Saved/phase4c/raw/nhd/*", "Saved/phase4c/raw/nhd_*/*"],
    "raw_dem": ["Saved/phase4c/raw/dem/*"],
    "raw_ept": ["Saved/phase4c/raw/ept/**/*"],
    "ept_samples": ["Saved/phase4c/work/ept_d*.npy", "Saved/phase4c/work/ept_d*.json"],
    "vgin_city_roofs": ["Saved/research/review/roofs_*.json"],
    "vgin_city_limit": ["Saved/research/review/city_0.json"],
    "overture": ["Saved/research/review/building.parquet", "Saved/research/review/segment.parquet"],
    "pilot_lidar": ["Saved/research/lidar/returns.npy", "Saved/research/lidar/noaa_uvz.npy"],
    "pilot_ept_cache": ["Saved/research/lidar/ept.json", "Saved/research/lidar/ept-hierarchy/*", "Saved/research/lidar/ept-data/*"],
    "wesm": ["Saved/research/lidar/VA_NorthernVA_*_B22.*"],
    "authored": ["Art/MarketSquare-2B.json", "Saved/phase3m4/site/site.json",
                 "data/market-square.geojson", "data/footprints.geojson"],
    "source_log": ["Saved/phase4c/sources.jsonl"],
}
# acquisition only (network; never run by `build`): how each group is (re)created. Dates come from sources.jsonl.
RECOVER = {
    "raw_vgin_rcl": "python tools/phase4c/retrieve.py vgin_rcl",
    "raw_vgin_bldg": "python tools/phase4c/retrieve.py vgin_bldg",
    "raw_narn_rail": "python tools/phase4c/retrieve.py narn_rail",
    "raw_nbi": "python tools/phase4c/retrieve.py nbi",
    "raw_nhd": "python tools/phase4c/retrieve.py nhd",
    "raw_dem": "python tools/phase4c/retrieve.py dem dem_core",
    "raw_ept": "python tools/phase4c/ept.py fetch ... (the four ept_samples commands download the nodes they need)",
    "ept_samples": "python tools/phase4c/ept.py fetch 8,7 250 ; ept.py fetch 9,0 250 play ; ept.py fetch 0,9 250 play ; "
                   "ept.py fetch 10,10 250 i95  (regions read the baseline boundary: re-sampling changes them; re-lock)",
    "vgin_city_roofs": "python tools/phase2a/footprints.py (live service; compare before replacing)",
    "vgin_city_limit": "no recorded script (VGIN city boundary page from the Phase 2A review cache); restore from backup",
    "overture": "no recorded script (Overture Maps extract from the Phase 2A review cache); restore from backup",
    "pilot_lidar": "python tools/phase2a/lidar.py (returns.npy); python tools/phase2b/noaa_check.py (noaa_uvz.npy)",
    "pilot_ept_cache": "python tools/phase2a/lidar.py",
    "wesm": "no recorded script (USGS WESM work-unit shapefiles from the Phase 2A review cache); restore from backup",
    "authored": "tracked in Git (Art/, data/) and Saved/phase3m4 via tools/phase3m/run.py",
    "source_log": "append-only register written by common.fetch; restore from backup",
}
WORLD_IN = ["raw_vgin_rcl", "raw_vgin_bldg", "raw_narn_rail", "raw_nbi", "raw_nhd", "raw_dem", "ept_samples",
            "vgin_city_roofs", "overture", "authored"]
LIB = ["common.py", "layers.py", "dem.py", "grid.py", "bridges.py", "overture.py", "ept.py", "protect.py", "render.py"]

# ---------------------------------------------------------------- stages (outputs relative to the build root)
STAGES = {
    "boundary": dict(script="boundary.py", deps=[], inputs=WORLD_IN, group="world",
                     outputs=["boundary/boundary_local.geojson", "boundary/boundary_wgs84.geojson",
                              "boundary/exits.json", "boundary/boundary_report.json"]),
    "scenery": dict(script="scenery.py", deps=["boundary"], inputs=["raw_dem"], group="world",
                    outputs=["boundary/scenery_local.geojson", "boundary/scenery.json", "work/visible10.npy"]),
    "coordinates": dict(script="coordinates.py", deps=["boundary"], inputs=WORLD_IN, group="world",
                        outputs=["coordinates/coordinates.json", "coordinates/points.csv"]),
    "protect": dict(script="protect.py", deps=[], inputs=WORLD_IN + ["@git_protected"], group="world",
                    outputs=["protect/hashes.json", "protect/ownership_local.geojson", "protect/seam.json",
                             "protect/feature_map.json", "protect/inventory.json"]),
    "coverage": dict(script="coverage.py", deps=["boundary", "scenery"], group="world",
                     inputs=WORLD_IN + ["vgin_city_limit", "pilot_lidar", "wesm"],
                     outputs=["coverage/grid.json", "coverage/coverage.json"]),
    "greybox": dict(script="greybox.py", deps=["boundary", "scenery", "protect"], inputs=WORLD_IN + ["@overrides"],
                    group="world", staged="greybox",
                    outputs=["greybox/manifest.json", "greybox/report.json", "greybox/diagnostics.json",
                             "greybox/world_map_actor_plan.json", "greybox/tiles/*.json"]),
    "alignment": dict(script="alignment.py", deps=["boundary", "scenery", "greybox"], inputs=WORLD_IN, group="world",
                      outputs=["alignment/alignment.json"]),
    "provenance": dict(script="provenance.py", deps=[], inputs=["source_log"], group="docs",
                       outputs=["sources_summary.json", "@docs/review/sources.md"]),
    "preview": dict(script="preview.py", deps=["greybox"], inputs=["authored"], group="docs",
                    outputs=["preview/views.json", "@docs/review/greybox_*.png"]),
    "viewer": dict(script="viewer.py", deps=["greybox"], inputs=["authored", "raw_dem"], group="docs",
                   outputs=["@docs/review/greybox_viewer.html", "@docs/review/greybox_data.js"]),
    "overview": dict(script="overview.py", deps=["boundary", "scenery", "coordinates", "protect", "coverage", "greybox"],
                     inputs=["raw_dem"], group="docs", outputs=["@docs/review/overview.html", "@docs/review/overview.png"]),
    "test": dict(script="test_pipeline.py", deps=["boundary", "scenery", "coordinates", "protect", "coverage", "greybox"],
                 inputs=WORLD_IN, group="test", outputs=["tests/report.json"]),
    "check": dict(script="test_pipeline.py", args=["--quick"], deps=["boundary", "scenery", "coordinates", "protect", "coverage", "greybox"],
                  inputs=WORLD_IN, group="test", outputs=["tests/report_quick.json"]),   # world checks without the subset rebuilds
}
TARGETS = {"world": [s for s, v in STAGES.items() if v["group"] == "world"],
           "docs": [s for s, v in STAGES.items() if v["group"] == "docs"]}
TARGETS["all"] = TARGETS["world"] + TARGETS["docs"] + ["test"]
TARGETS["check"] = TARGETS["world"] + ["check"]


# ---------------------------------------------------------------- hashing with a (size, mtime) cache
def _sha(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


class Hasher:
    def __init__(self):
        self.path = CACHE / "hashcache.json"
        self.db = json.loads(self.path.read_text()) if self.path.exists() else {}
        self.dirty = False

    def __call__(self, p):
        p = Path(p)
        st = p.stat()
        key = str(p.resolve())
        hit = self.db.get(key)
        if hit and hit[0] == st.st_size and hit[1] == st.st_mtime_ns:
            return hit[2]
        h = _sha(p)
        self.db[key] = [st.st_size, st.st_mtime_ns, h]
        self.dirty = True
        return h

    def save(self):
        if self.dirty:
            self.path.parent.mkdir(parents=True, exist_ok=True)
            tmp = self.path.with_suffix(f".{os.getpid()}.tmp")   # concurrent runs never share a temp file
            tmp.write_text(json.dumps(self.db, separators=(",", ":")))
            os.replace(tmp, self.path)
            self.dirty = False


HASH = Hasher()


def rel(p):
    return Path(p).resolve().relative_to(ROOT).as_posix()


def expand(patterns, base=ROOT):
    files = set()
    for pat in patterns:
        files.update(p for p in base.glob(pat) if p.is_file() and not p.name.endswith((".part", ".tmp")))
    return sorted(files)


def group_files(name):
    return expand(INPUTS[name])


def digest_lines(lines):
    return hashlib.sha256("\n".join(lines).encode()).hexdigest()


_GROUP = {}   # per-process memo; inputs are pinned while a build runs


def group_digest(name):
    if name not in _GROUP:
        _GROUP[name] = digest_lines(f"{rel(p)} {HASH(p)}" for p in group_files(name))
    return _GROUP[name]


def git(*args):
    r = subprocess.run(["git", *args], cwd=ROOT, capture_output=True, text=True, timeout=300)
    return r.stdout


def special_digest(name, root):
    if name == "@git_protected":
        # protect.py hashes every tracked file under these prefixes and records HEAD: index blobs + worktree status
        pre = ("Content/", "Art/", "Config/", "data/", "tools/phase3m/", "tools/unreal/", "Fredericksburg.uproject")
        idx = [l for l in git("ls-files", "-s").splitlines() if l.split("\t", 1)[-1].startswith(pre)]
        st = git("status", "--porcelain", "--untracked-files=no", "--", *[p.rstrip("/") for p in pre])
        extra = [f"{x} {HASH(ROOT / x)}" for x in ("Saved/phase3m4/site/manifest.json", "Saved/phase3m4/site/site.json",
                                                    "Saved/phase3m4/site/probes.json", "Saved/phase3m4/site/report.json",
                                                    "Saved/phase2b/context.json") if (ROOT / x).exists()]
        return digest_lines([git("rev-parse", "HEAD").strip(), st, *idx, *extra])
    if name == "@overrides":
        p = root / "greybox_overrides.json"
        return HASH(p) if p.exists() else "none"
    raise KeyError(name)


# ---------------------------------------------------------------- build roots and stamps
def build_root(name):
    if not name:
        return BASE
    if name in (".", "..") or not re.fullmatch(r"[A-Za-z0-9_.-]+", name):
        raise SystemExit("--out takes a plain name; builds live in Saved/phase4c/builds/<name>")
    return BUILDS / name


def workspace_start():
    """Fingerprint pre-existing coordination edits, B1 sources and C1 assets."""
    status = subprocess.run(["git", "status", "--porcelain", "--untracked-files=all"], cwd=ROOT,
                            check=True, capture_output=True, text=True, timeout=300).stdout.splitlines()
    paths = [s for s in status if s in (" M AGENTS.md", " M BLOCK_WORKFLOW.md", " M README.md", "?? PHASE_4C.md")
             or re.fullmatch(r"\?\? tools/phase4refs/\w+\.py", s)
             or s.startswith("?? ") and PILOT.fullmatch(s[3:])]
    return {s: _sha(ROOT / s[3:]) for s in paths}


def workspace_changes(root):
    p = root / ".pipeline/workspace_start.json"
    start = json.loads(p.read_text()) if p.exists() else {}
    now = workspace_start()
    changes = [s for s in sorted(set(now) | set(start)) if now.get(s) != start.get(s)]
    status = git("status", "--porcelain", "--untracked-files=all").splitlines()
    changes += [s for s in status if s not in now and not (s.startswith("?? ") and COMMIT.fullmatch(s[3:]))]
    return changes


def out_files(root, stage):
    pats = STAGES[stage]["outputs"]
    docs = root / "docs" if root != BASE else ROOT / "docs/phase4c"
    files = []
    for pat in pats:
        if pat.startswith("@docs/"):
            files += expand([pat[6:]], docs)
        else:
            files += expand([pat], root)
    return files


def fingerprint_parts(stage, root, stamps):
    s = STAGES[stage]
    parts = [f"stage {stage}", f"script {HASH(HERE / s['script'])}" + (f" args {' '.join(s['args'])}" if s.get("args") else "")]
    parts += [f"lib {m} {HASH(HERE / m)}" for m in LIB]
    if stage in ("test", "check"):
        parts += [f"test dependency {m} {HASH(HERE / m)}" for m in ("pipeline.py", "geo_b2.py")]
    parts += [f"dep {d} {stamps[d]['outputs_digest'] if d in stamps else 'MISSING'}" for d in s["deps"]]
    for g in s["inputs"]:
        parts.append(f"in {g} {special_digest(g, root) if g.startswith('@') else group_digest(g)}")
    return parts


def fingerprint(stage, root, stamps):
    return digest_lines(fingerprint_parts(stage, root, stamps))


_ENV = {}


def env_versions():
    """Interpreter + package versions from the project package folders (recorded in stamps; a change marks stages stale)."""
    if not _ENV:
        import importlib.metadata as md
        paths = [str(ROOT / p) for p in ("Saved/research/lidar/packages", "Saved/phase2a/packages", "Saved/research/review/overturelib")]
        _ENV["python"] = sys.version.split()[0]
        for d in md.distributions(path=paths):
            name = (d.metadata["Name"] or "").lower()
            if name and name not in _ENV:
                _ENV[name] = d.version
    return dict(sorted(_ENV.items()))


def stamp_path(root, stage):
    return root / ".pipeline" / f"{stage}.json"


def read_stamp(root, stage):
    p = stamp_path(root, stage)
    return json.loads(p.read_text()) if p.exists() else None


def outputs_record(root, stage):
    base = root if root != BASE else BASE
    rec = {}
    for p in out_files(root, stage):
        try:
            k = p.relative_to(base).as_posix()
        except ValueError:
            k = "@" + rel(p)
        rec[k] = HASH(p)
    return rec


def status(root, stages=None):
    """Per stage: ok | stale (inputs/code/deps changed) | modified (outputs differ from stamp) | missing | blocked."""
    res, stamps = {}, {}
    for st in STAGES:
        stamp = read_stamp(root, st)
        if stamp:
            stamps[st] = stamp
    for st in STAGES:
        stamp = stamps.get(st)
        blocked = [d for d in STAGES[st]["deps"] if res.get(d, {}).get("state") != "ok"]
        if not stamp:
            res[st] = dict(state="blocked" if blocked else "missing", blocked_by=blocked)
            continue
        fp = fingerprint(st, root, stamps)
        if blocked:
            res[st] = dict(state="blocked", blocked_by=blocked)
        elif fp != stamp["fingerprint"]:
            res[st] = dict(state="stale", reason="inputs, code or upstream outputs changed")
            if stamp.get("components"):
                old = set(stamp["components"])
                res[st]["changed"] = sorted({p.rsplit(" ", 1)[0] for p in set(fingerprint_parts(st, root, stamps)) - old})[:8]
            if stamp.get("partial_updates"):
                res[st]["partial_updates"] = stamp["partial_updates"][-3:]   # tiles refreshed since the last full run
        elif stamp.get("env") and stamp["env"] != env_versions():
            res[st] = dict(state="stale", reason="python or package versions changed",
                           changed=sorted(k for k in set(stamp["env"]) | set(env_versions()) if stamp["env"].get(k) != env_versions().get(k)))
        else:
            cur = outputs_record(root, st)
            if cur != stamp["outputs"]:
                diff = sorted(set(cur.items()) ^ set(stamp["outputs"].items()))
                res[st] = dict(state="modified", files=sorted({k for k, _ in diff})[:10])
            else:
                res[st] = dict(state="ok")
    HASH.save()
    return res if stages is None else {k: v for k, v in res.items() if k in stages}


def ensure_root(root, allow_baseline):
    if root == BASE:
        if not allow_baseline:
            raise SystemExit("refusing to rebuild the accepted baseline Saved/phase4c without --baseline; "
                             "use --out NAME for an isolated build")
        return
    root.mkdir(parents=True, exist_ok=True)
    marker = root / ".phase4c_build"
    if not marker.exists():
        marker.write_text(json.dumps(dict(created=time.strftime("%Y-%m-%dT%H:%M:%S"), git_head=git("rev-parse", "HEAD").strip())))
        (root / ".pipeline").mkdir(exist_ok=True)
        (root / ".pipeline/workspace_start.json").write_text(json.dumps(workspace_start(), indent=1))


def env_for(root):
    env = dict(os.environ)
    for k in ("PHASE4C_OUT", "PHASE4C_DOCS", "PHASE4C_OFFLINE"):   # only the pipeline decides where a stage writes
        env.pop(k, None)
    if root != BASE:
        env["PHASE4C_OUT"] = str(root)
    env["PYTHONHASHSEED"] = "0"
    return env


def run_stage(root, stage, stamps, extra=()):
    s = STAGES[stage]
    logs = root / "logs"; logs.mkdir(parents=True, exist_ok=True)
    sp = stamp_path(root, stage)
    sp.parent.mkdir(parents=True, exist_ok=True)
    if sp.exists():
        sp.unlink()   # a failed run must leave the stage stale, never "ok" with partial outputs
    parts = fingerprint_parts(stage, root, stamps)
    fp = digest_lines(parts)
    cmd = [sys.executable, str(HERE / s["script"]), *s.get("args", []), *extra]
    final = staging = None
    if s.get("staged"):
        final, staging = root / s["staged"], root / f"{s['staged']}.staging"
        if staging.exists():
            shutil.rmtree(staging)   # leftover of an earlier failed run of this pipeline (generated, inside the build root)
        cmd += ["--out", str(staging)]
    t0 = time.time()
    with open(logs / f"{stage}.log", "w", encoding="utf-8") as log:
        log.write(f"# {' '.join(cmd)}\n# PHASE4C_OUT={env_for(root).get('PHASE4C_OUT', '(baseline)')}\n"); log.flush()
        rc = subprocess.call(cmd, cwd=ROOT, env=env_for(root), stdout=log, stderr=subprocess.STDOUT)
    secs = round(time.time() - t0, 1)
    if rc != 0:
        print(f"  FAILED {stage} (exit {rc}, {secs} s) -> {rel(logs / (stage + '.log'))}")
        return False
    if staging is not None:
        # validate the staged result, then swap: the previous good build stays in place on any failure
        pre = s["staged"] + "/"
        empty = [p for p in s["outputs"] if p.startswith(pre) and not expand([p[len(pre):]], staging)]
        man = staging / "manifest.json"
        if man.exists():
            listed = json.loads(man.read_text()).get("tiles", {})
            empty += [f"tiles/{n} (listed in manifest)" for n in listed if not (staging / "tiles" / n).exists()]
        if empty:
            print(f"  FAILED {stage}: staged outputs missing {empty[:5]}; {rel(final)} unchanged")
            return False
        if final.exists():
            prev = root / f"{s['staged']}.prev"
            if root == BASE:
                prev = root / f"{s['staged']}.prev-{time.strftime('%Y%m%d-%H%M%S')}"
            elif prev.exists():
                shutil.rmtree(prev)
            os.replace(final, prev)
        os.replace(staging, final)
    docs = root / "docs" if root != BASE else ROOT / "docs/phase4c"
    missing = [p for p in STAGES[stage]["outputs"]
               if not expand([p[6:]], docs) and p.startswith("@docs/") or not p.startswith("@") and not expand([p], root)]
    if missing:
        print(f"  FAILED {stage}: declared outputs missing {missing}")
        return False
    outs = outputs_record(root, stage)
    stamp = dict(stage=stage, fingerprint=fp, outputs=outs, outputs_digest=digest_lines(f"{k} {v}" for k, v in sorted(outs.items())),
                 seconds=secs, at=time.strftime("%Y-%m-%dT%H:%M:%S"), env=env_versions(), components=parts)
    sp.write_text(json.dumps(stamp, indent=1) + "\n")
    stamps[stage] = stamp
    HASH.save()
    print(f"  ok {stage} ({secs} s, {len(outs)} outputs)")
    return True


def closure(stages):
    order, seen = [], set()

    def visit(s):
        if s in seen:
            return
        seen.add(s)
        for d in STAGES[s]["deps"]:
            visit(d)
        order.append(s)
    for s in stages:
        visit(s)
    return [s for s in STAGES if s in order]   # declaration order is a valid topological order


def cmd_build(a):
    root = build_root(a.out)
    want = a.stages.split(",") if a.stages else TARGETS[a.target]
    bad = [s for s in want if s not in STAGES]
    if bad:
        raise SystemExit(f"unknown stages {bad}; see `pipeline.py list`")
    plan = closure(want)
    if a.dry_run:
        st = status(root) if root.exists() else {s: dict(state="missing") for s in STAGES}
        print(f"build root {rel(root)}; plan {plan}")
        for s in plan:
            print(f"  {s:12} {st[s]['state']}{'  (forced)' if a.force and s in want else ''}")
        return 0
    ensure_root(root, a.baseline)
    print(f"build root {rel(root)}; plan {plan}", flush=True)
    stamps = {s: read_stamp(root, s) for s in STAGES if read_stamp(root, s)}
    for i, s in enumerate(plan):
        # re-evaluated after every run: a stage reruns only if its inputs, code or upstream outputs really changed
        state = status(root, [s])[s]["state"]
        if state == "ok" and not (a.force and s in want):
            print(f"  up to date {s}")
            continue
        print(f"> {s} ({state})", flush=True)
        if not run_stage(root, s, stamps):
            print(f"stopped; not run: {plan[i + 1:]}")
            return 1
    return 0


def cmd_status(a):
    root = build_root(a.out)
    st = status(root)
    for s, v in st.items():
        print(f"  {s:12} {v['state']:9} {json.dumps({k: x for k, x in v.items() if k != 'state'}) if len(v) > 1 else ''}")
    if root == BASE and not (BASE / ".pipeline").exists():
        print("  (the accepted baseline predates pipeline stamps: compare an isolated build against it instead)")
    return 0


def cmd_list(a):
    for s, v in STAGES.items():
        print(f"{s:12} [{v['group']}] python tools/phase4c/{v['script']}")
        print(f"{'':12} deps: {', '.join(v['deps']) or '-'}; inputs: {', '.join(v['inputs'])}")
        print(f"{'':12} outputs: {', '.join(v['outputs'])}")
    print("\ntargets:", json.dumps(TARGETS))
    print("\nacquisition (network, baseline only):")
    for g, c in RECOVER.items():
        print(f"  {g:16} {c}")
    return 0


# ---------------------------------------------------------------- partial tile rebuild inside a full build
def cmd_tiles(a):
    root = build_root(a.out)
    ensure_root(root, a.baseline)
    keys = sorted(set(a.keys.split(",")))
    if any(not re.fullmatch(r"[+-]\d\d_[+-]\d\d", k) for k in keys):
        raise SystemExit("tile keys look like +00_-01 (500 m grid index i_j, see PIPELINE.md)")
    st = status(root, ["boundary", "scenery", "protect", "greybox"])
    up = {k: v["state"] for k, v in st.items() if k != "greybox" and v["state"] != "ok"}
    if up:
        raise SystemExit(f"upstream stages not current {up}: run `pipeline.py build --out {a.out} --stages greybox` instead")
    # Only replacements (greybox_overrides.json) may differ from the last full build. A code or input change would mix
    # versions across tiles; that needs --allow-code-change and a full greybox run afterwards (status stays stale).
    g, stamp = st["greybox"], read_stamp(root, "greybox")
    if g["state"] == "modified" or g["state"] in ("missing", "blocked"):
        raise SystemExit(f"greybox is {g['state']} {g}: run a full `pipeline.py build --out {a.out} --stages greybox`")
    if g["state"] == "stale" and not a.allow_code_change:
        cur = set(fingerprint_parts("greybox", root, {s: read_stamp(root, s) for s in STAGES if read_stamp(root, s)}))
        changed = sorted({p.rsplit(" ", 1)[0] for p in cur - set(stamp.get("components") or [])}) if stamp.get("components") else ["unknown"]
        if changed != ["in @overrides"]:
            raise SystemExit(f"greybox changed beyond overrides ({changed}): run a full greybox build, or pass "
                             f"--allow-code-change and run the full build afterwards")
    gdir = root / "greybox"
    man_p = gdir / "manifest.json"
    if not man_p.exists() or json.loads(man_p.read_text()).get("partial"):
        raise SystemExit(f"{rel(gdir)} has no full build to update")
    man = json.loads(man_p.read_text())
    part = root / "greybox.partial"
    if part.exists():
        shutil.rmtree(part)
    logs = root / "logs"; logs.mkdir(exist_ok=True)
    cmd = [sys.executable, str(HERE / "greybox.py"), "--out", str(part), "--only-tiles", ",".join(keys)]
    with open(logs / "tiles.log", "w", encoding="utf-8") as log:
        rc = subprocess.call(cmd, cwd=ROOT, env=env_for(root), stdout=log, stderr=subprocess.STDOUT)
    if rc:
        print(f"FAILED partial build (exit {rc}); {rel(gdir)} unchanged -> {rel(logs / 'tiles.log')}")
        return 1
    pman = json.loads((part / "manifest.json").read_text())
    changed = []
    for k in keys:
        name = f"T_{k}.json"
        src = part / "tiles" / name
        if name not in pman["tiles"]:
            if name in man["tiles"]:
                # the tile is now empty (e.g. its only building suppressed): a full build would not write it
                (gdir / "tiles" / name).unlink(missing_ok=True)
                del man["tiles"][name]
                changed.append(k)
                print(f"  {k}: empty in the partial build; removed (as a full build would)")
            continue
        if name not in man["tiles"] or pman["tiles"][name]["sha256"] != man["tiles"][name]["sha256"]:
            tmp = gdir / "tiles" / (name + ".tmp")
            shutil.copyfile(src, tmp)
            os.replace(tmp, gdir / "tiles" / name)
            changed.append(k)
        man["tiles"][name] = pman["tiles"][name]
    man.setdefault("partial_updates", []).append(dict(tiles=keys, changed=changed, at=time.strftime("%Y-%m-%dT%H:%M:%S"),
                                                      inputs=pman["inputs"]))
    tmp = man_p.with_suffix(".tmp")
    tmp.write_text(json.dumps(man, indent=1) + "\n")
    os.replace(tmp, man_p)
    # the stamp keeps describing the build: refresh output hashes, record the partial update
    stamp = read_stamp(root, "greybox")
    if stamp:
        stamp["outputs"] = outputs_record(root, "greybox")
        stamp["outputs_digest"] = digest_lines(f"{k} {v}" for k, v in sorted(stamp["outputs"].items()))
        stamp.setdefault("partial_updates", []).append(dict(tiles=keys, changed=changed))
        stamp_path(root, "greybox").write_text(json.dumps(stamp, indent=1) + "\n")
    HASH.save()
    print(f"updated {len(keys)} tiles in {rel(gdir)}; content changed: {changed or 'none'}; "
          f"report.json/diagnostics.json/barriers/backdrop describe the last full build")
    return 0


# ---------------------------------------------------------------- script inventory
SCRIPTS = {
    "entry": ["pipeline.py"],
    "library": LIB,
    "acquire": ["retrieve.py", "ept.py"],
    "stage": sorted({v["script"] for v in STAGES.values()} - {"test_pipeline.py"}),
    "test": ["test_pipeline.py", "test_partial.py", "test_b2.py", "check_farbank.py", "test_dbg.py", "c1_check.py",
             "test_divisions.py", "c2_check.py", "c2_grades.py", "c3_check.py", "c3_exits.py"],
    "diagnostic": ["registration.py", "zoom.py", "geo_b2.py", "c1_surface.py", "divisions.py", "c1_divisions.py",
                   "c2_routes.py","c2_surface.py","c2_divisions.py","c2_divisions_review.py",
                   "c3_routes.py","c3_surface.py","c3_divisions.py","c3_divisions_review.py"],
}
SCRATCH = BASE / "scratch"
SHIM = ("import sys, pathlib; sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[3] / 'tools/phase4c'))"
        "  # scratch shim: moved from tools/phase4c\n")
EXPLORATION = re.compile(r"^(peek.*|explore|testdem|inspect_caches|run_build|run_post)\.py$")


def cmd_inventory(a):
    """Classify every tools/phase4c script; optionally move exploration scripts to Saved/phase4c/scratch (kept runnable)."""
    known = {f: k for k, fs in SCRIPTS.items() for f in fs}
    files = sorted(p.name for p in HERE.glob("*.py"))
    rows, moved = [], []
    for f in files:
        kind = "library" if f in LIB else known.get(f, "exploration" if EXPLORATION.match(f) else "UNCLASSIFIED")
        rows.append((f, kind))
        if kind == "exploration" and a.move_scratch:
            SCRATCH.mkdir(parents=True, exist_ok=True)
            dst = SCRATCH / f
            if dst.exists():
                raise SystemExit(f"{rel(dst)} exists; not overwriting")
            dst.write_text(SHIM + (HERE / f).read_text(encoding="utf-8"), encoding="utf-8")
            if dst.read_text(encoding="utf-8")[len(SHIM):] == (HERE / f).read_text(encoding="utf-8"):
                (HERE / f).unlink()   # moved: content verified at the new location first
                moved.append(f)
    for f, k in rows:
        print(f"  {k:12} {f}{'  -> Saved/phase4c/scratch/' if f in moved else ''}")
    print("scratch (local only):", sorted(p.name for p in SCRATCH.glob("*.py")) if SCRATCH.exists() else [])
    bad = [f for f, k in rows if k == "UNCLASSIFIED"]
    if bad:
        print("UNCLASSIFIED (add to SCRIPTS in pipeline.py or move to scratch):", bad)
    return 1 if bad else 0


# ---------------------------------------------------------------- Git / LFS plan check (read-only)
def regional_owners():
    for i in range(36):
        x,y=(i%6-3)*2000+1000,(i//6-3)*2000+1000
        key=f"C3{i:02d}"
        yield key,f"{key}_{'W' if x<0 else 'E'}{abs(x)}_{'S' if y<0 else 'N'}{abs(y)}"
    yield "C399","C399_Global"


REGIONAL_BLEND = "|".join(rf"Art/World/{name}/{name}\.blend" for key,name in regional_owners())
REGIONAL_JSON = "|".join(rf"Art/World/{name}/(?:source|registry/(?:{key}|placements|divisions))\.json"
                         for key,name in regional_owners())
REGIONAL_UE = (r"Content/World/C3/(?:L_Fredericksburg\.umap|Sky/LS_MS_WP(?:Day|Weather)\.uasset|"
               r"Materials/M_WP_C3_(?:trees_2e35decb5e1825a2|water_13dbe81278c71b00)\.uasset|"
               r"(?:Materials/MI_WP_(?:terrain_far|backdrop)|(?P<c3area>C3(?:[0-2]\d|3[0-5]|99))/"
               r"Meshes/SM_WP_(?P=c3area)_(?:rail_block|building(?:_provisional)?_(?:block|pass)|road_block|"
               r"barrier_block_hidden|trees_pass|bridge_structure_(?:pass|block)|riverbed_block|"
               r"terrain(?:_far)?_block|water_pass|backdrop_pass))_[0-9a-f]{16}\.uasset)")
PILOT_BINARY = re.compile(r"Art/World/WilliamPilot/WilliamPilot\.blend|"
                          r"Content/World/WilliamPilot/(?:(?:Materials|Meshes|Sky)/)?[A-Za-z0-9_]+\.(?:umap|uasset)|"
                          r"Art/World/WilliamRing/WilliamRing\.blend|Content/World/C2/(?:L_Downtown\.umap|"
                          r"Sky/LS_MS_WP(?:Day|Weather)\.uasset|(?:Materials/MI_WP_rail|Meshes/SM_WP_C2_"
                          r"(?:rail_block|building_block|building_provisional_block|building_pass|road_block|"
                          r"barrier_block_hidden|trees_pass|bridge_structure_pass|riverbed_block|terrain_block|"
                          r"water_pass))_[0-9a-f]{16}\.uasset)|" + REGIONAL_BLEND + "|" + REGIONAL_UE)
PILOT = re.compile(PILOT_BINARY.pattern + r"|Art/World/WilliamPilot/(?:source|registry/(?:C1|placements|divisions))\.json"
                   r"|Art/World/WilliamRing/(?:source|registry/(?:C2|placements|divisions))\.json"
                   r"|tools/phase4handoff/(?:ue_(?:pilot|c2|c3)|c3)_registry\.json|" + REGIONAL_JSON)
COMMIT = re.compile(r"^(PHASE_4C\.md|tools/phase4(c|handoff)/[A-Za-z0-9_]+\.(py|md|txt)|tools/phase4refs/\w+\.py"
                    r"|tools/phase4c/inputs\.lock\.json|" + PILOT.pattern + r")$")
MUST_IGNORE = ["Saved/phase4c/raw/x.geojson", "Saved/phase4c/work/x.npy", "Saved/phase4c/builds/x/greybox/tiles/T_+00_+00.json",
               "Saved/phase4c/greybox/tiles/T_+00_+00.json", "Saved/phase4c/cache/hashcache.json", "Saved/phase4c/scratch/peek.py",
               "Saved/phase4c/tests/report.json", "Saved/phase4c/supervision/x", "Saved/research/review/building.parquet",
               "docs/phase4c/review/overview.png", "docs/phase4c/review/pipeline/compare_x.json",
               "tools/phase4c/__pycache__/common.cpython-312.pyc", "Saved/phase4c/builds_iso_a.log"]
# credential-shaped assignments, bearer tokens, private keys, cloud/GitHub token shapes and e-mail addresses
SECRET = re.compile(r"((api[_-]?key|secret|token|passw(or)?d)\w*['\"]?\s*[:=]\s*['\"][A-Za-z0-9_\-./+]{12,}"
                    r"|bearer\s+[A-Za-z0-9_\-.]{20,}|-----BEGIN [A-Z ]*PRIVATE|AKIA[0-9A-Z]{16}|gh[pousr]_[A-Za-z0-9]{30,}"
                    r"|[A-Za-z0-9._%+-]+@[A-Za-z0-9-]+\.(edu|com|org|net)\b)", re.I)
BINARY_EXT = (".png", ".jpg", ".jpeg", ".webp", ".tif", ".npy", ".npz", ".laz", ".parquet", ".zip", ".uasset", ".umap", ".blend")


def cmd_gitplan(a):
    """Check that only the intended Phase 4C sources would enter Git and that every local artefact is ignored."""
    problems = []
    untracked = git("ls-files", "--others", "--exclude-standard").splitlines()
    extra = [f for f in untracked if not COMMIT.match(f)]
    if extra:
        problems.append(f"untracked, not ignored and outside the commit plan: {extra[:10]}")
    for f in untracked:
        p = ROOT / f
        if not COMMIT.match(f):
            continue
        if PILOT_BINARY.fullmatch(f):
            continue  # Exact pilot package paths only. Check the LFS policy below.
        # The citywide UE fingerprint index includes all 37 regional owners.
        limit = 1_500_000 if f == "tools/phase4handoff/ue_c3_registry.json" else 1_000_000
        if p.suffix.lower() in BINARY_EXT or p.stat().st_size > limit:
            problems.append(f"commit candidate too large or binary: {f} ({p.stat().st_size} bytes)")
        for i, line in enumerate(p.read_text(encoding="utf-8", errors="replace").splitlines(), 1):
            m = SECRET.search(line)
            if m:
                problems.append(f"possible secret/personal data {f}:{i}: {m.group(0)[:40]}")
    ign = set(git("check-ignore", "--no-index", *MUST_IGNORE).splitlines())
    leak = [p for p in MUST_IGNORE if p not in ign]
    if leak:
        problems.append(f"local-only paths NOT ignored: {leak}")
    tracked_changes = [l for l in git("status", "--porcelain", "--untracked-files=no").splitlines() if l.strip()]
    changes = workspace_changes(build_root(a.out)) if a.out else tracked_changes
    if changes:
        problems.append(f"unexpected workspace changes: {changes[:10]}")
    lfs = (ROOT / ".gitattributes").read_text()
    for ext in ("uasset", "umap", "ubulk", "blend"):
        if f"*.{ext} filter=lfs" not in lfs:
            problems.append(f"*.{ext} not routed to LFS")
    cand = [f for f in untracked if COMMIT.match(f)]
    size = sum((ROOT / f).stat().st_size for f in cand)
    binaries = sum(bool(PILOT_BINARY.fullmatch(f)) for f in cand)
    print(f"commit candidates: {len(cand)} files, {size / 1e3:.0f} kB ({binaries} pilot LFS packages): {cand}")
    print(f"ignored local paths verified: {len(MUST_IGNORE) - len(leak)}/{len(MUST_IGNORE)}; tracked changes: {len(tracked_changes)}")
    for p in problems:
        print("PROBLEM", p)
    print("gitplan", "OK" if not problems else "FAILED")
    return 1 if problems else 0


# ---------------------------------------------------------------- inputs: env, lock, verify
def cmd_env(a):
    sys.path.insert(0, str(HERE))
    import importlib
    import importlib.metadata
    import common  # noqa: F401  (sets the package paths exactly as the stages do)
    mods = [("numpy", "numpy"), ("shapely", "shapely"), ("pyproj", "pyproj"), ("scipy", "scipy"), ("Pillow", "PIL"),
            ("pyarrow", "pyarrow"), ("pyshp", "shapefile"), ("laspy", "laspy"), ("lazrs", "lazrs"), ("requests", "requests")]
    found = {"python": sys.version.split()[0]}
    where = {}
    for dist, mod in mods:
        if mod == "pyarrow":
            import overture  # noqa: F401  (adds Saved/research/review/overturelib)
        try:
            m = importlib.import_module(mod)
            try:
                found[dist] = importlib.metadata.version(dist)
            except importlib.metadata.PackageNotFoundError:
                found[dist] = str(getattr(m, "__version__", "?"))
            loc = Path(m.__file__).resolve()
            try:
                where[dist] = "/".join(loc.relative_to(ROOT).parts[:4])
            except ValueError:
                where[dist] = "interpreter site-packages"
        except Exception as e:
            found[dist] = f"MISSING ({type(e).__name__})"
    pins = {}
    for line in REQS.read_text().splitlines() if REQS.exists() else []:
        line = line[2:] if line.startswith("# python==") else line.split("#")[0].strip()
        if "==" in line:
            k, v = line.split("==")
            pins[k.strip()] = v.strip()
    bad = []
    for k, v in found.items():
        pin = pins.get(k)
        flag = "" if pin is None or pin == v else f"  != pinned {pin}"
        if flag:
            bad.append(k)
        print(f"  {k:9} {v:12} {where.get(k, '')}{flag}")
    unpinned = [k for k in found if k not in pins]
    if unpinned:
        print("  not pinned:", unpinned)
    if a.check and (bad or unpinned):
        return 1
    return 0


def lock_records():
    out = {}
    for g in INPUTS:
        files = group_files(g)
        out[g] = [dict(path=rel(p), bytes=p.stat().st_size, sha256=HASH(p)) for p in files]
    HASH.save()
    return out


def source_dates():
    log = BASE / "sources.jsonl"
    d = {}
    if not log.exists():
        return d
    for line in log.read_text().splitlines():
        r = json.loads(line)
        f = r["file"]
        for g, pats in INPUTS.items():
            if any(fnmatch.fnmatchcase(f, p) for p in pats):
                lo, hi = d.get(g, (r["retrieved"], r["retrieved"]))
                d[g] = (min(lo, r["retrieved"]), max(hi, r["retrieved"]))
                break
    return d


def summary(recs):
    dates = source_dates()
    return {g: dict(files=len(v), bytes=sum(r["bytes"] for r in v), digest=digest_lines(f"{r['path']} {r['sha256']}" for r in v),
                    retrieved=list(dates[g]) if g in dates else None, recover=RECOVER[g]) for g, v in recs.items()}


def cmd_lock(a):
    recs = lock_records()
    summ = summary(recs)
    for g, s in summ.items():
        print(f"  {g:16} {s['files']:6} files {s['bytes'] / 1e6:9.1f} MB  {s['digest'][:12]}  {s['retrieved'] or ''}")
    if a.write:
        CACHE.mkdir(parents=True, exist_ok=True)
        LOCK_FULL.write_text(json.dumps(dict(at=time.strftime("%Y-%m-%dT%H:%M:%S"), groups=recs), indent=0) + "\n")
        LOCK_SUMMARY.write_text(json.dumps(dict(
            note="Pinned Phase 4C inputs (per-group digest of 'path sha256' lines). Full per-file list: "
                 "Saved/phase4c/cache/inputs.lock.json. Check with: python tools/phase4c/pipeline.py verify",
            groups=summ), indent=1) + "\n")
        print(f"wrote {rel(LOCK_SUMMARY)} and {rel(LOCK_FULL)}")
    return 0


def cmd_verify(a):
    if not LOCK_SUMMARY.exists():
        raise SystemExit("no lock: run `pipeline.py lock --write` on the accepted inputs first")
    want = json.loads(LOCK_SUMMARY.read_text())["groups"]
    full = json.loads(LOCK_FULL.read_text())["groups"] if LOCK_FULL.exists() else {}
    recs = lock_records()
    bad = 0
    for g, s in want.items():
        cur = recs.get(g, [])
        dg = digest_lines(f"{r['path']} {r['sha256']}" for r in cur)
        if dg == s["digest"]:
            print(f"  ok       {g:16} {len(cur)} files")
            continue
        bad += 1
        print(f"  CHANGED  {g:16} {len(cur)} files (locked {s['files']}); recover: {s['recover']}")
        if g in full:
            old = {r["path"]: r["sha256"] for r in full[g]}
            new = {r["path"]: r["sha256"] for r in cur}
            miss = sorted(set(old) - set(new)); add = sorted(set(new) - set(old))
            mod = sorted(k for k in set(old) & set(new) if old[k] != new[k])
            print(f"           missing {miss[:5]} added {add[:5]} modified {mod[:5]}")
    return 1 if bad else 0


# ---------------------------------------------------------------- compare two build roots
VOLATILE = re.compile(r"^(at|seconds|build_s)$")   # run timestamps/durations written by our own tools only


def norm(o, roots):
    if isinstance(o, dict):
        return {k: norm(v, roots) for k, v in o.items() if not VOLATILE.match(str(k))}
    if isinstance(o, list):
        return [norm(v, roots) for v in o]
    if isinstance(o, str):
        for a, b in roots:
            o = o.replace(a, b)
        return o
    return o


def jdiff(a, b, path="", out=None, limit=12):
    out = [] if out is None else out
    if len(out) >= limit:
        return out
    if isinstance(a, dict) and isinstance(b, dict):
        for k in sorted(set(a) | set(b), key=str):
            if k not in a or k not in b:
                out.append(dict(path=f"{path}/{k}", a="<absent>" if k not in a else "<present>", b="<absent>" if k not in b else "<present>"))
            else:
                jdiff(a[k], b[k], f"{path}/{k}", out, limit)
    elif isinstance(a, list) and isinstance(b, list) and len(a) == len(b):
        for i, (x, y) in enumerate(zip(a, b)):
            jdiff(x, y, f"{path}[{i}]", out, limit)
    elif a != b:
        if isinstance(a, list) and isinstance(b, list):
            out.append(dict(path=path, a=f"list[{len(a)}]", b=f"list[{len(b)}]"))
        elif isinstance(a, (int, float)) and isinstance(b, (int, float)):
            out.append(dict(path=path, a=a, b=b, delta=b - a))
        else:
            out.append(dict(path=path, a=str(a)[:120], b=str(b)[:120]))
    return out


def mesh_attrs(p):
    """Mesh-level fields (kind, color, visible, collision, ...) per mesh name, plus tile-level fields."""
    d = json.loads(p.read_bytes())
    res = {"<tile>": {k: v for k, v in d.items() if k != "meshes"}}
    for m in d["meshes"]:
        res[m["name"]] = {k: v for k, v in m.items() if k not in ("vertices", "faces", "objects")}
    return res


def tile_objects(p):
    d = json.loads(p.read_bytes())
    res = {}
    for m in d["meshes"]:
        v, f = m["vertices"], m["faces"]
        for o in m["objects"]:
            ff = f[o["face_start"]:o["face_start"] + o["face_count"]]
            geo = [tuple(v[i]) for t in ff for i in t]
            meta = {k: x for k, x in o.items() if k not in ("face_start", "face_count")}
            res[(m["name"], o["id"])] = (geo, meta)
    return res


def compare_tiles(ga, gb):
    ma, mb = json.loads((ga / "manifest.json").read_text()), json.loads((gb / "manifest.json").read_text())
    ta, tb = ma["tiles"], mb["tiles"]
    res = dict(tiles_a=len(ta), tiles_b=len(tb), only_a=sorted(set(ta) - set(tb)), only_b=sorted(set(tb) - set(ta)),
               identical=0, differing={})
    seen_ids, dup = {}, []
    # the tile files themselves are hashed (a manifest can disagree with its files after an interrupted copy)
    res["manifest_file_mismatch"] = [f"{g_.name}/{n}" for g_, t in ((ga, ta), (gb, tb)) for n in t
                                     if not (g_ / "tiles" / n).exists() or HASH(g_ / "tiles" / n) != t[n]["sha256"]]
    res["unlisted_tile_files"] = [f"{g_.name}/{p.name}" for g_, t in ((ga, ta), (gb, tb))
                                  for p in (g_ / "tiles").glob("T_*.json") if p.name not in t]
    for name in sorted(set(ta) & set(tb)):
        fa, fb = ga / "tiles" / name, gb / "tiles" / name
        if fa.exists() and fb.exists() and HASH(fa) == HASH(fb):
            res["identical"] += 1
            continue
        if not (fa.exists() and fb.exists()):
            res["differing"][name] = dict(missing_file=True); continue
        oa, ob = tile_objects(fa), tile_objects(fb)
        aa, ab = mesh_attrs(fa), mesh_attrs(fb)
        attrs = jdiff({k: aa[k] for k in aa if k in ab}, {k: ab[k] for k in ab if k in aa}, limit=8)
        geom = [k for k in set(oa) & set(ob) if oa[k][0] != ob[k][0]]
        meta = [k for k in set(oa) & set(ob) if oa[k][1] != ob[k][1]]
        dz = 0.0
        for k in geom:
            if len(oa[k][0]) == len(ob[k][0]):
                dz = max(dz, max(max(abs(p - q) for p, q in zip(u, w)) for u, w in zip(oa[k][0], ob[k][0])))
            else:
                dz = float("inf")
        res["differing"][name] = dict(objects_a=len(oa), objects_b=len(ob), only_a=sorted(map(list, set(oa) - set(ob)))[:8],
                                      only_b=sorted(map(list, set(ob) - set(oa)))[:8], geometry_changed=sorted(map(list, geom))[:8],
                                      n_geometry_changed=len(geom), metadata_changed=sorted(map(list, meta))[:8],
                                      max_vertex_delta_m=None if dz == float("inf") else round(dz, 6),
                                      meshes_only_a=sorted(set(aa) - set(ab)), meshes_only_b=sorted(set(ab) - set(aa)),
                                      mesh_attributes_changed=attrs)
    # stable-ID audit on B: every (mesh kind, object id) once across the world
    for name in tb:
        for m in json.loads((gb / "tiles" / name).read_bytes())["meshes"]:   # raw object lists: also catches repeats in one mesh
            kind = re.sub(r"_[+-]\d\d_[+-]\d\d$", "", m["name"])
            for o in m["objects"]:
                key = (kind, o["id"])
                if key in seen_ids:
                    dup.append([kind, o["id"], seen_ids[key], name])
                seen_ids[key] = name
    res["stable_ids"] = dict(objects=len(seen_ids), duplicates=len(dup), examples=dup[:50])
    res["manifest_inputs"] = jdiff(ma.get("inputs", {}), mb.get("inputs", {}))
    return res


def cmd_compare(a):
    A = build_root(a.a) if a.a and a.a != "baseline" else BASE
    B = build_root(a.b)
    if B != BASE:
        HASH.path = B / ".pipeline/compare_cache.json"
    roots = [(str(B), str(A)), (rel(B), rel(A)), (str(B).replace("\\", "/"), str(A).replace("\\", "/"))]
    rep = dict(a=rel(A), b=rel(B), at=time.strftime("%Y-%m-%dT%H:%M:%S"), files={}, tiles=None)
    for stage in STAGES:
        if stage == "greybox":
            continue
        for pat in STAGES[stage]["outputs"]:
            if pat.startswith("@docs/"):
                continue   # renders: compared visually, not byte-for-byte
            keys = sorted({p.relative_to(B).as_posix() for p in expand([pat], B)} | {p.relative_to(A).as_posix() for p in expand([pat], A)})
            for k in keys:
                pa, pb = A / k, B / k
                if not pa.exists() or not pb.exists():
                    rep["files"][k] = dict(stage=stage, state="only_b" if pb.exists() else "only_a"); continue
                if HASH(pa) == HASH(pb):
                    rep["files"][k] = dict(stage=stage, state="identical"); continue
                if pb.suffix in (".json", ".geojson"):
                    ja, jb = norm(json.loads(pa.read_bytes()), []), norm(json.loads(pb.read_bytes()), roots)
                    d = jdiff(ja, jb)
                    rep["files"][k] = dict(stage=stage, state="normalized_equal" if not d else "differs", diff=d)
                elif pb.suffix == ".csv":
                    la = pa.read_text().splitlines(); lb = pb.read_text().splitlines()
                    rows = [dict(row=i, a=x[:160], b=y[:160]) for i, (x, y) in enumerate(zip(la, lb)) if x != y]
                    rep["files"][k] = dict(stage=stage, state="differs (rows)", rows_a=len(la), rows_b=len(lb),
                                           changed_rows=len(rows), diff=rows[:12])
                else:
                    rep["files"][k] = dict(stage=stage, state="differs (binary)")
    for k in ("greybox/report.json", "greybox/diagnostics.json", "greybox/world_map_actor_plan.json"):
        pa, pb = A / k, B / k
        if pa.exists() and pb.exists():
            if HASH(pa) == HASH(pb):
                rep["files"][k] = dict(stage="greybox", state="identical")
            else:
                d = jdiff(norm(json.loads(pa.read_bytes()), []), norm(json.loads(pb.read_bytes()), roots), limit=25)
                rep["files"][k] = dict(stage="greybox", state="normalized_equal" if not d else "differs", diff=d)
    if (A / "greybox/manifest.json").exists() and (B / "greybox/manifest.json").exists():
        rep["tiles"] = compare_tiles(A / "greybox", B / "greybox")
    HASH.save()
    name = a.name or B.name
    outd = ROOT / "docs/phase4c/review/pipeline"
    if a.folder:
        if not a.folder.isalnum():
            raise SystemExit("Use an alphanumeric geography report subfolder")
        outd = ROOT / "docs/phase4c/geography" / a.folder
    outd.mkdir(parents=True, exist_ok=True)
    (outd / f"compare_{name}.json").write_text(json.dumps(rep, indent=1, default=str) + "\n")
    states = {}
    for v in rep["files"].values():
        states[v["state"]] = states.get(v["state"], 0) + 1
    print(f"files: {states}")
    for k, v in rep["files"].items():
        if v["state"] not in ("identical", "normalized_equal"):
            print(f"  {k}: {v['state']} {json.dumps(v.get('diff', ''))[:400]}")
    t = rep["tiles"]
    if t:
        print(f"tiles: A {t['tiles_a']} B {t['tiles_b']} identical {t['identical']} differing {len(t['differing'])} "
              f"only_a {t['only_a'][:5]} only_b {t['only_b'][:5]}; stable ids {t['stable_ids']['objects']} objects, "
              f"{t['stable_ids']['duplicates']} duplicates; manifest/file mismatches {t['manifest_file_mismatch'][:5]}; "
              f"unlisted tile files {t['unlisted_tile_files'][:5]}")
        for n, d in list(t["differing"].items())[:20]:
            if d.get("missing_file"):
                print(f"  {n}: tile file missing"); continue
            print(f"  {n}: {d['n_geometry_changed']} geometry, {len(d['metadata_changed'])} meta, "
                  f"{len(d['mesh_attributes_changed'])} mesh attrs, only_a {d['only_a'][:3]} only_b {d['only_b'][:3]} "
                  f"max delta {d['max_vertex_delta_m']}")
    print(f"report: {rel(outd / f'compare_{name}.json')}")
    return 0


def cmd_tilediff(a):
    """Compare two greybox folders (e.g. a build and its greybox.prev) tile by tile."""
    ga, gb_ = (ROOT / a.a).resolve(), (ROOT / a.b).resolve()
    for g in (ga, gb_):
        if not g.is_relative_to(BASE) or not (g / "manifest.json").exists():
            raise SystemExit(f"{g} is not a greybox folder under Saved/phase4c")
    t = compare_tiles(ga, gb_)
    print(f"tiles: A {t['tiles_a']} B {t['tiles_b']} identical {t['identical']} differing {sorted(t['differing'])[:10]} "
          f"only_a {t['only_a'][:5]} only_b {t['only_b'][:5]}; B stable ids {t['stable_ids']['objects']}, duplicates {t['stable_ids']['duplicates']}; "
          f"manifest/file mismatches {t['manifest_file_mismatch'][:5]}; unlisted files {t['unlisted_tile_files'][:5]}")
    return 0 if not (t["differing"] or t["only_a"] or t["only_b"] or t["manifest_file_mismatch"] or t["unlisted_tile_files"]) else 1


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("list")
    p = sub.add_parser("inventory"); p.add_argument("--move-scratch", action="store_true")
    p = sub.add_parser("env"); p.add_argument("--check", action="store_true")
    p = sub.add_parser("lock"); p.add_argument("--write", action="store_true")
    p = sub.add_parser("verify"); p.add_argument("--out")
    p = sub.add_parser("gitplan"); p.add_argument("--out")
    p = sub.add_parser("status"); p.add_argument("--out")
    p = sub.add_parser("build")
    p.add_argument("--out"); p.add_argument("--stages"); p.add_argument("--target", default="world", choices=sorted(TARGETS))
    p.add_argument("--force", action="store_true"); p.add_argument("--dry-run", action="store_true")
    p.add_argument("--baseline", action="store_true", help="allow writing the accepted baseline Saved/phase4c")
    p = sub.add_parser("tiles"); p.add_argument("keys"); p.add_argument("--out"); p.add_argument("--baseline", action="store_true")
    p.add_argument("--allow-code-change", action="store_true", help="partial update after a code/input change (run a full greybox build afterwards)")
    p = sub.add_parser("compare"); p.add_argument("a", nargs="?"); p.add_argument("b"); p.add_argument("--name"); p.add_argument("--folder")
    p = sub.add_parser("tilediff"); p.add_argument("a"); p.add_argument("b")
    a = ap.parse_args()
    if getattr(a, "out", None):
        HASH.path = build_root(a.out) / ".pipeline/hashcache.json"
    if a.cmd == "compare" and a.b is None:
        raise SystemExit("compare needs a build name")
    return dict(list=cmd_list, inventory=cmd_inventory, env=cmd_env, lock=cmd_lock, verify=cmd_verify, gitplan=cmd_gitplan, status=cmd_status, build=cmd_build,
                tiles=cmd_tiles, compare=cmd_compare, tilediff=cmd_tilediff)[a.cmd](a)


if __name__ == "__main__":
    sys.exit(main())
