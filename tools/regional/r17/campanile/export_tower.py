"""Blender -b Art/World/R17/Campanile.blend --python-exit-code 1 -P this_file."""
from collections import defaultdict
import json
from pathlib import Path
import struct
import bpy

ROOT = Path(__file__).resolve().parents[4]
OUT = ROOT / "Saved/R17Tower"
assert Path(bpy.data.filepath).resolve() == ROOT / "Art/World/R17/Campanile.blend"
OUT.mkdir(exist_ok=True, parents=True)
faces = defaultdict(bytearray)
for obj in bpy.context.scene.objects:
    if obj.type != "MESH":
        continue
    mesh = obj.data
    mesh.calc_loop_triangles()
    for tri in mesh.loop_triangles:
        mat = mesh.materials[tri.material_index].name
        assert (mat == "Collision") == obj.name.startswith("UCX_")
        a, b, c = points = [obj.matrix_world @ mesh.vertices[i].co for i in tri.vertices]
        n = (b-a).cross(c-a)
        for x, y, z in points:
            # Course dimensions from phase3l/kit.py. UE winding follows Y reflection.
            s = y if abs(n.x) > abs(n.y) else x
            t = y if abs(n.z) > max(abs(n.x), abs(n.y)) else -z
            faces[mat].extend(struct.pack("<8f", x*100, -y*100, z*100,
                                         s/2.532, t/2.448, x, y, 0))
counts = {k:len(v)//96 for k,v in faces.items()}
assert counts["Collision"] == 252 and sum(counts.values()) == 22120, counts
for name, raw in faces.items():
    (OUT / (name + ".bin")).write_bytes(raw)
(OUT / "counts.json").write_text(json.dumps(counts, sort_keys=True))
print(counts)
