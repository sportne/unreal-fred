"""George Street bank and the whitewashed retaining edge at the alley."""
from pilot import local, world


def upstand(walk, fronts):
    # 3K block.parish_yard places the actual wall at v=109.54, well behind
    # the walk. The 3L.1 ground adjoining this bank is SiteGround. Keep the
    # inherited bank beyond the new retaining return.
    # The last selected row stops before the open gate (u=73.18 to 75.20).
    vertices = [local(p) for p in walk["vertices"]]
    start = 59.96 if fronts else 49.249
    selected = [j for j,f in enumerate(walk["faces"])
                if all(start < vertices[i][0] < 72.588 and
                       111.499 < vertices[i][1] < 112.376 for i in f)]
    if not selected:
        raise ValueError("Missing retained George Street bank")
    materials = walk["materials"]
    if "SiteGround" not in materials:
        materials.append("SiteGround")
    for j in selected:
        walk["slots"][j] = materials.index("SiteGround")


def trim_bank(ground, walk):
    """Recover the lane from the bank without adding a second ground sheet.

    Carry the alley crossfall to the church, blending the last two columns
    into the existing back edge of the driveway.
    All z values here are metres above the existing 10 m local datum.
    The sidewalk and ground share a border at v=111.50.
    """
    def row(mesh, v):
        return {round(x, 2):z for x,y,z in map(local, mesh["vertices"])
                if abs(y-v) < .001}

    back = row(walk, 112.375)
    lip = {x:round(z+.032, 7) for x,z in back.items() if 49.249 <= x <= 59.963}
    lane = {round(y,3):z for x,y,z in map(local, ground["vertices"])
            if abs(x-48.25)<.001 and 94.59 <= y <= 111.501}
    for mesh in (ground, walk):
        for i,p in enumerate(mesh["vertices"]):
            x,y,z = local(p)
            u,v = round(x,2), round(y,3)
            if v == 111.50 and u in lip:
                mesh["vertices"][i] = [p[0],p[1],lip[u]]
            elif 49.25 <= u <= 54.14 and 94.59 < v <= 102.551 and v in lane:
                t = min(1., (v-94.59)/(96.585-94.59))
                h = min(z, lane[v] + .027*(u-48.25))
                mesh["vertices"][i] = [p[0],p[1],round(z*(1-t) + h*t,7)]
            elif u in (49.25,50.25) and v in lane:
                t = max(0., (v-108.517)/(111.50-108.517))
                cross = .027*(u-48.25)
                h = lane[v] + cross*(1-t) + (lip[u]-lane[111.5])*t
                mesh["vertices"][i] = [p[0],p[1],round(h,7)]


def retaining_wall(walk):
    """Pale brick at the cut, inferred from the owner's George Street photo."""
    start = len(walk["faces"])
    slot = len(walk["materials"])
    walk["materials"].append("Whitewash")

    def box(x0, y0, x1, y1, lo, hi):
        # Vertical UVs match the 3L brick courses. Keep hard corners and
        # project both horizontal closures separately with opposite winding.
        corners = [(x0,y0),(x1,y0),(x1,y1),(x0,y1)]
        def face(points, uv):
            i = len(walk["vertices"])
            walk["vertices"].extend(world(*p) for p in points)
            walk["uv0"].extend([(round(u/2.532,7), round(v/2.448,7)) for u,v in uv])
            walk["faces"].extend(([i,i+1,i+2], [i,i+2,i+3]))
            walk["slots"].extend((slot,slot))
        for a,b in zip(corners,corners[1:]+corners[:1]):
            s,t = (a[0]-50,b[0]-50) if a[1]==b[1] else (a[1]-110,b[1]-110)
            if t<s:
                s,t = -s,-t
            face([(*a,lo),(*b,lo),(*b,hi),(*a,hi)], [(s,-lo),(t,-lo),(t,-hi),(s,-hi)])
        face([(*a,hi) for a in corners], [(x-50,110-y) for x,y in corners])
        face([(*a,lo) for a in corners[::-1]], [(x-50,y-110) for x,y in corners[::-1]])

    def run(x0, y0, x1, y1, top):
        box(x0, y0, x1, y1, 4.24, top)
        box(x0-.024, y0-.024, x1+.024, y1+.024, top, top+.084)

    # Cross the finish boundary by 15 mm so no turf shows at the toe.
    run(50.235,102.94,50.64,111.11,6.48)
    run(50.18,102.48,50.70,103.00,6.96)
    run(50.64,102.535,53.65,102.94,6.82)
    run(50.64,111.11,53.10,111.515,6.48)
    run(53.42,111.11,59.57,111.515,7.16)
    run(59.57,109.54,59.90,111.11,7.57)
    # End and corner piers connect each stepped section.
    for x,z in ((50.44,6.62),(53.26,7.30),(59.70,7.71)):
        run(x-.260,111.05,x+.260,111.57,z)
    return len(walk["faces"]) - start
