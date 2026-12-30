"""Collect the approved downtown and expansion previews before editing the city.

Run python -B tools/regional/baseline/blocks_source.py on the source city.
Use --verify to check the saved inputs offline after the installation.
Each child isolates the preview recipes' module-level configuration. The
packer consumes only placements in each group's keep mapping. A null value
is a new placement. Other values identify the original mesh being replaced.
"""
import hashlib
import importlib
import json
import os
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
CITY = ROOT / "Saved/regional-rollout/CityBlocks"
OUT = CITY / "source"
sys.path.insert(0, str(ROOT / "tools/regional/blocks"))


def read(path):
    return json.loads(path.read_bytes())


# Preserve the grouping and order used by the final street-life comparisons.
# HV was reviewed at two locations using a common street plan.
GROUPS = """
H I,J,K L,M,N O,P,Q,R,U,V,S,T,W,X,Y
AA,AB,AC,AD,AE,AF,AG,AH,AI,AJ,AK,AL AM,AN,AO,AP,AQ,AR,AS,AT,AU AV,AW,AX,AY,AZ,BA,BB,BC,BD BE,BF,BG,BH,BI,BJ
BK,BL,BM,BN,BO,BP BQ,BR,BS,BT,BU,BV,BW,BX,BY,BZ,CA,CB,CC,CD,CE CK,CL,CM,CN,CO CF,CG,CH,CI,CJ
CP,CQ,CR,CS,CT,CU,CV CW,CX,CY DJ,DK,DL,DM,DN,DO,DP DT,DU,DV,DW,DX,DY,DZ
EA,EB,EC,ED EE,EF,EG,EH,EI,EJ EK,EL,EM,EN FC,FD,FE,FF,FG,FH
FJ,FK,FL,FM,FN GC,GD GS,GT,GU,GV,GW,GX GY,GZ,HA,HB,HC,HD
HE,HF,HG FO,FP,FQ,FR HH,HI HJ,HK,HL,HW
HM HN,HO,HP,IY,IZ,JA HQ,HR GN,GO,GP,GQ,GR
FS,FT,FU,FV,FW FX,FY,FZ,GA,GB HS GE,GF,GG,GH,GI,GJ,GK,GL,GM,HT,HU
CZ,DA,DB,DC,DD,DE,DF,DG,DH,DI HX EO,EP,EQ,ER,ES,ET,EU,EV,EW,EX HY,IO
HZ,IA,IB,IC DQ,DR,DS,FI,ID,IE,IF,IG IH,II,IJ IK,IL,IM,IN,JH
IP,IQ,IR,JN,JO,JP,JQ,JR,JS IS,IT,IU IV IW,IX
JB,JC,JD JE,JF JG JI
JJ,JK,JL,JM HV HV EY,EZ,FA,FB
""".split()
VIEWS = {"53": ["HVChatham", "HVHedge", "HVEstate"], "54": ["HVCarter", "HVGordon", "HVAir"]}
PREVIEWS = "0e9d6f53a2545f1d88a7987876387b3cdd485bf4fc6b30bffee61f5775d0c273"
# D–G, final owner cuts, remainders and placement map from this installation.
INSTALL = "60f969df7783c68177836c44c05fbcaf5d6151cd5475b2699d406e6671cc0a18"


def jobs():
    groups = {f"{i:02d}": dict(blocks=s.split(","), only=VIEWS.get(f"{i:02d}"))
              for i, s in enumerate(GROUPS)}
    return groups | {"hanover": None, "charles": None}


def city():
    import compare
    compare.preview.PROJECT = ROOT / "Fredericksburg.uproject"
    compare.preview.CONTENT = ROOT / "Content"
    return compare


