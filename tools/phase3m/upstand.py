"""Continue the existing George Street bank without introducing a ledge."""
from pilot import local


def upstand(walk):
    # 3K block.parish_yard places the actual wall at v=109.54, well behind
    # the walk. The 3L.1 ground adjoining this bank is SiteGround. Keep the
    # slope and preserve the existing coordinates, UVs and collision exactly.
    # The last selected row stops before the open gate (u=73.18 to 75.20).
    vertices = [local(p) for p in walk["vertices"]]
    selected = [j for j,f in enumerate(walk["faces"])
                if all(49.249 < vertices[i][0] < 72.588 and
                       111.499 < vertices[i][1] < 112.376 for i in f)]
    if not selected:
        raise ValueError("Missing retained George Street bank")
    materials = walk["materials"]
    if "SiteGround" not in materials:
        materials.append("SiteGround")
    for j in selected:
        walk["slots"][j] = materials.index("SiteGround")
