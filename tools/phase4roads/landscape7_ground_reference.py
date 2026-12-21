"""Independent USDA public domain NAIP comparison only. Never an input to the generator."""
from landscape7_sites import *
import landscape_ground_reference as ref

if __name__=='__main__':
    ref.OUT=BASE/'sites'
    for name,row in SITES.items():
        ref.EXTENTS={name:row['bounds']}
        try:ref.fetch()
        except Exception as exc:print('Missing',name,exc,flush=True)


