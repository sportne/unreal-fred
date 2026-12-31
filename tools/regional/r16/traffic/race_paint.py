"""Continue US 1 paint through the former Race leg.

VDOT's August 2022 Fall Hill overview shows a continuous divider and
four through lanes here. Widths and dash spacing are model estimates.
Run after ue_connections.py lines_read, using the original finish.
"""
from hashlib import sha256
import json

from network import ROOT, np, roads, sh, unit
from ramp import load
from ramp_build import world
from ramp_cut import save


WORK = ROOT / "Saved/R16Connections/lines"
KEY = "Finish_X95Y95"
LINKS = (353697, 353708)


def asphalt():
    links, _, mesh, ext = roads.sources()
    south, north = (links[i]["xy"] for i in LINKS)
    assert south[0] == north[-1] == links[353710]["xy"][-1]
    origin = np.array(south[0])
    u, v = unit(origin - south[1])
    axes = np.array([[u, v], [-v, u]])
    name = "SM_WP_C320_road_block"
    index = json.loads(roads.checked("Saved/regional-rollout/R2-test/mesh_map.json", roads.INDEX))
    pin = index[name]
    assert sha256((ROOT / pin["package"]).read_bytes()).hexdigest() == pin["installed_sha256"]
    for i in LINKS:
        owner, = links[i]["owners"]
        assert owner["mesh"] == name and links[i]["width"] == 13.411
    return origin, axes, np.concatenate([roads.support(i, links[i], mesh, ext) for i in LINKS])


def infill(st, side, yellow):
    # Measure the two facing end caps, including split vertices inside
    # the pair of yellow lines. Work in metres north along US 1.
    xy = st.reshape(-1, 2)
    offset, width = (.112, .11) if yellow else (13.411/4, .12)
    band = xy[abs(xy[:, 1] - side*offset) < .07]
    ends = []
    for sign in (-1, 1):
        arm = band[band[:, 0]*sign > 0]
        tip = abs(arm[:, 0]).min()
        if yellow:
            assert abs(tip-10.7055) < .001
        else:
            assert 13.49 < tip < 14.67
        edge = arm[abs(arm[:, 0]) < tip+.0001]
        span = edge[[edge[:, 1].argmin(), edge[:, 1].argmax()]]
        assert abs(np.linalg.norm(span[0]-span[1])-width) < .00002
        ends.append(span)
    a, b = ends
    if yellow:
        yield sh.Polygon(np.vstack([a, b[::-1]]))
    else:
        # Two full dashes share the remaining distance equally with
        # the adjoining marks, whose phases were set independently.
        length = np.linalg.norm((b-a).mean(0))
        gap = (length - 2*roads.DASH)/3
        for start in (gap, 2*gap + roads.DASH):
            line = a + (b-a)*start/length
            end = a + (b-a)*(start + roads.DASH)/length
            yield sh.Polygon(np.vstack([line, end[::-1]]))


def build():
    spec, old = load(KEY, WORK/"input")
    assert spec["sha256"] == "9286e7309e850c3f3b67c4ac592f8965463c859c12ade863d2e1e17dc2036efa"
    assert spec["labels"] == [roads.WHITE, "/Game/World/Regional/StreetFinish/MI_R16_Center"]
    origin, axes, base = asphalt()
    st = (world(old, spec)[:, :, :2]-origin) @ axes.T
    surfaces = sh.polygons(base[:, :, :2])
    pieces = []
    for slot in (0, 1):
        mask = old["slot"] == slot
        bands = [sh.Polygon(sh.get_coordinates(p) @ axes + origin)
                 for side in (-1, 1) for p in infill(st[mask], side, slot == 1)]
        fit = roads.fit(base, surfaces, sh.union_all(bands), roads.LIFT)
        rows = np.zeros(len(fit), dtype=old.dtype)
        rows["slot"] = slot
        rows["xyz"] = fit[:, :, :3] - spec["origin_cm"]
        rows["uv"][:, 0] = fit[:, :, 3:]
        rows["uv"][:, 2] = (0., .84)
        pieces.append(rows)
    # Quantization of the original caps can shift a draped split by
    # a fraction of a millimetre. Weld those vertices to the readback.
    yellow = pieces[1]["xyz"]
    caps = old["xyz"][(old["slot"] == 1)[:, None] & (abs(st[:, :, 0]) < 10.706)
                      & (abs(st[:, :, 1]) < .18)]
    for point in caps:
        hit = np.linalg.norm(yellow - point, axis=2) < .002
        assert hit.any()
        yellow[hit] = point
    faces = np.concatenate(pieces)
    a, b, c = faces["xyz"].astype(float).transpose(1, 0, 2)
    normal = np.cross(c-a, b-a)
    assert normal[:, 2].min() > .002
    faces["normal"] = (normal/np.linalg.norm(normal, axis=1)[:, None])[:, None]
    return spec, faces


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Enable assertions")
    folder = WORK / "output"
    if folder.exists() and any(folder.iterdir()):
        raise FileExistsError(f"Refusing to overwrite {folder}")
    spec, faces = build()
    save(folder, KEY, spec, np.empty(0, "<i4"), faces)
    print(f"{KEY} US 1 paint: {len(faces)} added faces")
