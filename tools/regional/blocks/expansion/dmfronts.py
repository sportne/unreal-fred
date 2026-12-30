"""Block DM near Littlepage."""

from . import dmpublic
from .districtfronts import (
    District,
    cornice,
    house,
    secondary,
)
from .fronts import CREAM, MIST, Design, h
from .westfronts import canopy, mechanical, walls

PROTECTED = ()
PORCHES = {2309285: (0, 0, "Zinc"), 2309328: (2, 2, "Zinc")}
PLANS = {
    **secondary((2309310, 2309316, 2309317, 2309325, 2309331, 2309333)),
    2309300: Design(
        CREAM,
        1,
        1,
        7,
        3,
        "Membrane",
        "Sash",
        raise_eave=0.989,
        storefront=True,
        extra={0: (5, None), 2: (5, None)},
    ),
    2309312: Design("Whitewash", 1, 3, 3, None, "Zinc", align=3),
    2309326: house(2, MIST, align=1, stories=1),
    2309332: house(0, CREAM, bays=5, align=4, extra={4: (1, None), 5: (1, None)}),
    2309342: house(7, MIST, align=7, cross=True),
    2309349: house(9, "Whitewash", align=9, cross=True),
    2309358: house(7, CREAM, align=7, fold="hip", extra={6: (4, None)}),
}


class Littlepage(District):
    def build(self, key):
        mesh, panels = super().build(key)
        i = int(key[5:])
        if i in PLANS:
            d = PLANS[i]
            p = walls(self.site(i))[d.front]
            z = self.grade(p, p.w / 2) + d.floors * 3.35 + 0.12 + d.raise_eave
        if i == 2309285:
            # Open fuel island. Center the two piers on opposite sides
            # of the equipment and align the metal lip to the survey.
            p = walls(self.site(i))[0]
            x = p.w / 2
            z = self.grade(p, x) + 3.06
            j = h.Timber(mesh, p)
            for w in walls(self.site(i)):
                h.Timber(mesh, w).box(
                    "Ivory", 0, w.w, z - 0.153, z + 0.317, 0.06, -0.113
                )
            for t in (x - 1.835, x, x + 1.835):
                j.box(
                    "Flashing",
                    t - 0.093,
                    t + 0.093,
                    z + 0.171,
                    z + 0.266,
                    -0.124,
                    -p.w + 0.155,
                )
            center = -3.734
            grade = self.grade(p, x, center)
            j.box(
                "Stone",
                x - 2.56,
                x + 2.56,
                grade - 0.371,
                grade + 0.087,
                center + 0.668,
                center - 0.668,
            )
            for t in (x - 1.901, x + 1.901):
                j.box(
                    "Ivory",
                    t - 0.235,
                    t + 0.235,
                    grade + 0.061,
                    z + 0.034,
                    center + 0.271,
                    center - 0.271,
                )
            j.box(
                "Sash",
                x - 1.254,
                x + 1.254,
                grade + 0.059,
                grade + 1.643,
                center + 0.417,
                center - 0.417,
            )
            for k in (-1, 1):
                for t in (x - 0.622, x + 0.622):
                    j.box(
                        "Zinc",
                        t - 0.414,
                        t + 0.414,
                        grade + 0.561,
                        grade + 1.472,
                        k * -0.445 + center + 0.044,
                        k * -0.445 + center - 0.044,
                    )
        if i == 2309300:
            mechanical(
                mesh, [(916.34, 681.33, 1.489), (920.68, 686.72, 1.348)], z + 0.32
            )
            cornice(mesh, self.site(i), d, self.grade(p, p.w / 2) + 0.32, levels=False)
            canopy(
                mesh, p, z - 0.731, "Sash", 2.417, p.w * 0.5 - 3.412, p.w * 0.5 + 3.412
            )

        return mesh, panels


group = Littlepage(
    "DM",
    dmpublic,
    PLANS,
    porches=PORCHES,
    protected=PROTECTED,
    porch_ids=(2309342, 2309349, 2309358),
)
HIDE = ()
BLOCKS = {group.label: tuple(int(k[5:]) for k in group.targets)}
TARGETS = group.targets
sources, placements, geometry = group.sources, group.placements, group.geometry
panels, entrances = group.panels, group.entrances
