"""Original U06 weathering. Local reference photos supply no pixels."""
import bpy
import numpy as np

from plates import SIZES

TILES = {'Slab':(0,0,768,1024), 'Small':(768,0,384,1024), 'Wall':(1152,0,896,1024)}


def area(kind):
    w,d,r = SIZES[kind]
    return w/2-r, r-d/2, d/2-(.034 if kind=='Wall' else r)


def tile(kind,rng):
    _,_,nx,ny = TILES[kind]
    w,d,r = SIZES[kind]
    a,b,c = area(kind)
    j,i = np.mgrid[:ny,:nx]
    x,y = ((i+.5)/nx-.5)*w*1.05, ((j+.5)/ny-.5)*d*1.05

    def noise(z,dy=None):
        step = dy or z
        h = rng.standard_normal((ny//step+2,nx//z+2))
        k,l = i//z,j//step
        p,q = i%z/z,j%step/step
        return ((1-q)*((1-p)*h[l,k]+p*h[l,k+1])+q*((1-p)*h[l+1,k]+p*h[l+1,k+1]))

    def band(t,width):
        return np.exp(-(t/width)**2)

    def mix(a,b,weight):
        return a+(b-a)*weight.clip(0,1)[...,None]

    cloud, fleck, pit, grain = noise(88),noise(12),noise(2),noise(1)
    edge = np.minimum(w/2-abs(x),d/2-abs(y))
    seam = np.minimum.reduce((a-abs(x),y-b,c-y))
    stain = cloud+.56*noise(31)+.4*fleck+.19*pit+.14*grain
    grit = 7*fleck+8*pit+10*grain
    grit += 23*(grain>1.6)-23*(pit< -1.54)
    mortar = mix(np.array([164,157,140]), np.array([99,101,89]), .41+.32*stain)
    mortar += (grit+14*noise(6)+20*(pit>1.54)-15*(grain< -1.58))[...,None]
    if kind=='Slab':
        # Wide aggregate collar, faint transverse joints and a cooler
        # lifting panel. Recesses remain small and unlettered.
        mortar -= (41*band(x+.0006*pit,.0025))[...,None]
        mortar += (14*band(x-.004,.002))[...,None]
        body = mix(np.array([158,162,162]),np.array([123,128,129]),.38+.28*stain)
        body += (.66*grit+3*noise(46,2)+12*(pit>1.4))[...,None]
        # Partial worn impressions in the two ends of the slab.
        slot = np.hypot(np.maximum(abs(x)-.021,0),abs(abs(y)-(c-.052)))-.007
        body -= (45*band(slot,.003)+81*(slot<0)-23*band(slot-.004,.002))[...,None]
        body += (8*band(seam-.029,.002)-10*band(seam-.026,.002))[...,None]
    else:
        rust = (.14 if kind=='Small' else .35)+.27*stain+.17*band(seam,.041)
        body = mix(np.array([57,57,54]),np.array([91,61,43]),rust)
        body += (.86*grit+6*noise(84,3)+3*noise(3,48))[...,None]
        if kind=='Small':
            # Green staining collects in the low seam at the curb side.
            moss = ((.54*stain+.29)*band(y-b,.055)+.11*pit).clip(0,1)
            body = mix(body,np.array([58,76,39]),moss)
            mortar = mix(np.array([53,50,46]),mortar,.33+.56*moss)
            t = .026
            cross = np.maximum(abs((x+y)/t-np.rint((x+y)/t)),abs((x-y)/t-np.rint((x-y)/t)))
            body += ((15*(cross<.31)-8*band(cross-.33,.05))*(seam>.023))[...,None]
        else:
            # Galvin's downhill window has a dark solid cover and a
            # broad pale edge on three sides. Leave the service unmarked.
            mortar += 17
            body += (13*band(seam-.023,.0018)-20*band(seam-.02,.002))[...,None]
        body += (15*band(seam-.011,.002))[...,None]
    result = mix(mortar,body,.5+seam/.004)
    result -= (44*band(edge,.007)+41*band(seam,.009))[...,None]
    result *= (1-.73*band(seam+.00055*pit,.0034))[...,None]
    result += (21*band(edge-.008,.002)+24*band(seam-.006,.0016))[...,None]
    return result.clip(5,255)/255


def draw(path):
    rng = np.random.default_rng(40306)
    pixels = np.ones((1024,2048,4),dtype='f')
    for kind,(x,y,w,h) in TILES.items():
        pixels[y:y+h,x:x+w,:3] = tile(kind,rng)
    image = bpy.data.images.new('Plates',width=2048,height=1024,alpha=False)
    image.pixels.foreach_set(pixels.ravel())
    image.file_format = 'PNG'
    image.filepath_raw = str(path)
    image.save()
    bpy.data.images.remove(image)
