"""Bind a signed street loop to one block's own ground, surfaces and fixtures."""

import json
from functools import cache
from importlib import import_module

from . import public
from .street import Streets, alignment, island, layout
from .yards import Yards


def block(code):
    prefix = code.lower()
    data = json.loads((public.HERE / (prefix + "street.json")).read_bytes())
    if set(data["streets"]) != {code}:
        raise ValueError("Unexpected street loop for " + code)
    ground = public.Ground(data["streets"])

    def planting():
        module = import_module("." + prefix + "plants", __package__)
        return module.lawns()

    street = Streets(data, ground, planting)
    court = Yards(street)

    @cache
    def extras():
        from . import gardens

        rows, shapes = [], {}
        if "pad" in data:
            actors, meshes = gardens.open_pad(ground, data)
            rows.extend(actors)
            shapes.update(meshes)
        if "stock" in data:
            from . import stock

            actors, meshes = stock.build(ground, data)
            rows.extend(actors)
            shapes.update(meshes)
        if "parking_lights" in data:
            actors, meshes = gardens.parking_lights(ground, data)
            rows.extend(actors)
            shapes.update(meshes)
        if "billboard" in data:
            actors, meshes = gardens.billboard(ground, data)
            rows.extend(actors)
            shapes.update(meshes)
        if "monument" in data or "rackets" in data:
            from . import parks

            actors, meshes = parks.build(ground, data)
            rows.extend(actors)
            shapes.update(meshes)
        if "athletics" in data:
            from . import athletics

            actors, meshes = athletics.build(ground, data)
            rows.extend(actors)
            shapes.update(meshes)
        for key, spec in data.get("pools", {}).items():
            from . import pool

            actors, meshes = pool.backyard(ground, data["source"], key, spec)
            rows.extend(actors)
            shapes.update(meshes)
        if "pavilion" in data:
            actors, meshes = gardens.memorial(ground, data)
            rows.extend(actors)
            shapes.update(meshes)
        elif "park" in data:
            actors, meshes = gardens.basin(ground, data)
            rows.extend(actors)
            shapes.update(meshes)
        if "fences" in data:
            actors, meshes = gardens.fences(ground, data)
            rows.extend(actors)
            shapes.update(meshes)
        if "edging" in data:
            actors, meshes = gardens.bed(ground, data)
            rows.extend(actors)
            shapes.update(meshes)
        if "flag" in data or "deck" in data or "loading" in data:
            from . import wolfe_yards

            actors, meshes = wolfe_yards.build(ground, data)
            rows.extend(actors)
            shapes.update(meshes)
        return rows, shapes

    def placements():
        return street.placements() + court.placements() + extras()[0]

    def geometry():
        return street.geometry() | court.geometry() | extras()[1]

    def park():
        if "park" not in data:
            return public.sh.Polygon()
        spec = data["park"]
        sh = public.sh
        return sh.union_all(
            [
                sh.Point(spec["center"]).buffer(spec["radius"], quad_segs=12),
                *(
                    sh.LineString(pair).buffer(1.28, cap_style="flat")
                    for pair in spec["diagonals"]
                ),
                *(sh.box(*b) for b in spec["boxes"]),
            ]
        )

    street.park = park

    def circle():
        sh = public.sh
        if "circle" not in data:
            return sh.Polygon()
        x, y, r0, r1 = data["circle"]
        center = sh.Point(x, y)
        return center.buffer(r1, quad_segs=14) - center.buffer(r0, quad_segs=14)

    def terrace():
        if "pools" not in data:
            return public.sh.Polygon()
        from . import pool

        plans = []
        for spec in data["pools"].values():
            plans.append(pool.backyard_plan(spec)[0])
            plans.extend(public.sh.box(*ledge[:4]) for ledge in spec.get("ledges", ()))
        return public.sh.union_all(plans).buffer(0.08, join_style="mitre")

    street.circle = circle

    @cache
    def green():
        sh = public.sh
        if "lawn" not in data:
            return sh.Polygon()
        lawn = data["lawn"]
        if isinstance(lawn, dict):
            plan = sh.transform(ground.district(), lambda xy: xy @ public.GRID.T)
            plan = plan.buffer(-lawn["inset"], join_style="mitre")
        else:
            plan = sh.box(*lawn)
        for link, width in data.get("internal", []):
            plan -= alignment((link,)).buffer(width)
        if "rail_clearance" in data:
            plan -= sh.LineString(data["rail_clearance"]).buffer(7.12)
        for _, bounds in data["walks"].values():
            if isinstance(bounds, dict) and "island" in bounds:
                plan &= island(bounds)[1]
            else:
                plan -= layout(bounds)
        for key in data["yards"]:
            plan -= court.plan(key)
        if "pad" in data:
            plan -= sh.Polygon(data["pad"]).minimum_rotated_rectangle
        return plan - street.reserved() - terrace()

    @cache
    def apron():
        sh, np = public.sh, public.np
        obj = data["pavilion"]
        angles = np.deg2rad(np.linspace(*obj["arc"], 30))
        pt = np.array(obj["center"])
        end = pt + obj["radius"] * np.c_[np.cos(angles), np.sin(angles)]
        return sh.Polygon([*end, pt + [1.4, -2.3], pt + [1.4, 2.3]])

    street.apron = apron
    return {
        "DATA": data,
        "GROUND": ground,
        "STREET": street,
        "COURT": court,
        "park": park,
        "green": green,
        "district": ground.district,
        "layers": ground.layers,
        "footprints": ground.footprints,
        "patch": ground.patch,
        "surface": ground.surface,
        "GRID": public.GRID,
        "sh": public.sh,
        "np": public.np,
        "WALK": public.WALK,
        "frame": street.frame,
        "walks": street.walks,
        "planting": planting,
        "lawns": street.lawns,
        "yards": court.yards,
        "markings": court.markings,
        "OUT": street.out,
        "placements": placements,
        "geometry": geometry,
        "circle": circle,
        "terrace": terrace,
    }
