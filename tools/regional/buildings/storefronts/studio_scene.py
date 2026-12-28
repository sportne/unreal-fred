"""Daylight and street surround for the local comparison, never exported."""

from itertools import pairwise

import bpy
import numpy as np
import render as r
from mathutils import Vector

# Estimated paint samples in sRGB. Keep even the old kit's red door unchanged.
PAINT = {
    "frost": "d1e1e6",
    "porcelain_blue": "96bece",
    "harbor_blue": "22547c",
    "cedar": "945335",
    "bottle_green": "17463e",
    "limestone": "d5bc91",
    "sage_trim": "677a72",
    "cherry": "7f392f",
    "membrane": "d7d6c6",
}


def daylight(scene, sun):
    """The same warm sidelight and cooler skylight reach every model."""
    tree = scene.world.node_tree
    sky = next(n for n in tree.nodes if n.type == "VALTORGB").color_ramp
    sky.elements[0].color = (0.23, 0.50, 0.87, 1)
    sky.elements[1].color = (0.94, 0.94, 0.90, 1)
    tree.nodes.get("Background").inputs["Strength"].default_value = 0.79
    sun.rotation_euler = Vector((0.48, 1, -0.97)).to_track_quat("-Z", "Y").to_euler()
    sun.data.color = (1, 0.925, 0.81)
    sun.data.angle = 0.066
    sun.data.energy = 4.15
    scene.render.image_settings.quality = 97


def tint(material, color, strength):
    """Preserve the kit's normal map, metric coursing and per-instance UVs."""
    tree = material.node_tree
    bs = tree.nodes.get("Principled BSDF")
    albedo = bs.inputs["Base Color"]
    mix = tree.nodes.new("ShaderNodeMixRGB")
    mix.inputs[0].default_value = strength
    mix.inputs[2].default_value = (*color, 1)
    tree.links.new(albedo.links[0].from_socket, mix.inputs[1])
    tree.links.new(mix.outputs[0], albedo)


def matte(name, base, variation=0.16):
    """Slight variation in the stone and concrete, in scene metres."""
    material = bpy.data.materials["apron"].copy()
    material.name = name
    nodes = material.node_tree.nodes
    ramp = next(n for n in nodes if n.type == "VALTORGB").color_ramp
    for i, factor in enumerate((1 - variation, 1 + variation)):
        ramp.elements[i].color = (*[c * factor for c in base], 1)


def street_glass(palette, kit):
    """Opaque shop glass with a subdued, estimated street and sky reflection.

    Use world reflection direction to keep adjacent panes aligned as the
    viewer moves. Only the shop assemblies opt into this material. The R11
    control, transoms and upper windows keep the original kit glazing.
    """
    name = "street_glass"
    palette[name] = {"color": [37, 61, 70], "rough": 0.115}
    mat = kit.material(name, palette)
    tree = mat.node_tree
    nodes, link = tree.nodes, tree.links.new
    bs = nodes.get("Principled BSDF")
    bs.inputs["IOR"].default_value = 1.54
    bs.inputs["Coat Weight"].default_value = 0.16
    bs.inputs["Coat Roughness"].default_value = 0.09
    ray = nodes.new("ShaderNodeTexCoord").outputs["Reflection"]
    split = nodes.new("ShaderNodeSeparateXYZ")
    link(ray, split.inputs[0])
    # Smooth variation in the reflected skyline, shared across adjacent panes.
    stretch = nodes.new("ShaderNodeVectorMath")
    stretch.operation = "MULTIPLY"
    stretch.inputs[1].default_value = (2.2, 2.2, 0.55)
    link(ray, stretch.inputs[0])
    noise = nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = 5.8
    noise.inputs["Detail"].default_value = 3.5
    link(stretch.outputs[0], noise.inputs["Vector"])
    # Centre the horizon at 0.5, then displace it by the signed noise.
    factor = nodes.new("ShaderNodeMath")
    factor.operation = "MULTIPLY_ADD"
    factor.inputs[1].default_value = 0.115
    factor.inputs[2].default_value = 0.5 - 0.115 / 2
    link(noise.outputs["Fac"], factor.inputs[0])
    height = nodes.new("ShaderNodeMath")
    height.operation = "MULTIPLY_ADD"
    link(split.outputs["Z"], height.inputs[0])
    height.inputs[1].default_value = 1.5
    link(factor.outputs[0], height.inputs[2])
    ramp = nodes.new("ShaderNodeValToRGB")
    link(height.outputs[0], ramp.inputs[0])
    # Vertical reflection component and scene-linear tint. Muted paving
    # gives way to a darker skyline, then a band of brighter daylight.
    colors = [
        (-0.30, (0.019, 0.059, 0.082)),
        (-0.08, (0.035, 0.075, 0.099)),
        (-0.028, (0.027, 0.056, 0.076)),
        (-0.012, (0.013, 0.034, 0.052)),
        (0.022, (0.018, 0.044, 0.065)),
        (0.065, (0.047, 0.093, 0.135)),
        (0.12, (0.106, 0.188, 0.261)),
        (0.265, (0.035, 0.097, 0.148)),
    ]
    ramp.color_ramp.interpolation = "B_SPLINE"
    stops = ramp.color_ramp.elements
    stops.remove(stops[1])
    for i, (z, c) in enumerate(colors):
        at = 0.5 + z * 1.5
        stop = stops.new(at) if i else stops[0]
        stop.position = at
        stop.color = (*c, 1)
    link(ramp.outputs["Color"], bs.inputs["Base Color"])


