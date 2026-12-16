"""D01 curb-face inserts. Shallow visual castings over intact 3M4 curbs.

Local X runs along the curb, -Y faces traffic. Keep the object upright.
The cap and toe follow separate grade profiles inside the editable mesh,
including the change in reveal on the plaza flare.
"""
from dataclasses import dataclass

import layout
import lids


@dataclass(frozen=True)
class Inlet:
    street: str
    kind: str
    obs: str
    station: float
    length: float
    # 3M4 station(s) where the slope changes within the casting.
    breaks: tuple
    note: str

    def plan(self, along, depth):
        if self.street=='C':
            return 5.25+depth, self.station-along
        if self.street=='G':
            return self.station-along, 115-depth
        return 94.75-depth, self.station+along

    def section(self, at, x):
        toe, mat = at(*self.plan(x,-.01))
        assert mat=='Gutter'
        heel, mat = at(*self.plan(x,.159))
        assert mat=='Curb'
        # Remove the 3% pan rise and the 2.4 mm heel rise. Span over
        # the shallow stone end joints. Do not reproduce them in the iron.
        toe, top = toe-.0003, heel-.00238
        assert .059 < top-toe < .121
        return toe, top

    def row(self, at):
        u,v = self.plan(0,.08)
        z, surface = at(u,v)
        assert surface=='Curb'
        for i in range(-10,11):
            self.section(at,self.length*i/20)
        return dict(id=f'D01_{self.street}_001', mesh='SM_Fred_Inlet'+self.kind,
                    position=[u,v,round(z+.0025,5)], ground_z=z, surface=surface,
                    yaw=layout.YAW[self.street], folder=layout.FOLDERS[self.street],
                    observation=[self.obs], confidence='Medium', estimate=self.note)


SLOTS = (
    Inlet('C','Braced','CG05',105.77,1.46,(105.5339,),
          'Long braced slot past the bin at 900 Caroline. Far cheek cropped.'),
    Inlet('G','Single','AG09',44.75,.98,(),
          'Short lip below AG10 at the pink fanlight door. Downhill end obscured.'),
    Inlet('P','Taper','WP09',15.22,1.18,(15.5556,),
          '2018 plaza curb opening beside the post. Fitted uphill of the retained ramp toe.'),
)


def plaza_cover(at):
    # Round cover visible in the 2016 and 2018 plaza views. Fit the
    # existing U03 apron casting to the planar part of the concrete flare.
    u, v, r = 94.22, 15.27, .27

    def ground(x,y):
        z, material = at(u+x, v+y)
        assert material=='Concrete'
        return z

    z = ground(0,0)
    du = round((ground(r,0)-ground(-r,0))/(2*r),7)
    dv = round((ground(0,r)-ground(0,-r))/(2*r),7)
    for i in range(-6,7):
        for j in range(-6,7):
            x, y = r*i/6, r*j/6
            assert abs(ground(x,y)-z-du*x-dv*y)<.0001
    return dict(id='U03_P_001', mesh='SM_Fred_LidApron',
                position=[u,v,round(z+lids.LIFT,5)], ground_z=z, surface='Concrete',
                yaw=0, slope=[du,dv], scale=[.85,.85,1], folder=layout.FOLDERS['P'],
                observation=['WP09'], confidence='Medium',
                estimate='Round rust cover behind the 2018 plaza lip. Size and service inferred.')


def placements(at=None):
    if at is None:
        from utilities import surface
        at = surface()
    return [s.row(at) for s in SLOTS] + [plaza_cover(at)]
