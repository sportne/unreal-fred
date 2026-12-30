"""Historic grounds. Formal west entry, chimneys and garden pavilion."""

from . import alpublic
from .civic import pediment, steps
from .districtfronts import District, house
from .fronts import Design, c, h
from .westfronts import walls

PROTECTED = (2312763,)
PLANS = {
    2312737: house(1, c.BRICK, bays=5),
    2312747: house(1, "Ivory", stories=1),
    2312753: house(8, c.BRICK, bays=5, extra={5: (3, 1)}, fold="hip"),
    2312759: house(
        0,
        c.BRICK,
        bays=5,
        fold="hip",
        landing=0.454,
        extra={4: (1, 0)},
        raise_eave=0.287,
    ),
    2312762: Design(
        "InfillBrick", 1, 0, 5, 2, "Tar", "Sash", extra={1: (7, None)}, raise_eave=0.121
    ),
    2312783: house(1, "Ivory", stories=1, bays=1, door=None, fold="hip"),
}


class Manor(District):
    def build(self, key):
        mesh, panels = super().build(key)
        i = int(key[5:])
        d = PLANS[i]
        p = walls(self.site(i))[d.front]
        level = self.grade(p, p.w / 2)
        if i == 2312759:
            center = next(q for q in panels if q.indices == (0, 2, 0))
            steps(mesh, center, 0.746, 2.73, 3, "Ivory")
            pediment(mesh, p, center.origin[2] + 2.692, 2.897, 0.617, 0.634)
            for u in (488.712, 494.441):
                for v in (-299.13, -311.546):
                    h.kit.stack(mesh, u, v, level + 6.266, level + 11.041, 1.089)
        if i == 2312747:
            for u in (486.146, 496.352):
                j = h.Timber(mesh, c.east(u, -282.93, level))
                j.box("Whitewash", -0.371, 0.371, 3.159, 7.023, 0.42, -0.42)
                j.box("Ivory", -0.419, 0.419, 7.023, 7.204, 0.487, -0.487)
        return mesh, panels


group = Manor("AL", alpublic, PLANS, protected=PROTECTED)
HIDE = ()
BLOCKS = {group.label: tuple(int(k[5:]) for k in group.targets)}
TARGETS = group.targets
sources, placements, geometry = group.sources, group.placements, group.geometry
panels, entrances = group.panels, group.entrances
