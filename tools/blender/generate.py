"""Build the Market Square metric reference scene and its mesh transfer file."""

import argparse
from collections import Counter
import json
from math import cos, dist, isfinite, radians, sin, sqrt
from pathlib import Path
import sys

import bpy
from mathutils import Vector


ROOT = Path(__file__).resolve().parents[2]
ART = ROOT / "Art"
DEFAULT_JSON = ART / "MarketSquare.json"
BLEND = ART / "MarketSquare.blend"
LON, LAT = -77.45962408, 38.30369769

# Derivatives of the WGS 84 ellipsoid at William and Caroline, in m/degree.
A = 6378137.0
F = 1 / 298.257223563
E2 = F * (2 - F)
W = sqrt(1 - E2 * sin(radians(LAT)) ** 2)
EAST = radians(1) * A * cos(radians(LAT)) / W
NORTH = radians(1) * A * (1 - E2) / W**3


def project(lon, lat):
    return (lon - LON) * EAST, (lat - LAT) * NORTH


def unproject(x, y):
    return LON + x / EAST, LAT + y / NORTH


def features(filename):
    data = json.loads((ROOT / "data" / filename).read_text(encoding="utf-8"))
    for feature in data["features"]:
        geometry = feature["geometry"]
        if geometry["type"] != "Polygon" or len(geometry["coordinates"]) != 1:
            raise ValueError("Expected a polygon without holes")
        ring = geometry["coordinates"][0]
        if ring[0] != ring[-1]:
            raise ValueError("Expected a closed exterior ring")
        points = [project(*ll) for ll in ring[:-1]]
        for ll, xy in zip(ring, points):
            if dist(ll, unproject(*xy)) > 1e-10:
                raise ValueError("Coordinate round trip failed")
        yield feature["id"], points


def ccw(points):
    area2 = sum(points[i-1][0] * y - x * points[i-1][1]
                for i, (x, y) in enumerate(points))
    return points if area2 > 0 else points[::-1]


def prism(points, base, top):
    points = ccw(points)
    n = len(points)
    vertices = [(x, y, z) for z in (base, top) for x, y in points]
    faces = [list(reversed(range(n))), list(range(n, 2*n))]
    for i in range(n):
        j = (i + 1) % n
        faces.append([i, j, j + n, i + n])
    return vertices, faces


def ribbon(points, width=0.30):
    """Sweep a thin rectangular section around the six joined centerline edges."""
    path = [Vector(p) for p in ccw(points)]
    normals = []
    for i, p in enumerate(path):
        dx, dy = (p - path[i-1]).normalized()
        normals.append(Vector((-dy, dx)))
    vertices, faces = [], []
    for i, p in enumerate(path):
        j = (i + 1) % len(path)
        a, b = normals[i], normals[j]
        offset = (a + b) * (0.5 * width / (1 + a.dot(b)))
        vertices.extend([(*xy, z) for xy, z in (
            (p-offset, 0.01), (p+offset, 0.01), (p+offset, 0.045), (p-offset, 0.045)
        )])
        for k in range(4):
            m = (k+1) % 4
            faces.append([4*i+k, 4*i+m, 4*j+m, 4*j+k])
    return vertices, faces


def add_mesh(name, color, *solids):
    vertices, faces = [], []
    for coords, polygons in solids:
        offset = len(vertices)
        faces.extend([[i + offset for i in face] for face in polygons])
        vertices.extend(coords)
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(vertices, [], faces)
    if mesh.validate():
        raise ValueError(f"Invalid geometry in {name}")
    mesh.update()
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.scene.collection.objects.link(obj)
    material = bpy.data.materials.new(name.replace("SM_", "M_", 1))
    material.diffuse_color = (*color, 1)
    material.roughness = 0.85
    mesh.materials.append(material)
    return obj


def compass():
    # Custom block lettering keeps the reference independent of system fonts.
    arrow = [(0.3,-0.19), (2.6,-0.19), (2.6,-0.68), (4,0),
             (2.6,0.68), (2.6,0.19), (0.3,0.19)]
    n = [(0,0), (0,2), (0.35,2), (1.15,0.66), (1.15,2), (1.5,2),
         (1.5,0), (1.15,0), (0.35,1.34), (0.35,0)]
    e = [(0,0), (1.4,0), (1.4,0.35), (0.36,0.35), (0.36,0.84),
         (1.2,0.84), (1.2,1.16), (0.36,1.16), (0.36,1.65),
         (1.4,1.65), (1.4,2), (0,2)]
    add_mesh("SM_North", (0.075, 0.36, 0.36),
             prism([(1.5-y, 1.5+x) for x, y in arrow], 0, 0.10),
             prism([(0.75+x, 6+y) for x, y in n], 0, 0.10))
    add_mesh("SM_East", (0.77, 0.32, 0.10),
             prism([(1.5+x, 1.5+y) for x, y in arrow], 0, 0.10),
             prism([(6+x, 0.5+y) for x, y in e], 0, 0.10))


