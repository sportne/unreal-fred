"""V. Charles and Prince Edward between Lewis and Fauquier."""

from . import vpublic
from .fronts import BLUE, CREAM, MIST, PAINT, Design, c, h
from .nfronts import porch
from .rfronts import YELLOW
from .southfronts import Charlotte
from .westfronts import east_dormers, walls

OLIVE = PAINT + "GeSage_f52e9bd7b4b50c51"
PLANS = {
    2312805: Design("Whitewash", 2, 0, 3, 1, c.SLATE, "DeepPine", shutters=True),
    2312817: Design("InfillBrick", 1, 1, 3, None, "Tar"),
    2312824: Design(CREAM, 1, 7, 2, None, "Zinc"),
    2312833: Design("Whitewash", 1, 3, 1, None, "Tar"),
    2312844: Design(MIST, 2, 0, 3, 1, c.SLATE, "Sash", shutters=True, fold="hip"),
    2312850: Design("Whitewash", 1, 0, 1, None, "Tar"),
    2312855: Design("Whitewash", 1, 1, 1, None, "Tar"),
    2312864: Design("Limewash", 1, 1, 1, None, "Tar"),
    2312872: Design(OLIVE, 2, 0, 3, 1, "pale", "Mahogany", cross=True),
    2312873: Design("Whitewash", 1, 3, 1, None, "Tar"),
    2312874: Design("Whitewash", 1, 1, 1, None, "Tar"),
    2312876: Design("Limewash", 1, 0, 2, None, "Zinc"),
    2312884: Design("Whitewash", 1, 3, 1, None, "Tar"),
    2312889: Design(BLUE, 2, 0, 5, 2, "pale", "Sash", shutters=True),
    2312892: Design(BLUE, 1, 2, 3, None, "Zinc"),
    2312895: Design("Limewash", 1, 3, 4, None, "Tar"),
    2312900: Design(YELLOW, 2, 0, 3, 1, c.SLATE, "Sash", shutters=True),
    2312908: Design("Limewash", 1, 0, 2, None, "Tar"),
    2312914: Design("Whitewash", 1, 1, 2, None, "Zinc"),
    2312923: Design(CREAM, 2, 4, 3, 1, c.SLATE, "DeepPine"),
    2312926: Design("Ivory", 1, 1, 1, None, "Tar"),
    2312928: Design(
        "Whitewash", 2, 0, 5, 2, c.SLATE, "DeepPine", shutters=True, cover=True
    ),
    2312932: Design("Whitewash", 2, 4, 3, None, c.SLATE),
    2312933: Design(c.BRICK, 1, 3, 2, 1, c.SLATE),
    2312955: Design("Whitewash", 1, 0, 1, None, "Tar"),
    2317432: Design("Whitewash", 1, 1, 2, 1, "pale"),
    2317436: Design(CREAM, 1, 1, 2, 0, c.SLATE),
    2317452: Design("Whitewash", 1, 1, 1, None, "Tar"),
    2317454: Design("Whitewash", 2, 8, 9, 4, c.SLATE, "Mahogany", extra={7: (3, 1)}),
    2317468: Design(
        c.BRICK, 2, 4, 5, 2, "pale", "Sash", fold="hip", shutters=True, cover=True
    ),
}
PORCHES = {
    2312820: (0, 4, c.SLATE),
    2312871: (0, 4, "pale"),
    2312887: (0, 4, "Zinc"),
    2312944: (6, 2, "Zinc"),
    2312961: (2, 2, c.SLATE),
    2317481: (0, 2, c.SLATE),
}
PROTECTED = (2312816, 2312946)
WINGS = {
    2312960: (
        Design("Whitewash", 1, 1, 3, None, "pale"),
        Design("Whitewash", 2, 6, 5, 2, c.SLATE, "Sash", shutters=True, cover=True),
    )
}


class Hill(Charlotte):
    def build(self, key):
        mesh, lights = super().build(key)
        owner = int(key[5:])
        if owner in (2312805, 2317454):
            edge = walls(h.footprint(key))[self.plans[owner].front]
            level = self.grade(edge, edge.w / 2)
            porch(
                mesh,
                edge,
                1.36,
                level + 2.89,
                4 if owner == 2312805 else 10,
                "DeepPine" if owner == 2312805 else c.SLATE,
                ground=vpublic,
            )
        if owner == 2312844:
            for v in (-286.12, -289.99):
                h.kit.stack(mesh, 281.17, v, 26.33, 30.08)
        if owner == 2312960:
            east_dormers(
                mesh,
                217.176,
                (-343.12, -339.12, -335.12),
                26.438,
                1.425,
                1.125,
                0.485,
                4.66,
            )
            for v in (-346.6, -332.05):
                h.kit.stack(mesh, 222.835, v, 27.61, 30.34)
        return mesh, lights


group = Hill("V", vpublic, PLANS, WINGS, PORCHES)
REGIONAL = group.ids
HIDE = ()
BLOCKS = {"V": tuple(sorted((*REGIONAL, *WINGS)))}
TARGETS = group.targets
sources, placements, geometry = group.sources, group.placements, group.geometry
panels, entrances = group.panels, group.entrances
