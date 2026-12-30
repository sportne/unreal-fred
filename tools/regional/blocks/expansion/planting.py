"""Shared planting transfers in the street grid, including islands within paving."""

from functools import cache, cached_property
from importlib import import_module

from .plants import HERE, Planting, kit, low, np, sh, yard_limits


class Garden(Planting):
    """Fit irregular grounds and set tangent sections along curved borders."""

    @cached_property
    def clearing(self):
        # Large outlying loops contain entire wooded hills. Estimate the mown
        # edge from building outlines and a narrow verge along the road reserve.
        # Keep the underlying terrain and all existing trees beyond that edge.
        from .houses import footprint

        if self.data.get("managed"):
            # The original terrain carries the canal towpath and office apron.
            # Restrict sod to the particular residential yards along their edges.
            return sh.union_all([sh.Polygon(ring) for ring in self.data["managed"]])
        grid = self.public.GRID
        owners = self.data.get("garden_owners", self.data["reserve"])
        homes = sh.union_all([footprint(f"VGIN:{owner}") for owner in owners])
        yards = homes.buffer(self.data["garden_depth"], quad_segs=3)
        streets = self.public.DATA["streets"]
        partial = any(isinstance(ids[-1], dict) for ids in streets.values())
        if not self.data.get("wooded_verge"):
            centerline = self.public.district().boundary
            if partial:
                # An ownership boundary can close behind buildings or along
                # the railway. Only actual street links have a grass verge.
                from blocks.district import loops

                chains = []
                for key, points in loops(streets):
                    last = streets[key][-1]
                    if isinstance(last, dict):
                        points = points[: -1 - len(last["close_xy"])]
                    chains.append(sh.LineString(points))
                centerline = sh.union_all(chains)
            road = centerline.buffer(11, quad_segs=3)
            yards = road.union(yards)
        area = sh.transform(yards, lambda xy: xy @ grid.T)
        # Quad and field extents come from the campus plan. The usual
        # paving and structure cuts still apply inside these polygons.
        for ring in self.data.get("commons", []):
            area = area.union(sh.Polygon(ring))
        if partial:
            # Match the public plan's limit of work. Keep original ground
            # at trees in the unmodelled setback behind the final row.
            perimeter = sh.transform(self.public.district(), lambda xy: xy @ grid.T)
            area &= perimeter.buffer(
                -self.public.DATA["lawn"]["inset"], join_style="mitre"
            )
        return area

    @cached_property
    def substrate(self):
        # Some older internal lanes cut across the modern parcel polygon.
        return sh.union_all(self.public.footprints("ground")).buffer(-0.015)

    def lawns(self):
        for name, area, evidence, clusters in super().lawns():
            if self.data.get("garden_depth") or self.data.get("managed"):
                area = area.intersection(self.clearing)
            if self.data.get("grounds"):
                area = area.intersection(self.public.green())
                # Cul-de-sac centers sit within the street reserve, beyond
                # the perimeter walks. Match the facets of their paved rings.
                for x, y, radius in self.data["lawns"][name].get("circles", []):
                    area = area.union(sh.Point(x, y).buffer(radius, quad_segs=7))
                if self.data["grounds"] == "terrain":
                    area = area.intersection(self.substrate)
            yield name, area, evidence, clusters

    def lawn(self, name, area, evidence, clusters):
        bed = super().lawn(name, area, evidence, clusters)
        # Intersections along nearly coincident curb and lot edges can
        # collapse at float32 precision. Keep larger defects test-visible.
        faces = bed.parts[kit.SOD]
        p = np.asarray([xyz for xyz, _, _ in faces])
        f = p.astype("<f4")
        normal = np.cross(f[:, 1] - f[:, 0], f[:, 2] - f[:, 0])
        for i in np.flatnonzero(normal[:, 2] >= 0)[::-1]:
            a, b, c = p[i]
            # Long court edges can lose several square millimetres to
            # rounding. Drop only slivers narrower than two float32 steps.
            longest = max(
                np.linalg.norm(b - a), np.linalg.norm(c - a), np.linalg.norm(b - c)
            )
            precision = np.spacing(np.abs(f[i]).max())
            if np.linalg.norm(np.cross(b - a, c - a)) < max(
                0.02, 2 * precision * longest
            ):
                del faces[i]
        if self.data.get("open_turf"):
            # Keep the sod instance. Bias its grain off the street axes and
            # vary tone gently at two scales across the exposed park lawns.
            uv = np.asarray([face[1] for face in faces]) @ [[0.64, 0.31], [-0.31, 0.64]]
            phase = np.sin(uv[..., ::-1] * [0.53, 0.39])
            wave = np.sin(uv[..., :1] * 0.16 + uv[..., 1:] * 0.23)
            rgb = (0.83 + 0.07 * phase.mean(axis=2, keepdims=True) + 0.04 * wave) * [
                1,
                0.97,
                0.99,
            ]
            if self.data["open_turf"] == "soft":
                if self.data.get("muted"):
                    # Longer, warmer shade variation beside established groves.
                    rgb *= (0.78 + 0.07 * wave) * [1.0, 0.94, 1.08]
                # Warmer, less saturated turf at the ends of paving and
                # below eaves. Keep the same grade, UV continuity and roots.
                xy = np.asarray([face[0] for face in faces])[:, :, :2]
                points = sh.points((xy / [100, -100] + bed.xy).reshape(-1, 2))
                boundaries = sh.STRtree(sh.get_parts(bed.shape.boundary))
                indices, distances = boundaries.query_nearest(
                    points, return_distance=True, all_matches=False
                )
                ordered = np.empty(len(points))
                ordered[indices[0]] = distances
                edge = np.clip(1 - ordered.reshape(*xy.shape[:2], 1) / 1.1, 0, 1)
                rgb *= 1 - edge * [0.06, 0.20, 0.04]
                rgb *= self.data.get("turf_tint", 1)
            grain_uv = uv + 0.29 * phase + 0.13 * wave
            if amount := self.data.get("turf_warp"):
                # Two continuous shears vary the direction without changing
                # local texel area. Share UVs at every triangle boundary.
                x, y = grain_uv[..., 0], grain_uv[..., 1]
                x += amount * (1.08 * np.sin(0.39 * y) + 0.23 * np.cos(0.91 * y))
                y += amount * (0.96 * np.cos(0.43 * x) + 0.22 * np.sin(0.85 * x))
            faces[:] = [
                (face[0], grain, color)
                for face, grain, color in zip(
                    faces,
                    grain_uv.tolist(),
                    rgb.tolist(),
                    strict=True,
                )
            ]
        for j, (u, v, r, start, step, count, width, height) in enumerate(
            self.data["lawns"][name].get("arcs", [])
        ):
            span = 2 * r * np.tan(np.radians(abs(step) / 2)) * 1.32
            for i in range(count):
                angle = start + i * step
                a = np.radians(angle)
                center = (u + r * np.cos(a), v + r * np.sin(a))
                bed.plant(
                    f"arc{j}_{i}",
                    center,
                    low.HEDGE,
                    (span, width, height),
                    90 - angle,
                    0.008,
                )
        return bed


