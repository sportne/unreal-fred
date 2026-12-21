"""Landscape 05 evaluation windows in local east, north meters."""
from landscape_ground import *
BASE=SAVED/'landscape5'
WINDOWS={
    'Residential':('C314',-870,-633,'Sunken Rd'),
    'Commercial':('C320',-952,1320,'Princess Anne St'),
    'Woodland':('C320',-495,1100,'Rappahannock woods'),
    'Bank':('C320',-369,933,'Rappahannock bank'),
    'Divided':('C320',-803,310,'Washington Ave')}
SITES={name:dict(area=area,center=[x,y],bounds=[x-64,y-64,x+64,y+64],location=where)
       for name,(area,x,y,where) in WINDOWS.items()}
if __name__=='__main__':
    (BASE/'sites').mkdir(parents=True,exist_ok=True)
    save(BASE/'sites/sites.json',SITES)