def finishes(palette, kit):
    for name, rgb in PAINT.items():
        palette[name] = {"color": list(bytes.fromhex(rgb)), "rough": 0.67}
    for prefix in ("", "d_"):
        name = prefix + "limewash"
        palette[name] = palette[prefix + "brick"].copy()
        tint(kit.material(name, palette), (0.91, 0.83, 0.67), 0.78)
    pavers = bpy.data.materials["brick"].copy()
    pavers.name = "Walk brick"
    tint(pavers, (0.15, 0.11, 0.086), 0.45)
    matte("Concrete", (0.41, 0.395, 0.36), 0.28)
    matte("Curb", (0.53, 0.51, 0.46), 0.23)
    matte("Joint", (0.19, 0.18, 0.16))
    matte("Yard", (0.225, 0.238, 0.21))
    matte("Verge", (0.18, 0.159, 0.095), 0.58)
    matte("Provisional left", (0.405, 0.36, 0.31))
    matte("Provisional right", (0.36, 0.39, 0.39))
    matte("Neighbor cap", (0.25, 0.26, 0.26))
    for side, finish, paint in (
        ("left", "taupe", (0.80, 0.75, 0.68)),
        ("right", "blue", (0.29, 0.35, 0.41)),
    ):
        siding = kit.material(finish, palette).copy()
        siding.name = "Siding " + side
        tint(siding, paint, 0.47)
    street_glass(palette, kit)


