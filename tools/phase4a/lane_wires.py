"""U01 lane estimate. AG05 and AG06 in the owner driveway view received
December 2026 (capture unknown), private local visual guide only.

Use the George_Service WeatheredLime plane, measured in the 3L transfer.
The runs are visible but their exact count and terminations are inferred.
"""
from math import hypot

ORIGIN = (49.93,107.62,19.04594)
# Shaft height over asphalt, wall v, wall z, drop below chord, radius.
RUNS = (
    (4.40,104.62,19.545,.415,.010),
    (4.54,104.61,19.702,.367,.008),
    (4.73,104.59,19.842,.321,.0085),
    (5.94,102.82,20.715,.462,.0095),
)


def contacts(height, v, z):
    u = 47.16126-.00804*(v-106.4)
    dx,dy = u-ORIGIN[0],v-ORIGIN[1]
    distance = hypot(dx,dy)
    radius = .165-.006*height
    pole = (dx*radius/distance,dy*radius/distance,height-4.4)
    wall = (dx,dy,z-ORIGIN[2])
    return pole,wall


def placements(at, rows):
    pole = rows["U11_G_003"]
    assert pole["mesh"]=="SM_Fred_TimberPole" and pole["scale"]==[1,1,1]
    assert pole["position"]==[49.93,107.62,14.64594]
    assert rows["L02_G_002"]["position"]==[49.798,107.62,20.14594]
    h,mat = at(*ORIGIN[:2])
    assert (h,mat)==(14.64594,"Asphalt")
    return [dict(id="U01_G_002",mesh="SM_Fred_LaneWires",host=pole["id"],
                 wall="SM_3L_George_Service",position=list(ORIGIN),yaw=0,
                 scale=[1,1,1],folder="George",ground_z=h,surface=mat,
                 observation=["AG05","AG06"],confidence="Low",
                 estimate="Lane group from the lamp pole to the limewashed return. Count, sag and exact terminations inferred.")]
