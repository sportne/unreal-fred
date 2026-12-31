"""Placement policy for promoting the reviewed MarketStreets Crown release."""
from hashlib import sha256
import json
from pathlib import Path

if __package__:
    from . import square_banners as cloth
else:
    import square_banners as cloth

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
SOURCE = ROOT / "tools/phase4a"
OUT = ROOT / "Saved/R16/square"
MAIN = "/Game/MarketSquare/L_MarketSquare_Main"
CITY = "/Game/World/Regional/L_RegionalStream"
OWNER = "/Game/__ExternalActors__/World/Regional/L_RegionalStream/9/T4/S3JRNUJDCOJVTMW7NL8DPV"
TAG = "Square16_"
PINS = {
    MAIN: "639efe495f97aa4afd38e45fda2e6b73759fe619f28527b444ec1647d1115498",
    OWNER: "b60a76778a2b59bb9ecf056edb813a6e4238b2c10b970411169f24dab35c1e95",
    cloth.PALETTE: "1e576d39d5ff9cb45cb7cfe168d314d20e11408f7cb4176884d8eac380d06c35",
}
CROWN = "69f6214b7ae5e04cd2f5bd6ac57131720e1afcef6cc421d84db006c804b47985"
# Published 4A package and verified R16 distance levels, respectively.
PROP_LEVELS = {
    "/Game/Streetscape/SM_Fred_StreetTree": (
        "89869db506c4de2c984770730d152d14dd42eb204bcb89b506da80f8c16797e4",
        "25617101e097ab39fb9fc000369d979d3648e7cdde30b7573ae7725594546421"),
    "/Game/Streetscape/SM_Fred_BroadTree": (
        "9a8acf52c107b1cc6f04dff9bae7409eb1feab771e7eb2b3b34bfa8ba53b8888",
        "487c12d44f53620047105ae0d667fe3d436f050f12e398f7cc308588a98d3ee2"),
    "/Game/Streetscape/SM_Fred_CurbLantern": (
        "e83a798c5cfe421e9293bbb495c01e23ecf3313a5862bfd191ba3345c558c95c",
        "7f5c461a8db1465d7ad58f9c5cbe03ca8026119aaa044abf788cbfb92ea4554f"),
}


def file(package):
    path = ROOT / "Content" / (package[6:] + (".umap" if package == MAIN else ".uasset"))
    assert package.startswith("/Game/") and path.resolve() == path
    return path


def sha(path):
    return sha256(path.read_bytes()).hexdigest()


def signed(package, original, actual):
    if package in PROP_LEVELS:
        before, after = PROP_LEVELS[package]
        return original == before and actual in (before, after)
    if actual == original:
        return True
    if __package__:
        from . import light_pins
    else:
        import light_pins
    return light_pins.matches(package, original, actual)


def published(actual):
    originals = read("published")["packages"]
    assert originals.keys() == actual.keys()
    for name, digest in originals.items():
        assert signed("/Game/Streetscape/" + Path(name).stem, digest, actual[name]), name


def needs_install(package, count, digest, apply):
    if package not in (MAIN, OWNER):
        raise ValueError(package)
    if count == 298:
        return False  # Verify every component against the reviewed source.
    if count != 1 or not apply or digest != PINS[package]:
        raise ValueError(f"Unknown or partial M_Junction in {package}, {count} components, {digest}")
    return True


def digest(obj):
    return sha256(json.dumps(obj, sort_keys=True, allow_nan=False).encode()).hexdigest()


def read(name):
    return json.loads((SOURCE / (name + ".json")).read_bytes())


def retained(actors):
    """Pinned against both pre-R16 maps. Exclude light actors and new components."""
    keys = ("asset", "location", "rotation", "scale", "materials", "profile", "visible", "hide")
    rows = {}
    for name, actor in actors.items():
        if not name.startswith(("MSG_", "MSI_", "M_", "L_", "BP_922_", "BP_OldTownHall_")):
            continue
        rows[name] = {}
        for key, item in actor["components"].items():
            data = [item[field] for field in keys]
            for i in (1, 2, 3):
                data[i] = [round(n, 4) or 0 for n in data[i]]
            rows[name][key] = data
    assert len(rows) == 69 and sum(k.startswith(("MSI_", "MSG_")) for k in rows) == 41
    return digest(rows)


def banners(rows):
    standards = {r["id"]: r for r in rows if r["mesh"] == "SM_Fred_BannerStandard"}
    assert len(standards) == len(cloth.ORDER)
    for i, style in enumerate(cloth.ORDER, 1):
        key = f"N15_AC_{i:03}"
        row = standards[key]
        assert row["yaw"] == 180 and row["scale"] == [1, 1, 1] and row["position"][1] == 37.88
        yield key + "_Cloth", key, f"{cloth.DEST}/SM_AlleyBanner_{style}"


def ranges(rows):
    """All attachments inherit the distance of their support. Units are cm."""
    by_id = {row["id"]: row for row in rows}
    assert len(rows) == len(by_id) == 220
    result = {}
    for name, row in by_id.items():
        seen = set()
        while "host" in row:
            assert row["id"] not in seen
            seen.add(row["id"])
            row = by_id[row["host"]]
        prefix = row["id"].split("_")[0]
        if prefix in ("M01", "M02", "M03", "M04"):
            distance = 55000
        elif prefix in ("T01", "T02", "L01", "L02", "N15", "S01", "U11"):
            distance = 40000
        else:
            distance = 20000
        result[name] = distance
        for field, suffix in (("proxy", "_Block"), ("proxy2", "_Block2")):
            if field in by_id[name]:
                result[name + suffix] = 0
    for key, host, _ in banners(rows):
        result[key] = result[host]
    assert len(result) == 297 and set(read("installed")["actors"]) <= result.keys()
    return result
