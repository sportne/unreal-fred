"""Four ground pages over C320 at the shared 600 m streaming junction."""
from landscape_ground import *
BASE=SAVED/'landscape7'
SEAM=(-600,1200)
SITES={name:dict(area='C320',center=[x,y],bounds=[x-64,y-64,x+64,y+64],
    location='Caroline Street and Rappahannock woods '+name)
    for name,x,y in [('NW',-664,1264),('NE',-536,1264),('SW',-664,1136),('SE',-536,1136)]}
if __name__=='__main__':
    (BASE/'sites').mkdir(parents=True,exist_ok=True)
    save(BASE/'sites/sites.json',SITES)