def generate(key, signature):
    compare = city()
    # The parent hashes the project before and after the complete run.
    compare.signature = lambda: signature
    job = jobs()[key]
    dest = OUT / key
    dest.mkdir(exist_ok=True)
    if job:
        from expansion import pair, life, regional
        groups, _, views = pair.configure(job["blocks"], job["only"])
        groups = life.configure(groups, job["blocks"])
        compare.write(dest / "owners.json", {n: sorted(keys) for n, keys in regional._targets.items()})
        compare.inputs(dest, ["expansion." + name for name in groups], views)
        compare.write(dest / "changes.json", life.changes)
    else:
        importlib.import_module(key + ".public")  # Load the survey module path and site grid.
        compare.inputs(dest, [key + "." + name for name in ("buildings", "public", "plants")], {})


def collect():
    OUT.mkdir(parents=True, exist_ok=True)
    signature = city().signature()
    print("Baseline", signature, flush=True)

    def run(key):
        if (OUT / key / "inputs.json").is_file():
            return
        with (OUT / (key + ".log")).open("w") as log:
            proc = subprocess.run([sys.executable, "-B", __file__, key, signature],
                                  stdout=log, stderr=subprocess.STDOUT)
        print(key, proc.returncode, flush=True)
        return proc.returncode

    for key in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS"):
        os.environ[key] = "1"
    with ThreadPoolExecutor(max_workers=4) as pool:
        failed = list(pool.map(run, jobs()))
    if any(failed):
        raise RuntimeError("Check source/*.log")


def reconcile(compare, data, owners, signature):
    """Apply all signed cuts once, including sites that became water or open space."""
    from expansion import regional, sharedc2, jfronts, southfronts
    from hanover import buildings as hanover
    from charles import buildings as charles

    regional.configure(owners)
    mesh = {batch: regional.installed(batch)[0] for batch in regional._targets}
    if any(regional.catalog()[0][key]["batch"] != batch for key, batch in owners.items()):
        raise ValueError("Changed Regional02 source assignments")

    # These readers validate the published faces and the A/B/C base splits.
    # Trim is installed separately and must stay visible.
    published = {}
    for rows in (hanover.sources(), charles.sources(), jfronts.prior(), southfronts.publication()[0]):
        for key, (name, _) in rows.items():
            if published.setdefault(key, name) != name or key in owners:
                raise ValueError("Conflicting source for " + key)

    sharedc2.configure(sharedc2.SELECTED)
    expected = set(mesh.values()) | set(published.values())
    if expected != {name for group in data.values() for name in group["hide"]}:
        raise ValueError("Hidden meshes differ from the union of published and regional cuts")
    dest = OUT / "retained"
    if not (dest / "inputs.json").exists():
        dest.mkdir(exist_ok=True)
        compare.inputs(dest, ["expansion.regional", "expansion.sharedc2"], {})
    data["retained"] = read(dest / "inputs.json")
    remaining = {"Shared_" + batch[-4:]: live for batch, live in mesh.items()}

    def building(key):
        if key in remaining:
            return remaining[key]
        if not key.startswith("Building_"):
            raise ValueError(key)
        owner = "VGIN:" + key.removeprefix("Building_")
        if owner in owners:
            return mesh[owners[owner]]
        if owner in published:
            return published[owner]
        if key == "Building_LLoft" or key in {f"Building_FNWillis{i:02d}" for i in range(1, 14)}:
            return None
        raise ValueError("Unmapped building " + key)

    keep = {group: {} for group in data}
    selected = {}
    for group, info in data.items():
        if info["input_sha"] != signature:
            raise ValueError("Mixed baseline sources in " + group)
        for key, row in info["placements"].items():
            role = row["role"]
            source = None
            if role in ("retained", "exterior"):
                source = building(key)
                if source is not None and source not in info["hide"]:
                    raise ValueError((group, key, source))
                if group != "retained" and role == "retained" and (
                    key in remaining or source in sharedc2.HIDE
                ):
                    continue
            if key in selected:
                old_group = selected[key]
                old = data[old_group]["placements"][key]
                if keep[old_group][key] != source or any(
                    old[f] != row[f] for f in ("mesh", "xyz_cm", "scale", "rotation")
                ):
                    raise ValueError("Mismatched transforms or owners for " + key)
                if role == "retained" and old["role"] == "exterior":
                    continue
                if role == "exterior" and old["role"] == "retained":
                    del keep[old_group][key]
                elif (role == old["role"] == "retained" or {group, old_group} == {"53", "54"}):
                    if row != old or not same_shape(group, old_group, data, row["mesh"]):
                        raise ValueError("Differing repeated placement " + key)
                    continue
                else:
                    raise ValueError("Duplicate placement " + key)
            selected[key] = group
            keep[group][key] = source

    for owner, live in published.items():
        key = "Building_" + owner[5:]
        if keep[selected[key]][key] != live:
            raise ValueError("Missing published owner " + owner)
    if "Building_2319951" in selected or "SM_Keep_C320_building_provisional_block_0" in expected:
        raise ValueError("Unexpected edit to separate provisional owner 2319951")
    if {live for group in keep.values() for live in group.values() if live} != expected:
        raise ValueError("Missing replacement for an affected mesh")
    if set(data["retained"]["placements"]) != {
        row["id"] for module in (regional, sharedc2) for row in module.placements()
    }:
        raise ValueError("Stale shared remainder")
    return dict(input_sha=signature, hide=sorted(expected),
                groups=[dict(path=k, keep=v) for k, v in keep.items()])


