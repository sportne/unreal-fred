"""One verified source and passthrough per affected grid in an integrated run."""

from collections import defaultdict

from .southfronts import c, pivot, publication

SELECTED = {
    "O": (2317194, 2317211),
    "P": (2317226,),
    "Q": (2317139,),
    "V": (2312960,),
    "T": (2317557,),
    "W": (2317054, 2317126),
    "X": (2317116,),
    "AB": (2317281,),
    "AZ": (2316893, 2316913, 2316964, 2316977),
    "BA": (2316983,),
    "BL": (2316686,),
    "BW": (2324578,),
    "CA": (2317670,),
    "CV": (2321801,),
    "EO": (2321822,),
    "EQ": (2320211,),
    "EY": (2310069, 2310965, 2310972, 2310998, 2311045),
    "GG": (2307480,),
    "HS": (2310237,),
    "II": (2317680,),
    "IM": (2324601,),
    "CX": (2316385,),
    "AI": (2312483, 2312489),
}
HIDE = []
_retained = {}


def configure(letters):
    HIDE.clear()
    _retained.clear()
    revised = {f"VGIN:{i}" for label in letters for i in SELECTED.get(label, ())}
    if revised:
        rows = publication()[0]
        HIDE.extend(sorted({rows[k][0] for k in revised}))
        _retained.update(
            {k: v for k, v in rows.items() if k not in revised and v[0] in HIDE}
        )
    return list(HIDE)


def placements():
    for key, (name, _) in _retained.items():
        yield {
            "id": "Building_" + key[5:],
            "mesh": "BlockBuilding_" + key[5:],
            "xyz_cm": pivot(name),
            "rotation": [0, 0, 0],
            "scale": [1, 1, 1],
            "role": "retained",
            "evidence": f"{key} retained from {name}",
        }


def geometry():
    result = {}
    for key, (_, faces) in _retained.items():
        group = defaultdict(list)
        for _, tri, path in faces:
            group[path].append((tuple(map(c.ue, tri)), c.DEFAULT, c.PIGMENT))
        result["BlockBuilding_" + key[5:]] = group
    return result
