"""Build the original periodic 3N cloud and star lookup texture.

Run python tools/phase3n/clouds.py with NumPy and Pillow. RGB stores
linear density, upper-left relief lighting, and independent stellar flux.
The generated star pattern is decorative and has no astronomical meaning.
"""
from pathlib import Path
import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT/'Saved/phase3n/T_MS_Clouds.png'
N = 1024
axis = (np.arange(N, dtype=np.float32)+.5)/N
U, V = axis[None, :], axis[:, None]


def standard(x):
    return (x-x.mean())/x.std()


def noise(rng, n, u=U, v=V):
    """Smooth, periodic wash, with phase offset to avoid grid alignment."""
    def weights(x):
        p = n*x+np.float32(rng.random())
        a = np.floor(p)
        t = p-a
        i = a.astype('i') % n
        return i, (i+1) % n, t*t*(3-2*t)
    i, I, a = weights(u)
    j, J, b = weights(v)
    grid = rng.uniform(-1, 1, (n,n)).astype('f')
    return standard((1-b)*((1-a)*grid[j,i]+a*grid[j,I])+
                    b*((1-a)*grid[J,i]+a*grid[J,I]))


def puffs(rng, u, v, n):
    """Overlapping spherical caps on a jittered lattice."""
    x, y = n*u, n*v
    ix, iy = np.floor(x).astype('i'), np.floor(y).astype('i')
    dx, dy = x-ix, y-iy
    cx, cy = rng.uniform(.075,.925,(2,n,n))
    radius = rng.uniform(.38,.85,(n,n))
    top = np.full(x.shape, -3., dtype='f')
    for a in (-1,0,1):
        for b in (-1,0,1):
            idx = (iy+b)%n, (ix+a)%n
            d = (dx-a-cx[idx])**2 + 1.37*(dy-b-cy[idx])**2
            np.maximum(top, radius[idx]**2-d, out=top)
    return standard(np.sqrt(np.maximum(.002, top+.16))+.24*top)


def clouds():
    rng = np.random.default_rng(38028)
    def warp():
        return sum(amp*noise(rng,n) for n,amp in
                   [(5,.012),(14,.005),(32,.0024),(78,.0011),(159,.00048)])
    u, v = U+warp(), V+warp()
    banks = .71*noise(rng,5,u,v)+.44*noise(rng,9,u,v)
    large = puffs(rng,u,v,13)
    small = puffs(rng,u,v,32)
    edge = .095*noise(rng,85,u,v)+.044*noise(rng,178)+.017*noise(rng,370)
    mass = standard(banks+.66*large+.34*small+edge)
    # Keep the clear and overcast weather transitions gradual.
    density = .5+.17*standard(mass+.048*(mass**2-1))
    # Read slightly toward the painted light at three length scales. Relief
    # is separate from coverage to keep edges usable at any cloud threshold.
    h = mass+.45*large+.27*small
    def slope(r):
        shift = (r,r//2)
        return np.roll(h,tuple(-k for k in shift),(0,1))-np.roll(h,shift,(0,1))
    light = .34*slope(21)+.49*slope(9)+.62*slope(3)+.24*h
    return density, .5+.17*standard(np.tanh(.54*light))


def stars():
    rng = np.random.default_rng(33794)
    flux = np.zeros((N,N), dtype='f')
    for x,y,z in rng.uniform(size=(810,3)):
        power = .13+.86*z**4
        sigma = .54+.50*power
        i = np.arange(int(x*N)-4, int(x*N)+5)
        j = np.arange(int(y*N)-4, int(y*N)+5)
        r2 = (i+.5-x*N)**2 + (j[:,None]+.5-y*N)**2
        # Subpixel centroids and a restrained halo on the brightest stars.
        val = power*np.exp(-.5*r2/sigma**2)+.034*power**3*np.exp(-.1*r2)
        flux[j[:,None]%N, i%N] += val
    return flux


def generate():
    rgb = np.dstack((*clouds(),stars()))
    return np.rint(255*np.clip(rgb,0,1)).astype('uint8')


if __name__ == '__main__':
    OUT.parent.mkdir(parents=True, exist_ok=True)
    Image.fromarray(generate()).save(OUT)