def same_shape(left, right, data, mesh):
    """Compare the bytes as material and triangle offsets vary by group."""
    def parts(group):
        with (OUT / group / "shapes.bin").open("rb") as stream:
            for material, offset, count in data[group]["bodies"].get(mesh, ()):
                stream.seek(offset)
                yield material, stream.read(count * 3 * 8 * 4)

    return list(parts(left)) == list(parts(right))


def digest(value):
    raw = json.dumps(value, sort_keys=True, separators=(",", ":")).encode()
    return hashlib.sha256(raw).hexdigest()


def verify(data, result):
    # The review selected fewer cameras. Match every non-camera field.
    approved = {key: {k: v for k, v in data[key].items() if k != "views"}
                for key, job in jobs().items() if job}
    if digest(approved) != PREVIEWS:
        raise ValueError("Expansion inputs diverged from the final street pass")
    other = {k: data[k] for k in ("hanover", "charles", "retained")}
    other["owners"] = {k: read(OUT / k / "owners.json") for k in approved}
    other["index"] = result
    if digest(other) != INSTALL:
        raise ValueError("Downtown inputs, ownership or placement map changed")
    for group, info in data.items():
        with (OUT / group / "shapes.bin").open("rb") as stream:
            if hashlib.file_digest(stream, "sha256").hexdigest() != info["geometry_sha"]:
                raise ValueError("Changed geometry for " + group)


def index():
    compare = city()
    signature = compare.signature()
    data = {key: read(OUT / key / "inputs.json") for key in jobs()}
    owners = {}
    for group, job in jobs().items():
        if job:
            for batch, keys in read(OUT / group / "owners.json").items():
                for key in keys:
                    if key in owners:
                        raise ValueError("Repeated Regional02 cut " + key)
                    owners[key] = batch
    result = reconcile(compare, data, owners, signature)
    verify(data, result)
    compare.write(OUT / "index.json", result)
    print(len(result["hide"]), "hidden meshes,", len(owners), "regional cuts,",
          sum(len(g["keep"]) for g in result["groups"]), "placements")


if __name__ == "__main__":
    if sys.argv[1:] == ["--verify"]:
        verify({k: read(OUT / k / "inputs.json") for k in (*jobs(), "retained")},
               read(OUT / "index.json"))
        print("Verified the expansion previews, approved owner cuts and geometry.")
    elif len(sys.argv) > 1:
        generate(*sys.argv[1:])
    else:
        collect()
        index()
