"""Block BE between Hawke and Pitt."""

from . import bepublic
from .civic import pediment
from .districtfronts import District, dormer_row, house, secondary
from .fronts import BUFF, CREAM, MIST, Design, c, h
from .jfronts import rooflights
from .nfronts import porch
from .westfronts import walls

PROTECTED = ()
PORCHES = {2312401: (0, 4, "Zinc"), 2312411: (3, 2, "Zinc")}
PLANS = {
    **secondary(
        (
            2312421,
            2312422,
            2312425,
            2312431,
            2312433,
            2312938,
            2312957,
            2312977,
            2312991,
            2312995,
            2313007,
            2313008,
            2313014,
            2313016,
            2313022,
            2313023,
            2313025,
            2313029,
            2313032,
            2313057,
            2313061,
            2313077,
        )
    ),
    2312405: house(0, MIST, cross=True, align=0),
    2312407: house(0, BUFF, fold="hip", align=0),
    2312416: house(0, CREAM, cross=True, align=0),
    2312423: house(0, "Whitewash", fold="hip", bays=5),
    2312424: Design("Whitewash", 1, 6, 4, None, "Zinc", ribbon=True),
    2312432: house(
        0,
        "Whitewash",
        "Zinc",
        bays=5,
        extra={24: (3, 1)},
        pitch=0.567,
        align=0,
        fold="hip",
    ),
    2312942: house(0, "Whitewash", extra={6: (1, 0)}, align=0, cross=True, pitch=0.583),
    2312948: Design("Whitewash", 1, 1, 3, None, "pale", ribbon=True),
    2312954: house(1, CREAM, stories=1),
    2312975: house(1, MIST, fold="hip", align=1, bays=5, gable=5.21),
    2312983: house(3, "Whitewash", cross=True, pitch=0.534),
    2312992: house(4, MIST, cross=True, bays=1),
    2313000: house(0, CREAM, bays=5, align=0, pitch=0.597, extra={1: (3, 1)}),
    2313004: house(3, MIST, cross=True),
    2313045: house(
        1,
        "Whitewash",
        door=None,
        extra={0: (3, 1), **{edge: (1, None) for edge in (3, 5, 7, 9, 11, 13, 15)}},
        align=1,
    ),
    2313048: house(2, "Whitewash", bays=1, fold="hip"),
    2313059: house(7, BUFF, "tan", bays=3),
    2313067: house(8, CREAM, fold="hip", bays=1),
    2313071: house(3, MIST),
    2313082: house(4, c.BRICK, cross=True),
    2313086: house(13, "InfillBrick", fold="hip"),
}


class Pitt(District):
    def build(self, key):
        mesh, panels = super().build(key)
        i = int(key[5:])
        if i in PLANS:
            d = PLANS[i]
            p = walls(self.site(i))[d.front]
            z = self.grade(p, p.w / 2) + d.floors * 3.35 + 0.12 + d.raise_eave
        if i == 2312975:
            porch(mesh, p, 1.527, z - 3.955, 6, "Zinc", ground=bepublic)
        if i in (2312975, 2312983):
            # Short rear covers at the edge of the open patios.
            for index in (5, 7) if i == 2312975 else (11,):
                q = walls(self.site(i))[index]
                porch(
                    mesh,
                    q,
                    2.22 if i == 2312975 else 1.833,
                    z - 3.824,
                    3,
                    "Zinc",
                    ground=bepublic,
                )
        if i == 2313045:
            # Project one roof apron across the shallow rectangular bay fronts.
            q = h.plane(c.xyz(495.087, -569.42, 0)[:2], c.xyz(508.598, -569.341, 0)[:2])
            j = h.Timber(mesh, q)
            j.box("Ivory", -0.046, q.w + 0.047, z - 0.176, z - 0.026, 0.095, -1.578)
            j.box(c.SLATE, -0.107, q.w + 0.118, z - 0.026, z + 0.112, 0.172, -1.62)
        if i == 2313071:
            rooflights(mesh, key, self, 6, 2)
        if i == 2313000:
            dormer_row(mesh, self.site(i), d, z, 4, 0.721)
        if i == 2312401:
            q = walls(self.site(i))[3]
            for x in (1.254, 4.142, q.w - 0.231):
                j = h.Timber(mesh, q)
                h.column(
                    j,
                    x,
                    -0.23,
                    self.grade(q, x, -0.23) - 0.1,
                    self.grade(walls(self.site(i))[0], 4.84) + 3.06,
                    0.137,
                )
        if i == 2312432:
            for edge, w in ((0, 7.788), (24, 6.475)):
                q = walls(self.site(i))[edge]
                pediment(mesh, q, z - 0.09, w, 2.794, 8.763, "Zinc", "Whitewash")
            h.kit.stack(mesh, 537.436, -564.229, z + 1.246, z + 7.862, 1.125)
            # Carry the shallow gallery around the full polygonal bay.
            arc = [
                (534.694, -573.372),
                (545.535, -573.485),
                (545.955, -560.288),
                (545.478, -558.934),
                (546.174, -556.675),
                (545.706, -554.068),
                (544.287, -552.058),
                (541.236, -550.399),
                (538.38, -550.914),
                (535.001, -550.858),
            ]
            path = [c.xyz(u, v, 0)[:2] for u, v in arc] + list(
                reversed([h.outline(key)[24], *h.outline(key)[:10]])
            )
            gallery = h.sh.orient_polygons(h.sh.Polygon(path))
            if not gallery.is_valid:
                raise ValueError("Check Victoria porch")
            head = z - 3.793
            for tri in h.sh.get_parts(h.sh.constrained_delaunay_triangles(gallery)):
                pts = tri.exterior.coords[:-1][:: 1 if tri.exterior.is_ccw else -1]
                c.add(mesh, "Zinc", *((*pt, head + 0.209) for pt in pts))
                c.add(mesh, "Ivory", *((*pt, head) for pt in reversed(pts)))
            for q in walls(gallery):
                c.add(
                    mesh,
                    "Ivory",
                    q.pt(0, head, 0),
                    q.pt(q.w, head, 0),
                    q.pt(q.w, head + 0.209, 0),
                    q.pt(0, head + 0.209, 0),
                )
            for u, v in [
                arc[0],
                (537.214, -573.421),
                (541.065, -573.457),
                arc[1],
                (545.699, -569.367),
                (545.827, -564.783),
                *arc[2:],
            ]:
                j = h.Timber(mesh, c.east(u, v, 0))
                h.column(
                    j,
                    0,
                    0,
                    bepublic.surface(c.xyz(u, v, 0)[:2])[0] - 0.112,
                    head,
                    0.146,
                )

        return mesh, panels


group = Pitt(
    "BE",
    bepublic,
    PLANS,
    porches=PORCHES,
    protected=PROTECTED,
    porch_ids=(2312407, 2312416, 2312983, 2312992, 2313004),
)
COURTS = (2312988, 2313005, 2313054)
REGIONAL = group.ids + COURTS
HIDE = ()
BLOCKS = {group.label: tuple(int(k[5:]) for k in group.targets)}
TARGETS = group.targets
sources, placements, geometry = group.sources, group.placements, group.geometry
panels, entrances = group.panels, group.entrances