def transfer(obj):
    """Export world-space triangles and check the closed, outward winding."""
    mesh = obj.data
    positions = [obj.matrix_world @ v.co for v in mesh.vertices]
    triangles = [list(t.vertices) for t in mesh.loop_triangles]
    edges = Counter()
    volume6 = 0
    for tri in triangles:
        a, b, c = (positions[i] for i in tri)
        normal = (b-a).cross(c-a)
        if normal.length < 1e-7:
            raise ValueError(f"Degenerate triangle on {obj.name}")
        volume6 += a.dot(normal)
        edges.update(zip(tri, tri[1:] + tri[:1]))
    if volume6 <= 0 or any(edges[b, a] != 1 for a, b in edges):
        raise ValueError(f"Open or inverted mesh on {obj.name}")
    return dict(name=obj.name, vertices=[[round(c, 6) for c in v] for v in positions],
                triangles=triangles,
                color=[round(c, 5) for c in mesh.materials[0].diffuse_color[:3]])


def build(height):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.unit_settings.system = 'METRIC'
    scene.unit_settings.scale_length = 1
    scene["origin_wgs84"] = [LON, LAT]
    scene["frame"] = "+X east, +Y true north, +Z up. Temporary flat ground at 0 m."
    [(_, block)] = features("market-square.geojson")
    if len(block) != 6 or block[0] != (0, 0):
        raise ValueError("Boundary or origin changed")
    print(f"William {dist(block[0], block[1])+dist(block[1], block[2]):.3f} m, "
          f"Caroline {dist(block[-1], block[0]):.3f} m")
    add_mesh("SM_Boundary", (0.13, 0.28, 0.34), ribbon(block))
    clays = [(0.52, 0.31, 0.23), (0.72, 0.57, 0.40),
             (0.53, 0.40, 0.31), (0.63, 0.35, 0.25)]
    for (oid, ring), color in zip(features("footprints.geojson"), clays, strict=True):
        obj = add_mesh(f"SM_Footprint_{oid}", color, prism(ring, 0, 3))
        obj["vgin_id"] = oid
        obj["height_status"] = "Provisional 3 m placeholder"
    cube = add_mesh("SM_MetreCube", (0.87, 0.54, 0.13),
                    prism([(-0.5,-0.5), (0.5,-0.5), (0.5,0.5), (-0.5,0.5)], 0, height))
    cube.location = (2.5, -1.5, 0)
    compass()
    for screen in bpy.data.screens:
        for area in screen.areas:
            if area.type == 'VIEW_3D':
                space = area.spaces.active
                space.shading.color_type = 'MATERIAL'
                space.overlay.show_floor = False
                space.overlay.show_axis_x = space.overlay.show_axis_y = False
                space.overlay.show_cursor = False
                view = space.region_3d
                view.view_perspective = 'ORTHO'
                view.view_location = (-18, -72, 0)
                view.view_rotation = Vector((0, 0.45, -1)).to_track_quat('-Z', 'Y')
                view.view_distance = 125
    bpy.context.view_layer.update()
    return [transfer(obj) for obj in sorted(scene.objects, key=lambda o: o.name)]


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--cube-height", type=float, default=1.0)
    parser.add_argument("--json", type=Path, help="Write only an alternate JSON file")
    args = parser.parse_args(sys.argv[sys.argv.index("--")+1:] if "--" in sys.argv else [])
    if not isfinite(args.cube_height) or not 0.01 <= args.cube_height <= 100:
        parser.error("Cube height must be between 0.01 and 100 m")
    if args.cube_height != 1 and not args.json:
        parser.error("Use --json with a separate path for reimport tests")
    out = args.json.resolve() if args.json else DEFAULT_JSON
    if args.json and (out == DEFAULT_JSON or out.suffix.lower() != ".json"):
        parser.error("Choose a separate .json path")
    objects = build(args.cube_height)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps({"objects": objects}, separators=(",", ":")) + "\n",
                   encoding="utf-8", newline="\n")
    print(f"Wrote {len(objects)} meshes to {out}")
    if not args.json:
        bpy.context.preferences.filepaths.save_version = 0
        bpy.ops.wm.save_as_mainfile(filepath=str(BLEND))


if __name__ == "__main__":
    main()
