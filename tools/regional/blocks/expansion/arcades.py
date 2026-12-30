"""Upper canopies traced on the existing eave ring at Fall Hill and Princess Anne."""

from .districtfronts import District
from .fronts import c, h
from .westfronts import walls


class Dropoff(District):
    canopy = None

    def site(self, i):
        owner, a, b = self.canopy
        if i != owner:
            return super().site(i)
        pts = h.outline("VGIN:" + str(i))
        return h.sh.Polygon(pts[: a + 1] + pts[b:], super().site(i).interiors)

    def shelter(self, mesh, top, depth, finish, edge):
        i, a, b = self.canopy
        survey = super().site(i)
        plan = h.sh.Polygon(h.outline("VGIN:" + str(i))[a : b + 1])
        room = self.site(i)
        if (
            not plan.is_valid
            or not room.is_valid
            or (plan | room).symmetric_difference(survey).area > 0.0001
            or (plan & room).area > 0.0001
        ):
            raise ValueError("Canopy and wall do not reproduce the roof plan")
        for t in h.sh.get_parts(h.sh.constrained_delaunay_triangles(plan)):
            pts = t.exterior.coords[:-1]
            if not t.exterior.is_ccw:
                pts = pts[::-1]
            c.add(mesh, finish, *((*p, top) for p in pts))
            c.add(mesh, "Ivory", *((*p, top - depth) for p in reversed(pts)))
        for p in walls(plan):
            c.add(
                mesh,
                edge,
                *(
                    p.pt(x, z, 0)
                    for x, z in (
                        (0, top - depth),
                        (p.w, top - depth),
                        (p.w, top),
                        (0, top),
                    )
                ),
            )
        return walls(survey)

    def build(self, key):
        i = int(key[5:])
        if i == self.canopy[0]:
            return self.piece(self.site(i), self.plans[i])
        return super().build(key)
