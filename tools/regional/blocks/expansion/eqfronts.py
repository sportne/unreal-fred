"""The two parts of a plain C320 shell on the Fall Hill parking court."""

from . import eqpublic
from .districtfronts import District, cornice
from .fronts import BUFF, Design, h
from .southfronts import parts
from .westfronts import mechanical, walls

PROTECTED = ()
WINGS = {
    2320211: (
        Design(
            BUFF,
            1,
            2,
            5,
            2,
            "Membrane",
            "Sash",
            closed=(0, 4),
            full_lights=((2, 0), (2, 4)),
            raise_eave=1.36,
        ),
        Design(
            BUFF,
            4,
            6,
            7,
            None,
            "Tar",
            "Sash",
            closed=(8,),
            extra={3: (7, None), 11: (7, None)},
        ),
    ),
}


class Court(District):
    def build(self, key):
        mesh, panels = super().build(key)
        for shape, spec in zip(parts(2320211), WINGS[2320211], strict=True):
            p = walls(shape)[spec.front]
            mid = p.w / 2
            level = self.grade(p, mid)
            cornice(mesh, shape, spec, level, levels=False)
            j = h.Timber(mesh, p)
            if spec.floors == 1:
                for dx in (-2.648, 2.648):
                    x = mid + dx
                    j.box(
                        "Stone",
                        x - 0.214,
                        x + 0.214,
                        self.grade(p, x, 3.715) - 0.28,
                        level + 3.62,
                        3.929,
                        3.501,
                    )
                j.box(
                    "Ivory",
                    mid - 3.19,
                    mid + 3.19,
                    level + 3.45,
                    level + 3.96,
                    4.327,
                    -0.069,
                )
                j.box(
                    "Sash",
                    mid - 3.24,
                    mid + 3.24,
                    level + 3.93,
                    level + 4.074,
                    4.394,
                    -0.087,
                )
            else:
                mechanical(
                    mesh,
                    [(530.46, -1494.25, 1.61), (535.83, -1487.36, 1.38)],
                    level + 13.52,
                )
        return mesh, panels


group = Court("EQ", eqpublic, {}, wings=WINGS)
REGIONAL = group.ids
HIDE = ()
BLOCKS = {group.label: tuple(int(k[5:]) for k in group.targets)}
TARGETS = group.targets
sources, placements, geometry = group.sources, group.placements, group.geometry
panels, entrances = group.panels, group.entrances
