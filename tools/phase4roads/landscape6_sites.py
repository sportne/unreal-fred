"""Two adjacent ground pages over measured C320 terrain. Local east and north metres."""
from landscape_ground import *
BASE=SAVED/'landscape6'
SITES={name:dict(area='C320',center=[-495,y],bounds=[-559,y-64,-431,y+64],
    location='Rappahannock woods '+name.lower()) for name,y in [('North',1264),('South',1136)]}
if __name__=='__main__':
    (BASE/'sites').mkdir(parents=True,exist_ok=True)
    save(BASE/'sites/sites.json',SITES)