def street(scene, site, grade):
    """Render the sampled grade, a curb with a narrow arris, and muted neighbors.

    Walking surface types use the site notes. Joints, trim and paving patterns
    are illustrative. No invented openings in the neighboring masses.
    """
    curb = site["curb_y"]
    width = site["width"]
    context = []
    surfaces = {}

    def strip(name, xs, a, b):
        """A and B are (plan y, sample y, drop). CCW, street towards walls."""
        tri = surfaces.setdefault(name, [])

        def pt(x, profile):
            y, sample, dz = profile
            return x, y, grade(site, x, sample) + dz

        for x, u in pairwise(xs):
            l, r, s, t = pt(x, a), pt(u, a), pt(u, b), pt(x, b)
            tri.extend(((l, r, s), (s, t, l)))

    def band(name, xs, ys):
        for a, b in pairwise(ys):
            strip(name, xs, (a, a, 0), (b, b, 0))

    # All three versions share one ground mesh. Sample densely near the toe
    # of the steps, including the edge of the recess inside the facade.
    xs = [-80, -25, *np.arange(-9, 18, 0.35).tolist(), 34, 80]
    band("asphalt", xs, [-80, -20, -14, -11, -9, -7, curb - 0.001])
    strip("Curb", xs, (curb - 0.001, curb - 0.001, 0), (curb, curb, -0.015))
    strip("Curb", xs, (curb, curb, -0.015), (curb + 0.015, curb, 0))
    edge = curb + 0.145
    band("Curb", xs, [curb + 0.015, edge])
    band("Joint", xs, [edge, edge + 0.012])
    walk = edge + 0.012
    caroline = site["id"] == "VGIN:2317560"
    if not caroline:
        # A soldier course borders the William sidewalk along the curb.
        band("Header", xs, [walk, walk + 0.216])
        band("Walk brick", xs, np.linspace(walk + 0.216, 0, 20))
    else:
        # Control joints between concrete flags on Caroline.
        pitch = -walk / 2
        lanes = [walk, walk + pitch - 0.005, walk + pitch + 0.005, 0]
        for i, (a, b) in enumerate(pairwise(lanes)):
            if i == 1:
                band("Joint", xs, [a, b])
                continue
            for n in range(-44, 45):
                x = n * pitch - 0.25
                band("Joint", [x, x + 0.009], [a, b])
                band(
                    "Concrete",
                    np.linspace(x + 0.009, x + pitch, 6),
                    np.linspace(a, b, 6),
                )
    apron = [0, 0.25, 0.50, 0.75, 1, 1.5, 2, 3.5, 6.5, 10]
    if caroline:
        # The two passages have different surfaces in the city street views.
        band("Walk brick", [x for x in xs if x < 0] + [0], apron)
        band("Concrete", [0, *[x for x in xs if 0 < x < width], width], apron)
        band("Verge", [width, *[x for x in xs if x > width]], apron)
    else:
        band("Concrete", xs, apron)
    band("Yard", xs, [10, 14, 18, 24, 30, 45, 80])
    for name, tri in surfaces.items():
        material = "Walk brick" if name == "Header" else name
        obj = r.mesh(scene, name, tri, material)
        if material == "Walk brick":
            uv = np.asarray(tri)[:, :, :2]
            if name == "Header":
                uv = uv[:, :, ::-1] - (walk, 0)
            uv = np.ascontiguousarray(uv / (2.16, 2.40), dtype=np.float32)
            obj.data.uv_layers.new(name="UVMap").data.foreach_set("uv", uv.ravel())
        context.append(obj)

    return context + neighbors(scene, site, width, caroline)


def neighbors(scene, site, width, siding_row=False):
    """Muted masses give adjacent studies the same occlusion cues."""
    context = []
    for nb in site["neighbors"]:
        ring = nb["footprint"]
        n = len(ring)
        m = bpy.data.meshes.new(nb["id"])
        z = nb["eave"]
        rows = [-4, z - 0.15, z]
        verts = [(x, y, h) for h in rows for x, y in ring]
        faces = []
        for i in range(2):
            for j in range(n):
                a, b = i * n + j, i * n + (j + 1) % n
                faces.append((a, b, b + n, a + n))
        faces.append(tuple(range(2 * n, 3 * n)))
        m.from_pydata(verts, [], faces)
        facing = "left" if np.mean(ring, axis=0)[0] < width / 2 else "right"
        siding = siding_row and min(y for x, y in ring) < 5
        m.materials.append(
            bpy.data.materials[("Siding " if siding else "Provisional ") + facing]
        )
        m.materials.append(bpy.data.materials["Neighbor cap"])
        uv = m.uv_layers.new(name="UVMap") if siding else None
        for poly in m.polygons:
            poly.material_index = int(poly.index >= n)
            if siding and not poly.material_index:
                axis = int(abs(poly.normal.x) > abs(poly.normal.y))
                for i in poly.loop_indices:
                    p = verts[m.loops[i].vertex_index]
                    uv.data[i].uv = (p[axis] / 2.4, p[2] / 1.92)
        obj = bpy.data.objects.new(nb["id"], m)
        scene.collection.objects.link(obj)
        context.append(obj)
    return context