def planting(label):
    prefix = label.lower()
    site = import_module(f".{prefix}public", __package__)
    data = kit.load(HERE / f"{prefix}plants.json")
    if (len(label), label) >= (2, "EY"):
        data.setdefault("muted", True)
        data.setdefault("turf_warp", 1)

    @cache
    def clear():
        islands = [
            sh.box(*box)
            for name in data.get("islands", [])
            for box in data["lawns"][name]["boxes"]
        ]
        extra = [
            builder()
            for key, builder in (
                ("park", site.park),
                ("circle", site.circle),
                ("pools", site.terrace),
            )
            if key in site.DATA
        ]
        if data.get("approaches"):
            extra.extend(sh.box(*bounds) for bounds in site.DATA.get("reserved", []))
        for yard in site.DATA["yards"].values():
            if "octagon" in yard:
                u, v, radius = yard["octagon"]
                extra.append(sh.Point(u, v).buffer(radius, quad_segs=2))
        # EP/ER preserve the adopted Elm footprint and Germania placement
        # envelopes, including a margin for eaves and rear decks.
        extra.extend(sh.Polygon(ring) for ring in data.get("preserve", []))
        if data.get("retained_batches"):
            from .southfronts import pivot, publication

            for owner in data["retained_batches"]:
                batch, faces = publication()[0][f"VGIN:{owner}"]
                origin = np.array(pivot(batch)[:2]) / [100, -100]
                points = np.asarray([p[:2] for _, tri, _ in faces for p in tri])
                envelope = sh.MultiPoint((points + origin) @ site.GRID.T).convex_hull
                extra.append(envelope.buffer(0.75))
        if data.get("published"):
            from .southfronts import parts

            for owner in data["published"]:
                for shape in parts(owner):
                    extra.append(
                        sh.transform(shape, lambda xy: xy @ site.GRID.T).buffer(
                            0.60, join_style="mitre"
                        )
                    )
        if data.get("reserve"):
            from .houses import footprint

            for owner in data["reserve"]:
                shape = footprint(f"VGIN:{owner}")
                extra.append(
                    sh.transform(shape, lambda xy: xy @ site.GRID.T).buffer(
                        0.60, join_style="mitre"
                    )
                )
        if data.get("grounds") == "terrain":
            # green() already subtracts the exact paving, including its wells.
            return sh.union_all(extra)
        return yard_limits(site, *extra).difference(sh.union_all(islands))

    return Garden(site, data, clear)
