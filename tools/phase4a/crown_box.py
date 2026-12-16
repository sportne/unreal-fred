"""WC09. The observed cabinet shares the Crown roadway post and blocker."""


def placements(at, rows):
    host = rows["L02_W_001"]
    assert host["mesh"] == "SM_Fred_RoadwayPost" and host["scale"] == [1,1,1]
    assert host["position"] == [6.86,5.74,12.23527] and host["proxy"] == [.125,2.1]
    u,v,z = host["position"]
    h,mat = at(u,v)
    assert (h,mat) == (12.23964,"SiteBrick")
    return [dict(id="U02_W_001",mesh="SM_Fred_CrownBox",host=host["id"],
                 position=[u,v,round(z+1.42,5)],yaw=145,scale=[1,1,1],
                 ground_z=h,surface=mat,folder="William",observation=["WC09"],
                 confidence="Low",estimate="Under Crown blades, face toward arcade. Size and bearing estimated. Function unknown.")]
