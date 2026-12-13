"""Seamless, procedurally generated surface maps. No reference image pixels."""
from pathlib import Path
import sys
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'phase3b'))
from brick_maps import png, field, smooth, N

SIZE = {'OTH_Brick': (2.64,2.52), 'OTH_Ashlar': (3.04,2.88), 'OTH_Aquia': (1.76,1.76),
        'OTH_Flemish': (2.64,2.52), 'OTH_SlateField': (2.88,2.88)}

def slate(rng,x,z,w,h,fine,grain,fleck,wash,cloud):
    """Original cool slate. R33 (owner's end1) guides the look only.

    Estimated 32 cm slates, 20.6 cm exposed up the slope. Slightly chipped
    tails overlap the course below and alternate courses break the joints.
    All phase offsets and colors wrap, including on the half-width ends.
    """
    cols,rows=9,14
    dx,dz=w/cols,h/rows
    z=z+.0017*fleck+.0011*grain+.001*wash
    row=np.floor(z/dz).astype(int)%rows
    x=x+.5*dx*(row%2)+rng.uniform(-.022,.022,rows)[row]+.0012*grain+.0014*fleck
    col=np.floor(x/dx).astype(int)%cols
    side=np.minimum(x%dx,dx-x%dx)
    tail=z%dz
    gap=smooth((side-.0025+.0009*fine)/.0055)
    lip=smooth(tail/.009)
    shadow=smooth((dz-tail)/.023)
    # Small height drop behind each tail. Shape relief for a tangent-space
    # normal rather than adding geometry or baking a directional light.
    height=.0055*lip*(1-tail/dz)+.0025*gap+.00029*fleck+.00014*grain+.00006*fine
    tone=rng.uniform(.74,1.29,(rows,cols))[row,col]
    tint=rng.uniform(-1,1,(rows,cols))[row,col]
    value=tone*(1+.08*cloud+.08*wash+.07*fleck+.042*grain+.03*fine)
    value*=(.32+.68*gap)*(.41+.59*shadow)*(1+.24*(1-lip))
    rgb=np.dstack((.090+.010*tint,.102+.003*tint,.119-.005*tint))*value[:,:,None]
    rough=.75+.055*tint+.025*fleck+.019*grain+.055*(1-gap)
    return rgb,height,rough

def generate(folder):
    for index,(key,(w,h)) in enumerate(SIZE.items()):
        rng = np.random.default_rng(907+index)
        x = (np.arange(N)+.5)[None,:]*w/N
        z = (N-np.arange(N)-.5)[:,None]*h/N
        fine,grain,fleck,wash,cloud = [field(rng,i) for i in (512,213,53,12,4)]
        if key=='OTH_SlateField':
            rgb,height,rough=slate(rng,x,z,w,h,fine,grain,fleck,wash,cloud)
        elif key in ('OTH_Brick','OTH_Flemish'):
            z = z+.0006*grain+.001*fleck
            x = x+.0009*grain+.0006*wash
            row = np.floor(z/.07).astype(int)
            if key=='OTH_Flemish':
                # Each header is centered over the stretcher in the preceding row.
                x = x+.165*(row%2)
                head = x%.330 >= .220
                col = 2*np.floor(x/.330).astype(int)+head
                cx = x%.330 - .220*head
                columns = 16
            else:
                # Two courses of stretchers, then a row of headers.
                head = (row%3==2)
                x = x + np.where(head,.055,.110*(row%2))
                unit = np.where(head,.110,.220)
                col = np.floor(x/unit).astype(int)
                cx = x%unit
                columns = np.where(head,24,12)
            unit,cz = np.where(head,.110,.220),z%.070
            dx,dz = np.minimum(cx,unit-cx),np.minimum(cz,.07-cz)
            margin = np.minimum(dx,dz)-.0016*smooth(1-abs(dx-dz)/.005)+fine*.0009
            mask = smooth((margin-.0028)/.004)
            rise = smooth((margin-.001)/.007)
            base = np.array([.202,.057,.038])
            tint = rng.uniform(.69,1.31,size=(36,24))[row%36,col%columns]
            tint *= np.where(head,.89,1)
            color = base * (tint*(1+.10*wash+.07*grain+.06*fleck+.065*fine+.07*cloud))[:,:,None]
            joint = np.array([.413,.322,.245])*(1+.09*fine)[:,:,None]
            rgb = (joint+(color-joint)*mask[:,:,None])*(.83+.17*rise[:,:,None])
            height = .0034*rise+.0002*grain+.0003*fleck+.00010*fine
            rough = .926-.047*mask+.028*grain
        else:
            # Iron staining, clouded bedding, pits, hairline joints.
            stain = smooth((wash*.7+cloud*.7+grain*.1-.36)*1.7)
            pits = smooth((grain*.72+fine*.5+fleck*.36-.67)*4)
            val = .965+.066*cloud+.078*wash+.055*fleck+.04*grain+.041*fine-.24*pits
            rgb = np.array([.46,.377,.295])*val[:,:,None] - np.array([.035,.052,.067])*stain[:,:,None]
            height = .00024*grain+.00046*fleck+.00012*fine+.0015*wash-.001*pits
            rough = .899+.023*wash+.024*fine
            if key=='OTH_Ashlar':
                z = z+.002*fleck+.001*grain+.001*wash
                row = np.floor(z/.36).astype(int)
                x = x+rng.uniform(0,.76,8)[row%8]+.002*fleck+.001*grain
                col = np.floor(x/.76).astype(int)
                dx = np.minimum(x%.76,.76-x%.76)
                dz = np.minimum(z%.36,.36-z%.36)
                d = np.minimum(dx,dz)-.004*smooth(1-abs(dx-dz)/.012)+grain*.002+fine*.0012
                mask = smooth((d-.001)/.008)
                rgb *= (rng.uniform(.89,1.1,(8,4))[row%8,col%4]*(.63+.37*mask))[:,:,None]
                height += .0045*smooth(d/.014)
        def slope(axis,span):
            return (np.roll(height,1,axis)-np.roll(height,-1,axis))*N/(2*span)
        n = np.dstack((slope(1,w),slope(0,h),np.ones_like(height)))
        n /= np.linalg.norm(n,axis=2,keepdims=True)
        png(folder/f'T_{key}_N.png',n*.5+.5)
        png(folder/f'T_{key}_C.png',np.dstack((1.055*np.maximum(rgb,0)**(1/2.4)-.055,rough)))
