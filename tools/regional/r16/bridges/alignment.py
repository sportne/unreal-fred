"""Assign published panels to spans. No changes to road, rail or collision."""
from collections import defaultdict
from profiles import PUBLISH, read, panels
from shape import Mesh, Deck, Frame
import numpy as np

CH = Frame([248.1,119.16],[1,.4797])
RR = Frame([491.85,-480.55],[1,.4901])
US1 = Frame([-878.861267,2036.843143],[.45812088,.88888990])
BLUE = Frame([0,0],[1,0])
OVER = Frame([-160,-1556.5],[1,.14])

FRAMES = {"chatham":CH,"viaduct":RR,"falmouth":US1,"cambridge":US1,
          "median":US1,"north":BLUE,"south":BLUE,"overN":OVER,"overS":OVER}


def pick(tile,i,pair):
    x,y,z = pair.mean(0)
    delta = abs(pair[1,:2]-pair[0,:2])
    if tile in ("C1","C2") and y>0:
        return "chatham",np.sign(CH.local(pair)[:,1].mean())
    if 355<x<650 and -560<y<-400:
        # The middle record ends include short cross-track caps. Preserve
        # existing collision but don't run a false parapet across the tracks.
        return "viaduct",0 if delta[1]>delta[0] else np.sign(RR.local(pair)[:,1].mean())
    if tile=="C320" and y>1600:
        s,t,_ = US1.local(pair).mean(0)
        # The south record break gets continuous outside rails. At the north
        # join the two short shoulder returns are built separately.
        return "falmouth",np.sign(t) if delta[1]>delta[0] else 0
    if tile=="C326" and x>-900:
        t = US1.local(pair)[:,1].mean()
        return ("cambridge",np.sign(t)) if abs(t)>4 else ("median",np.sign(t+.214))
    if tile=="C315" and 720<x<950 and y<-1500:
        # Two carriageways, two successive VGIN records each. Index into
        # the pinned publish, excluding the opposing transverse end caps.
        if i in (1288,1528,1792,2504):
            return "seam",0
        if 1048<=i<1288:
            return "south",-1 if i<1160 else 1
        if 1296<=i<1528:
            return "north",-1 if i<1408 else 1
        if 1536<=i<2048:
            return "north",-1 if i<1792 else 1
        assert 2280<=i<2740
        return "south",-1 if i<2504 else 1
    if tile=="C315" and -215<x<-90 and y<-1500:
        t = OVER.local(pair)[:,1].mean()
        if t<1:
            return "overS",-1 if t<-3 else 1
        return "overN",-1 if t<5 else 1


def extract():
    meshes, sources, runs = {},{},defaultdict(lambda:defaultdict(list))
    for tile in PUBLISH:
        m = meshes[tile] = Mesh(tile)
        sources[tile],raw = read(tile)
        keep = np.ones(len(raw),dtype=bool)
        for rows,pair in panels(tile,raw):
            result = pick(tile,rows[0],pair)
            if result is None:
                continue
            key,side = result
            if side:
                runs[key][side].append(pair)
            keep[rows] = False
        m.kept = raw[keep]
        sources[tile]["retained"] = len(m.kept)
    assert runs.keys()==FRAMES.keys()
    return meshes,sources,{k:Deck(f,runs[k]) for k,f in FRAMES.items()}
