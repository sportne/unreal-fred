"""Tiny PIL map renderer in the local frame (east right, north up)."""
import common  # noqa: F401  (sets local package path)
import shapely as sh
from PIL import Image, ImageDraw, ImageFont

from common import np


class Map:
    def __init__(self, bounds, px_per_m=0.25, bg=(245, 245, 240)):
        self.x0, self.y0, self.x1, self.y1 = bounds
        self.s = px_per_m
        self.W = int((self.x1 - self.x0) * px_per_m)
        self.H = int((self.y1 - self.y0) * px_per_m)
        self.im = Image.new("RGB", (self.W, self.H), bg)
        self.d = ImageDraw.Draw(self.im, "RGBA")
        try:
            self.font = ImageFont.truetype("arial.ttf", max(11, int(14 * min(1.5, px_per_m * 4))))
            self.small = ImageFont.truetype("arial.ttf", 11)
        except OSError:
            self.font = self.small = ImageFont.load_default()

    def px(self, xy):
        a = np.asarray(xy, float).reshape(-1, 2)
        return [((x - self.x0) * self.s, (self.y1 - y) * self.s) for x, y in a]

    def raster(self, rgb):
        """rgb: HxWx3 uint8 aligned to this map's bounds."""
        im = Image.fromarray(rgb).resize((self.W, self.H), Image.BILINEAR)
        self.im.paste(im)
        self.d = ImageDraw.Draw(self.im, "RGBA")

    def geom(self, g, fill=None, outline=None, width=1, r=3):
        if g is None or g.is_empty:
            return
        for p in sh.get_parts(g):
            t = p.geom_type
            if t == "Polygon":
                ext = self.px(p.exterior.coords)
                if fill is not None and len(ext) > 2:
                    if p.interiors:
                        # draw holes by masking
                        mask = Image.new("L", (self.W, self.H), 0)
                        md = ImageDraw.Draw(mask)
                        md.polygon(ext, fill=255)
                        for h in p.interiors:
                            md.polygon(self.px(h.coords), fill=0)
                        layer = Image.new("RGBA", (self.W, self.H), fill if len(fill) == 4 else (*fill, 255))
                        self.im.paste(layer, (0, 0), Image.fromarray((np.array(mask) * ((fill[3] if len(fill) == 4 else 255) / 255)).astype(np.uint8)))
                        self.d = ImageDraw.Draw(self.im, "RGBA")
                    else:
                        self.d.polygon(ext, fill=fill)
                if outline is not None:
                    self.d.line(ext, fill=outline, width=width)
                    for h in p.interiors:
                        self.d.line(self.px(h.coords), fill=outline, width=width)
            elif t == "LineString":
                self.d.line(self.px(p.coords), fill=outline or fill, width=width)
            elif t == "Point":
                (x, y), = self.px(p.coords)
                self.d.ellipse([x - r, y - r, x + r, y + r], fill=fill, outline=outline)
            else:
                self.geom(p, fill, outline, width, r)

    def text(self, xy, s, fill=(0, 0, 0), font=None, anchor="lm", halo=True):
        (x, y), = self.px(xy)
        f = font or self.font
        if halo:
            for dx in (-1, 0, 1):
                for dy in (-1, 0, 1):
                    self.d.text((x + dx, y + dy), s, fill=(255, 255, 255, 220), font=f, anchor=anchor)
        self.d.text((x, y), s, fill=fill, font=f, anchor=anchor)

    def save(self, path):
        self.im.save(path)


def hillshade(z, cell, az=315, alt=45, zf=2.0):
    gy, gx = np.gradient(np.nan_to_num(z, nan=np.nanmin(z)), cell)
    slope = np.arctan(zf * np.hypot(gx, gy))
    aspect = np.arctan2(-gx, gy)
    a, b = np.radians(az), np.radians(alt)
    hs = np.sin(b) * np.cos(slope) + np.cos(b) * np.sin(slope) * np.cos(a - aspect)
    return np.clip(hs, 0, 1)
