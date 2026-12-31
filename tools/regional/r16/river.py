"""R16 river art inputs. Rebuild from the published C1, C2 and C3 water batches."""
from hashlib import sha256
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[3]
OUT = ROOT / "Saved/R16/river"
DEST = "/Game/World/Regional/StreetFinish"
GROUND = "/Game/RegionalGround/M_GroundPage"
WATER = DEST + "/M_R16_River"
SOURCE = "/Game/World/C3/Materials/M_WP_C3_water_13dbe81278c71b00"
OLD = {GROUND: "3710e5358c9971d37c59da8eb62f3e955a1d126c7959a0427c5af26d462ea631",
       SOURCE: "37f8341571eeb88bcb052c100b47382c4b242e2af61c8f9a66f9bbea6cb6eed6"}
PUBLISHED = "6f1eee6d3f528c986536edc5f9d2ce8cbc245ff84a305c7b7aaba06f2a40d16c"
SIZES = {"Shore": (4096, 1024), "Ripples": (512, 512)}
IDS = {
    "1": "906c5843c9503444", "2": "2b76874bdb272047", "304": "972068626fb67a0e",
    "309": "ed00a72d550fea3a", "310": "0f7f7a66e5c4c255", "315": "c1bce75d1bd6f177",
    "319": "2fe7d5cb0cf928f3", "320": "e0ab728a8e86a15a", "321": "99577df04c583486",
    "324": "ea882a17fdb091fa", "325": "5c34bfaa8c07145a", "326": "c6e17cecac718f9e",
}


def mesh(tile):
    folder = {"1": "WilliamPilot", "2": "C2"}.get(tile, "C3/C" + tile)
    return f"/Game/World/{folder}/Meshes/SM_WP_C{tile}_water_pass_{IDS[tile]}"


def source(name):
    return OUT / f"T_R16_{name}.png"


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def geometry():
    h = sha256()
    for tile in IDS:
        folder = ROOT / f"Saved/phase4c/c{tile[0]}/blender/publish"
        if len(tile) > 1:
            folder /= "C" + tile
        data = json.loads((folder / "current.json").read_bytes())
        batch, = [x for x in data["meshes"] if x["kind"] == "water"]
        instance, = [x for x in data["instances"] if x["mesh"] == batch["name"]]
        h.update(json.dumps([batch, instance], sort_keys=True).encode())
        assert batch["name"] == f"SM_WP_C{tile}_water_pass" and not instance["yaw"]
        assert not batch["collision"]
        yield batch, instance["position"]
    assert h.hexdigest() == PUBLISHED


def atlas(xy):
    # East and south in metres. The river lies diagonally across the city.
    return (xy @ np.array([[.75, -.66], [.66, .75]]) + [6144, 1280]) / 3.


def shore():
    size = SIZES["Shore"]
    canvas = Image.new("L", tuple(i * 4 for i in size))
    draw = ImageDraw.Draw(canvas)
    for batch, pivot in geometry():
        xy = (np.asarray(batch["vertices"]) + pivot)[:, :2] * [1, -1]
        uv = atlas(xy)
        assert (uv > 24).all() and (uv < np.array(size) - 24).all()
        points = (uv * 4).astype(int)
        for tri in points[np.asarray(batch["faces"])]:
            draw.polygon(tri.flatten().tolist(), fill=255)
    # Blur the union. The triangular response peaks at half coverage on
    # either bank and does not treat internal tile edges as shorelines.
    def read(im, x, y):
        return im.getpixel(tuple(atlas(np.array([x, y])).astype(int)))
    mask = canvas.resize(size, Image.Resampling.BOX)
    assert read(mask, 123, -150) > 220 and read(mask, 215, -200) > 220
    assert read(mask, 95, -150) < 20 and read(mask, 170, -100) < 20
    def band(radius):
        return mask.filter(ImageFilter.GaussianBlur(radius)).point([min(i, 255-i)*2 for i in range(256)])
    narrow, wide = band(1.15), band(4.8)
    assert read(narrow, 110, -150) > 85 and read(narrow, 123, -150) < 25
    # Long uneven streaks along the reach remain visible above the roofs
    # after the fine waves have averaged out in the lower mips.
    rng = np.random.default_rng(1601)
    current = np.full(size[::-1], 128, dtype="float32")
    for pitch, contrast in ((55, 30), (19, 24), (6, 16), (2, 10)):
        field = rng.standard_normal((size[1]*2//pitch, size[0]//pitch), dtype="float32")
        current += contrast*np.asarray(Image.fromarray(field).resize(size, Image.Resampling.BICUBIC))
    flow = Image.fromarray(current.clip(0, 255).astype("uint8"))
    return Image.merge("RGB", (narrow, wide, flow))


def ripples():
    # Band-limited periodic noise. Derive both slopes from one continuous
    # height field so individual wavelets have coherent highlights.
    rng = np.random.default_rng(1627)
    y, x = np.meshgrid(np.fft.fftfreq(512)*512, np.fft.fftfreq(512)*512, indexing="ij")
    def cloud(a, b, angle):
        u = (x + angle*y)/a
        v = (y - angle*x)/b
        field = np.fft.ifft2(np.fft.fft2(rng.standard_normal(x.shape)) * np.exp(-u*u-v*v)).real
        return (field-field.mean()) / field.std()
    h = cloud(52, 13, .27) + .32*cloud(88, 30, -.36) + .28*cloud(22, 8, .7)
    dx, dy = [np.roll(h, -1, axis=i) - np.roll(h, 1, axis=i) for i in (1, 0)]
    broad = cloud(5, 7, .33) + .68*cloud(14, 9, -.9) + .48*cloud(34, 30, .4) + .27*cloud(97, 84, .15)
    packed = np.stack([dx/dx.std(), dy/dx.std(), broad/broad.std()], axis=-1)
    return Image.fromarray(np.clip(128+packed*44, 0, 255).round().astype("uint8"))


if __name__ == "__main__":
    sys.path.insert(0, str(ROOT / "Saved/regional-rollout/R9/sites/lib"))
    import numpy as np
    from PIL import Image, ImageDraw, ImageFilter
    OUT.mkdir(parents=True, exist_ok=True)
    for name, make in (("Shore", shore), ("Ripples", ripples)):
        image = make()
        assert image.size == SIZES[name]
        image.save(source(name))
        print(name, digest(source(name)))
