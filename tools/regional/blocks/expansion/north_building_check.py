"""Packed geometry, access and unchanged neighbors on the Amelia–Lewis blocks."""

import json
import sys
import unittest
from collections import Counter, defaultdict
from functools import cache
from itertools import combinations
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from expansion import (
    aafronts,
    abfronts,
    acfronts,
    adfronts,
    aefronts,
    affronts,
    agfronts,
    ahfronts,
    aifronts,
    ajfronts,
    akfronts,
    alfronts,
    amfronts,
    anfronts,
    aofronts,
    apfronts,
    aqfronts,
    arfronts,
    asfronts,
    atfronts,
    aufronts,
    avfronts,
    awfronts,
    axfronts,
    ayfronts,
    azfronts,
    bafronts,
    bbfronts,
    bcfronts,
    bdfronts,
    befronts,
    bffronts,
    bgfronts,
    bhfronts,
    bifronts,
    bjfronts,
    bkfronts,
    blfronts,
    bmfronts,
    bnfronts,
    bofronts,
    bpfronts,
    bqfronts,
    brfronts,
    bsfronts,
    btfronts,
    bufronts,
    bvfronts,
    bwfronts,
    bxfronts,
    byfronts,
    bzfronts,
    cafronts,
    cbfronts,
    ccfronts,
    cdfronts,
    cefronts,
    cffronts,
    cgfronts,
    chfronts,
    cifronts,
    cjfronts,
    ckfronts,
    clfronts,
    cmfronts,
    cnfronts,
    cofronts,
    cpfronts,
    cqfronts,
    crfronts,
    csfronts,
    ctfronts,
    cufronts,
    cvfronts,
    cwfronts,
    cxfronts,
    cyfronts,
    czfronts,
    dafronts,
    dbfronts,
    dcfronts,
    ddfronts,
    defronts,
    dffronts,
    dgfronts,
    dhfronts,
    difronts,
    djfronts,
    dkfronts,
    dlfronts,
    dmfronts,
    dnfronts,
    dofronts,
    dpfronts,
    dqfronts,
    drfronts,
    dsfronts,
    dtfronts,
    dufronts,
    dvfronts,
    dwfronts,
    dxfronts,
    dyfronts,
    dzfronts,
    eafronts,
    ebfronts,
    ecfronts,
    edfronts,
    eefronts,
    effronts,
    egfronts,
    ehfronts,
    eifronts,
    ejfronts,
    ekfronts,
    elfronts,
    emfronts,
    enfronts,
    eofronts,
    epfronts,
    eqfronts,
    erfronts,
    esfronts,
    etfronts,
    eufronts,
    evfronts,
    ewfronts,
    exfronts,
    eyfronts,
    ezfronts,
    fafronts,
    fbfronts,
    fcfronts,
    fdfronts,
    fefronts,
    fffronts,
    fgfronts,
    fhfronts,
    fifronts,
    fjfronts,
    fkfronts,
    flfronts,
    fmfronts,
    fnfronts,
    fofronts,
    fpfronts,
    fqfronts,
    frfronts,
    fsfronts,
    ftfronts,
    fufronts,
    fvfronts,
    fwfronts,
    fxfronts,
    fyfronts,
    fzfronts,
    gafronts,
    gbfronts,
    gcfronts,
    gdfronts,
    gefronts,
    gffronts,
    ggfronts,
    ghfronts,
    gifronts,
    gjfronts,
    gkfronts,
    glfronts,
    gmfronts,
    gnfronts,
    gofronts,
    gpfronts,
    gqfronts,
    grfronts,
    gsfronts,
    gtfronts,
    gufronts,
    gvfronts,
    gwfronts,
    gxfronts,
    gyfronts,
    gzfronts,
    hafronts,
    hbfronts,
    hcfronts,
    hdfronts,
    hefronts,
    hffronts,
    hgfronts,
    hhfronts,
    hifronts,
    hjfronts,
    hkfronts,
    hlfronts,
    hmfronts,
    hnfronts,
    hofronts,
    hpfronts,
    hqfronts,
    hrfronts,
    hsfronts,
    htfronts,
    hufronts,
    hvfronts,
    hwfronts,
    hxfronts,
    hyfronts,
    hzfronts,
    iafronts,
    ibfronts,
    icfronts,
    idfronts,
    iefronts,
    iffronts,
    ifronts,
    igfronts,
    ihfronts,
    iifronts,
    ijfronts,
    ikfronts,
    ilfronts,
    imfronts,
    infronts,
    iofronts,
    ipfronts,
    iqfronts,
    irfronts,
    isfronts,
    itfronts,
    iufronts,
    ivfronts,
    iwfronts,
    ixfronts,
    iyfronts,
    izfronts,
    jafronts,
    jbfronts,
    jcfronts,
    jdfronts,
    jefronts,
    jffronts,
    jfronts,
    jgfronts,
    jhfronts,
    jifronts,
    jjfronts,
    jkfronts,
    jlfronts,
    jmfronts,
    jnfronts,
    jofronts,
    jpfronts,
    jqfronts,
    jrfronts,
    jsfronts,
    kfronts,
    lfronts,
    mfronts,
    nfronts,
    ofronts,
    pfronts,
    qfronts,
    rfronts,
    sfronts,
    sharedc2,
    tfronts,
    ufronts,
    vfronts,
    wfronts,
    xfronts,
    yfronts,
)
from expansion.fronts import c, public, regional
from hanover.building_check import intersections

np = public.np
DISTRICT = (
    ifronts,
    jfronts,
    kfronts,
    lfronts,
    mfronts,
    nfronts,
    ofronts,
    pfronts,
    qfronts,
    rfronts,
    ufronts,
    vfronts,
    sfronts,
    tfronts,
    wfronts,
    xfronts,
    yfronts,
    aafronts,
    abfronts,
    acfronts,
    adfronts,
    aefronts,
    affronts,
    agfronts,
    ahfronts,
    aifronts,
    ajfronts,
    akfronts,
    alfronts,
    amfronts,
    anfronts,
    aofronts,
    apfronts,
    aqfronts,
    arfronts,
    asfronts,
    atfronts,
    aufronts,
    avfronts,
    awfronts,
    axfronts,
    ayfronts,
    azfronts,
    bafronts,
    bbfronts,
    bcfronts,
    bdfronts,
    befronts,
    bffronts,
    bgfronts,
    bhfronts,
    bifronts,
    bjfronts,
    bkfronts,
    blfronts,
    bmfronts,
    bnfronts,
    bofronts,
    bpfronts,
    bqfronts,
    brfronts,
    bsfronts,
    btfronts,
    bufronts,
    bvfronts,
    bwfronts,
    bxfronts,
    byfronts,
    bzfronts,
    cafronts,
    cbfronts,
    ccfronts,
    cdfronts,
    cefronts,
    cffronts,
    cgfronts,
    chfronts,
    cifronts,
    cjfronts,
    ckfronts,
    clfronts,
    cmfronts,
    cnfronts,
    cofronts,
    cpfronts,
    cqfronts,
    crfronts,
    csfronts,
    ctfronts,
    cufronts,
    cvfronts,
    cwfronts,
    cxfronts,
    cyfronts,
    czfronts,
    dafronts,
    dbfronts,
    dcfronts,
    ddfronts,
    defronts,
    dffronts,
    dgfronts,
    dhfronts,
    difronts,
    djfronts,
    dkfronts,
    dlfronts,
    dmfronts,
    dnfronts,
    dofronts,
    dpfronts,
    dqfronts,
    drfronts,
    dsfronts,
    dtfronts,
    dufronts,
    dvfronts,
    dwfronts,
    dxfronts,
    dyfronts,
    dzfronts,
    eafronts,
    ebfronts,
    ecfronts,
    edfronts,
    eefronts,
    effronts,
    egfronts,
    ehfronts,
    eifronts,
    ejfronts,
    ekfronts,
    elfronts,
    emfronts,
    enfronts,
    eofronts,
    epfronts,
    eqfronts,
    erfronts,
    esfronts,
    etfronts,
    eufronts,
    evfronts,
    ewfronts,
    exfronts,
    eyfronts,
    ezfronts,
    fafronts,
    fbfronts,
    fcfronts,
    fdfronts,
    fefronts,
    fffronts,
    fgfronts,
    fhfronts,
    fifronts,
    fjfronts,
    fkfronts,
    flfronts,
    fmfronts,
    fnfronts,
    fofronts,
    fpfronts,
    fqfronts,
    frfronts,
    fsfronts,
    ftfronts,
    fufronts,
    fvfronts,
    fwfronts,
    fxfronts,
    fyfronts,
    fzfronts,
    gafronts,
    gbfronts,
    gcfronts,
    gdfronts,
    gefronts,
    gffronts,
    ggfronts,
    ghfronts,
    gifronts,
    gjfronts,
    gkfronts,
    glfronts,
    gmfronts,
    gnfronts,
    gofronts,
    gpfronts,
    gqfronts,
    grfronts,
    gsfronts,
    gtfronts,
    gufronts,
    gvfronts,
    gwfronts,
    gxfronts,
    gyfronts,
    gzfronts,
    hafronts,
    hbfronts,
    hcfronts,
    hdfronts,
    hefronts,
    hffronts,
    hgfronts,
    hhfronts,
    hifronts,
    hjfronts,
    hkfronts,
    hlfronts,
    hmfronts,
    hnfronts,
    hofronts,
    hpfronts,
    hqfronts,
    hrfronts,
    hsfronts,
    htfronts,
    hufronts,
    hvfronts,
    hwfronts,
    hxfronts,
    hyfronts,
    hzfronts,
    iafronts,
    ibfronts,
    icfronts,
    idfronts,
    iefronts,
    iffronts,
    igfronts,
    ihfronts,
    iifronts,
    ijfronts,
    ikfronts,
    ilfronts,
    imfronts,
    infronts,
    iofronts,
    ipfronts,
    iqfronts,
    irfronts,
    isfronts,
    itfronts,
    iufronts,
    ivfronts,
    iwfronts,
    ixfronts,
    iyfronts,
    izfronts,
    jafronts,
    jbfronts,
    jcfronts,
    jdfronts,
    jefronts,
    jffronts,
    jgfronts,
    jhfronts,
    jifronts,
    jjfronts,
    jkfronts,
    jlfronts,
    jmfronts,
    jnfronts,
    jofronts,
    jpfronts,
    jqfronts,
    jrfronts,
    jsfronts,
)


def included(block, keys):
    return list(keys) + (
        ["Lot:LLoft"] if block is lfronts else list(getattr(block, "ESTIMATES", {}))
    )


@cache
def packed(block, key):
    mesh = block.group.build(key)[0]
    xyz = np.asarray(
        [t for faces in mesh.values() for t, _, _ in faces], dtype="<f4"
    ) * [0.01, -0.01, 0.01]
    return xyz, xyz.min(1), xyz.max(1)


def local(block, key, point, radius):
    xyz, a, b = packed(block, key)
    return xyz[((a <= point + radius) & (b >= point - radius)).all(1)]


def release_block(block):
    # Modules keep their Block and Ground instances alive for the entire run.
    # Retain shared source indexes but drop per-building triangles and local terrain.
    group = block.group
    ground = group.ground.GROUND
    for cached in (
        packed,
        group.build,
        group.obstacles,
        ground.index,
        ground.footprints,
        ground.layers,
        regional.source,
        regional.packed,
    ):
        cached.cache_clear()


def district_blocks():
    for block in DISTRICT:
        try:
            yield block
        finally:
            release_block(block)


class North(unittest.TestCase):
    def tearDown(self):
        # Focused checks also build individual meshes outside the district loops.
        for block in DISTRICT:
            if block.group.build.cache_info().currsize:
                release_block(block)

    def test_coverage(self):
        expected = (
            (ifronts, 29, 21, 404),
            (jfronts, 30, 28, 485),
            (kfronts, 25, 18, 333),
            (lfronts, 11, 16, 232),
            (mfronts, 9, 13, 246),
            (nfronts, 19, 15, 274),
            (ofronts, 9, 22, 535),
            (pfronts, 9, 23, 435),
            (qfronts, 37, 25, 556),
            (rfronts, 30, 17, 485),
            (ufronts, 18, 9, 224),
            (vfronts, 37, 14, 404),
            (sfronts, 13, 10, 180),
            (tfronts, 7, 17, 377),
            (wfronts, 8, 16, 404),
            (xfronts, 12, 9, 341),
            (yfronts, 25, 14, 344),
            (aafronts, 11, 9, 236),
            (abfronts, 63, 28, 668),
            (acfronts, 53, 20, 577),
            (adfronts, 49, 19, 562),
            (aefronts, 43, 11, 403),
            (affronts, 11, 8, 308),
            (agfronts, 26, 8, 198),
            (ahfronts, 1, 0, 0),
            (aifronts, 9, 15, 219),
            (ajfronts, 4, 11, 555),
            (akfronts, 36, 8, 254),
            (alfronts, 6, 7, 137),
            (amfronts, 31, 15, 384),
            (anfronts, 28, 12, 293),
            (aofronts, 23, 13, 284),
            (apfronts, 43, 24, 367),
            (aqfronts, 41, 17, 446),
            (arfronts, 60, 24, 732),
            (asfronts, 17, 17, 472),
            (atfronts, 45, 33, 713),
            (aufronts, 35, 16, 293),
            (avfronts, 0, 0, 0),
            (awfronts, 4, 4, 46),
            (axfronts, 30, 27, 278),
            (ayfronts, 1, 3, 27),
            (azfronts, 24, 25, 380),
            (bafronts, 77, 52, 717),
            (bbfronts, 38, 36, 600),
            (bcfronts, 0, 0, 0),
            (bdfronts, 8, 25, 292),
            (befronts, 45, 22, 560),
            (bffronts, 41, 17, 378),
            (bgfronts, 34, 12, 304),
            (bhfronts, 40, 30, 523),
            (bifronts, 15, 20, 250),
            (bjfronts, 24, 12, 194),
            (bkfronts, 10, 8, 98),
            (blfronts, 7, 16, 177),
            (bmfronts, 0, 0, 0),
            (bnfronts, 36, 17, 268),
            (bofronts, 53, 33, 650),
            (bpfronts, 43, 25, 504),
            (bqfronts, 48, 18, 427),
            (brfronts, 0, 0, 0),
            (bsfronts, 0, 0, 0),
            (btfronts, 42, 22, 677),
            (bufronts, 27, 18, 251),
            (bvfronts, 45, 24, 509),
            (bwfronts, 44, 24, 513),
            (bxfronts, 38, 18, 372),
            (byfronts, 31, 33, 614),
            (bzfronts, 37, 18, 384),
            (cafronts, 33, 22, 470),
            (cbfronts, 80, 32, 735),
            (ccfronts, 66, 27, 630),
            (cdfronts, 61, 24, 571),
            (cefronts, 32, 21, 453),
            (cffronts, 29, 12, 300),
            (cgfronts, 34, 16, 427),
            (chfronts, 38, 12, 286),
            (cifronts, 28, 13, 342),
            (cjfronts, 35, 27, 444),
            (ckfronts, 44, 23, 603),
            (clfronts, 47, 21, 475),
            (cmfronts, 50, 22, 535),
            (cnfronts, 44, 24, 485),
            (cofronts, 50, 26, 494),
            (cpfronts, 0, 0, 0),
            (cqfronts, 100, 38, 911),
            (crfronts, 30, 13, 268),
            (csfronts, 29, 20, 332),
            (ctfronts, 27, 23, 354),
            (cufronts, 18, 13, 192),
            (cvfronts, 5, 20, 212),
            (cwfronts, 40, 21, 432),
            (cxfronts, 67, 34, 699),
            (cyfronts, 45, 25, 645),
            (czfronts, 39, 25, 511),
            (dafronts, 60, 21, 535),
            (dbfronts, 58, 19, 620),
            (dcfronts, 22, 8, 146),
            (ddfronts, 44, 18, 561),
            (defronts, 46, 15, 493),
            (dffronts, 38, 16, 456),
            (dgfronts, 37, 15, 618),
            (dhfronts, 46, 19, 463),
            (difronts, 48, 15, 454),
            (djfronts, 12, 11, 187),
            (dkfronts, 15, 10, 233),
            (dlfronts, 15, 6, 331),
            (dmfronts, 15, 6, 163),
            (dnfronts, 10, 7, 119),
            (dofronts, 90, 33, 912),
            (dpfronts, 21, 12, 236),
            (dqfronts, 99, 50, 1163),
            (drfronts, 5, 7, 302),
            (dsfronts, 3, 6, 361),
            (dtfronts, 61, 32, 802),
            (dufronts, 76, 32, 659),
            (dvfronts, 102, 35, 815),
            (dwfronts, 43, 15, 263),
            (dxfronts, 34, 14, 209),
            (dyfronts, 62, 26, 594),
            (dzfronts, 16, 15, 295),
            (eafronts, 41, 36, 587),
            (ebfronts, 90, 32, 630),
            (ecfronts, 75, 34, 603),
            (edfronts, 29, 14, 320),
            (eefronts, 20, 9, 153),
            (effronts, 72, 30, 633),
            (egfronts, 25, 12, 216),
            (ehfronts, 40, 14, 274),
            (eifronts, 42, 15, 295),
            (ejfronts, 25, 11, 193),
            (ekfronts, 73, 40, 608),
            (elfronts, 45, 16, 927),
            (emfronts, 0, 0, 0),
            (enfronts, 7, 9, 140),
            (eofronts, 25, 36, 1303),
            (epfronts, 0, 0, 0),
            (eqfronts, 1, 1, 149),
            (erfronts, 0, 0, 0),
            (esfronts, 4, 8, 75),
            (etfronts, 12, 10, 160),
            (eufronts, 11, 9, 134),
            (evfronts, 18, 9, 98),
            (ewfronts, 41, 30, 416),
            (exfronts, 15, 6, 186),
            (eyfronts, 56, 63, 1565),
            (ezfronts, 45, 20, 421),
            (fafronts, 42, 17, 370),
            (fbfronts, 29, 15, 391),
            (fcfronts, 48, 15, 324),
            (fdfronts, 47, 21, 435),
            (fefronts, 43, 17, 586),
            (fffronts, 63, 20, 539),
            (fgfronts, 34, 18, 451),
            (fhfronts, 50, 23, 522),
            (fifronts, 1, 4, 203),
            (fjfronts, 24, 15, 234),
            (fkfronts, 1, 1, 25),
            (flfronts, 10, 10, 159),
            (fmfronts, 20, 20, 294),
            (fnfronts, 0, 13, 0),
            (fofronts, 40, 16, 306),
            (fpfronts, 16, 10, 187),
            (fqfronts, 35, 15, 238),
            (frfronts, 34, 17, 251),
            (fsfronts, 35, 15, 278),
            (ftfronts, 21, 11, 215),
            (fufronts, 39, 16, 383),
            (fvfronts, 70, 30, 999),
            (fwfronts, 28, 14, 339),
            (fxfronts, 39, 13, 365),
            (fyfronts, 38, 16, 351),
            (fzfronts, 47, 15, 378),
            (gafronts, 37, 17, 367),
            (gbfronts, 35, 17, 411),
            (gcfronts, 48, 18, 483),
            (gdfronts, 23, 9, 323),
            (gefronts, 9, 16, 178),
            (gffronts, 12, 13, 214),
            (ggfronts, 10, 10, 162),
            (ghfronts, 3, 2, 30),
            (gifronts, 6, 8, 89),
            (gjfronts, 29, 12, 297),
            (gkfronts, 31, 13, 300),
            (glfronts, 25, 14, 319),
            (gmfronts, 27, 17, 370),
            (gnfronts, 6, 10, 93),
            (gofronts, 2, 3, 49),
            (gpfronts, 12, 13, 155),
            (gqfronts, 15, 10, 177),
            (grfronts, 1, 2, 52),
            (gsfronts, 31, 15, 312),
            (gtfronts, 50, 18, 432),
            (gufronts, 3, 12, 110),
            (gvfronts, 2, 2, 30),
            (gwfronts, 7, 7, 167),
            (gxfronts, 2, 8, 63),
            (gyfronts, 4, 4, 110),
            (gzfronts, 27, 15, 218),
            (hafronts, 15, 12, 214),
            (hbfronts, 37, 15, 274),
            (hcfronts, 20, 9, 155),
            (hdfronts, 60, 23, 508),
            (hefronts, 1, 1, 32),
            (hffronts, 21, 33, 1700),
            (hgfronts, 88, 67, 1057),
            (hhfronts, 5, 5, 59),
            (hifronts, 71, 56, 2391),
            (hjfronts, 28, 28, 411),
            (hkfronts, 63, 63, 936),
            (hlfronts, 152, 105, 1796),
            (hmfronts, 51, 34, 934),
            (hnfronts, 2, 2, 12),
            (hofronts, 35, 21, 289),
            (hpfronts, 36, 12, 304),
            (hqfronts, 4, 4, 50),
            (hrfronts, 15, 12, 196),
            (hsfronts, 178, 112, 6309),
            (htfronts, 43, 19, 437),
            (hufronts, 112, 54, 1158),
            (hvfronts, 4, 7, 206),
            (hwfronts, 24, 24, 363),
            (hxfronts, 5, 4, 78),
            (hyfronts, 20, 20, 210),
            (hzfronts, 29, 14, 450),
            (iafronts, 66, 32, 702),
            (ibfronts, 91, 35, 1054),
            (icfronts, 49, 21, 644),
            (idfronts, 12, 11, 245),
            (iefronts, 18, 21, 273),
            (iffronts, 15, 2, 126),
            (igfronts, 3, 6, 334),
            (ihfronts, 2, 1, 13),
            (iifronts, 17, 9, 147),
            (ijfronts, 13, 16, 248),
            (ikfronts, 9, 8, 100),
            (ilfronts, 5, 8, 116),
            (imfronts, 23, 8, 257),
            (infronts, 10, 6, 131),
            (iofronts, 52, 51, 532),
            (ipfronts, 3, 3, 79),
            (iqfronts, 2, 2, 14),
            (irfronts, 11, 11, 285),
            (isfronts, 22, 24, 383),
            (itfronts, 12, 12, 180),
            (iufronts, 25, 25, 372),
            (ivfronts, 20, 14, 335),
            (iwfronts, 8, 2, 61),
            (ixfronts, 38, 20, 369),
            (iyfronts, 45, 25, 606),
            (izfronts, 19, 19, 414),
            (jafronts, 24, 22, 404),
            (jbfronts, 14, 7, 187),
            (jcfronts, 36, 59, 624),
            (jdfronts, 14, 20, 528),
            (jefronts, 34, 11, 191),
            (jffronts, 3, 4, 54),
            (jgfronts, 0, 0, 0),
            (jhfronts, 5, 1, 52),
            (jifronts, 3, 3, 106),
            (jjfronts, 1, 1, 98),
            (jkfronts, 1, 1, 20),
            (jlfronts, 14, 5, 156),
            (jmfronts, 1, 1, 31),
            (jnfronts, 1, 1, 27),
            (jofronts, 1, 1, 4),
            (jpfronts, 1, 1, 16),
            (jqfronts, 3, 1, 16),
            (jrfronts, 1, 0, 0),
            (jsfronts, 1, 1, 35),
        )
        counts = {b: (owners, doors, panels) for b, owners, doors, panels in expected}
        self.assertCountEqual([row[0] for row in expected], DISTRICT)
        for block in district_blocks():
            rows = list(block.placements())
            shapes = block.geometry()
            actual = (
                len(block.TARGETS),
                len(list(block.entrances())),
                sum(len(block.panels(k)) for k in block.TARGETS),
            )
            with self.subTest(block=block.group.label):
                self.assertEqual(actual, counts[block])
            self.assertEqual(set(shapes), {r["mesh"] for r in rows})
            self.assertEqual(len(rows), len(shapes))
            self.assertEqual(
                {r["id"][9:] for r in rows if r["role"] == "exterior"},
                {k[5:] for k in block.TARGETS}
                | (
                    {"LLoft"}
                    if block is lfronts
                    else {k[4:] for k in getattr(block, "ESTIMATES", {})}
                ),
            )
            self.assertTrue(all(r["xyz_cm"] == [0, 0, -1000] for r in rows))
            del shapes
        self.assertNotIn("VGIN:2317469", ifronts.TARGETS)
        for i in jfronts.PRIOR_PARTS:
            self.assertNotIn(f"VGIN:{i}", jfronts.TARGETS)

    def test_adopted(self):
        seen = set()
        index = regional.catalog()[0]
        for block in district_blocks():
            seen_here = set(block.TARGETS)
            self.assertFalse(seen & seen_here, block.group.label)
            seen.update(seen_here)
            for owner in getattr(block, "PROTECTED", ()):
                self.assertNotIn(regional.owner(owner), seen_here)
            for key in seen_here:
                if key in index:
                    batch = index[key]["batch"]
                    self.assertNotIn(key, regional.installed(batch)[1], (key, batch))
            for i in sharedc2.SELECTED.get(block.group.label, ()):
                self.assertIn(regional.owner(i), seen_here)

    def test_preserved(self):
        others = jfronts.sources().keys() - jfronts.TARGETS.keys()
        self.assertEqual(len(others), 4)
        for key in others:
            trim = defaultdict(list)
            c.detail(key, jfronts.prior()[key][1], fittings=trim)
            revised = jfronts.group.build(key)[0]
            installed = c.geometry()["BlockBuilding_" + key[5:]]
            self.assertEqual(installed.keys(), trim.keys() | revised.keys())
            for path, faces in installed.items():
                self.assertEqual(
                    Counter(faces),
                    Counter(revised.get(path, []) + trim[path]),
                    (key, path),
                )

    def test_william(self):
        others = lfronts.sources().keys() - lfronts.TARGETS.keys()
        self.assertEqual(len(others), 16)
        self.assertFalse(lfronts.sources().keys() & mfronts.sources().keys())
        for key in others:
            old = lfronts.sources()[key][1]
            new = lfronts.group.build(key)[0]
            self.assertEqual(
                Counter(
                    (path, tuple(map(c.ue, t)), c.DEFAULT, c.PIGMENT)
                    for _, t, path in old
                ),
                Counter((path, *row) for path, rows in new.items() for row in rows),
                key,
            )

    def test_shared_selection(self):
        # Mirror pair.configure's routing. A shared shell may occur in
        # BLOCKS, but it must never reach the regional owner lookup.
        import importlib

        for label, keys in sharedc2.SELECTED.items():
            b = importlib.import_module("expansion." + label.lower() + "fronts")
            chosen = getattr(b, "REGIONAL", b.BLOCKS[label])
            self.assertFalse(set(chosen) & set(keys), label)
            self.assertTrue(set(keys) <= set(b.BLOCKS[label]), label)

    def test_charlotte(self):
        rows = sharedc2.publication()[0]
        index = json.loads(c.INDEX.read_bytes())["rows"]
        for letters, n in (
            ("OPQ", 12),
            ("OPQV", 11),
            ("V", 9),
            (("AB",), 5),
            (("AI",), 8),
            (("AZ",), 11),
            (("BA",), 9),
            (("BA", "AZ"), 10),
            (("BL",), 4),
            (("BL", "AZ", "BA"), 9),
            (("BW",), 4),
            (("CA",), 4),
            (("CA", "BL"), 3),
            (("CV",), 4),
            (("BW", "CV"), 3),
            (("CX",), 4),
            (("CX", "CA", "BL"), 2),
            (("EO",), 4),
            (("EO", "EQ"), 3),
            (("EQ",), 4),
            (("EQ", "CV", "BW"), 2),
            (("EY",), 2),
            (("GG",), 6),
            (("HS",), 6),
            (("GG", "EY", "HS"), 0),
            (("II",), 5),
            (("IM",), 4),
            (("II", "IM"), 9),
            (tuple(sharedc2.SELECTED), 0),
        ):
            revised = {
                f"VGIN:{i}" for label in letters for i in sharedc2.SELECTED[label]
            }
            hides = sharedc2.configure(letters)
            self.assertCountEqual(hides, {rows[k][0] for k in revised})
            retained = {k for batch in hides for k in index[batch]["ids"]} - revised
            mesh = sharedc2.geometry()
            self.assertEqual(len(mesh), n)
            placements = list(sharedc2.placements())
            self.assertCountEqual(
                [p["id"] for p in placements], {"Building_" + k[5:] for k in retained}
            )
            self.assertCountEqual([p["mesh"] for p in placements], mesh.keys())
            for placement in placements:
                key = "VGIN:" + placement["id"][9:]
                batch = rows[key][0]
                self.assertEqual(placement["role"], "retained")
                self.assertEqual(placement["mesh"], "BlockBuilding_" + key[5:])
                self.assertEqual(placement["xyz_cm"], index[batch]["pivot"])
            for k, (batch, old) in rows.items():
                if k in revised or batch not in hides:
                    self.assertNotIn("BlockBuilding_" + k[5:], mesh)
                    continue
                new = mesh["BlockBuilding_" + k[5:]]
                self.assertEqual(
                    Counter(
                        (path, tuple(map(c.ue, t)), c.DEFAULT, c.PIGMENT)
                        for _, t, path in old
                    ),
                    Counter(
                        (path, *row) for path, faces in new.items() for row in faces
                    ),
                    k,
                )
        sharedc2.configure(())

    def test_transfer(self):
        for block in district_blocks():
            for key in included(block, block.sources()):
                seen = set()
                for path, faces in block.group.build(key)[0].items():
                    self.assertTrue(
                        (c.ROOT / "Content" / (path[6:] + ".uasset")).is_file(), path
                    )
                    a = np.concatenate(
                        tuple(map(np.asarray, zip(*faces))), axis=2
                    ).astype("<f4")
                    self.assertEqual(a.shape, (len(faces), 3, 8))
                    self.assertTrue(np.isfinite(a).all())
                    xyz = a[:, :, :3]
                    areas = np.linalg.norm(
                        np.cross(xyz[:, 1] - xyz[:, 0], xyz[:, 2] - xyz[:, 0]), axis=1
                    )
                    self.assertGreater(areas.min(), 1e-6, (key, path))
                    seen.update(frozenset(p.tobytes() for p in tri) for tri in xyz)
                self.assertEqual(len(seen), len(packed(block, key)[0]), key)

    def test_thresholds(self):
        for block in district_blocks():
            for key, p in block.entrances():
                for x in (-0.43 * p.w, 0, 0.43 * p.w):
                    origin = np.array(p.pt(x, 1.2, 0))
                    rise = p.origin[2] - block.group.grade(p, x, p.depth + 0.08)
                    if (
                        block
                        in (
                            kfronts,
                            nfronts,
                            ofronts,
                            ufronts,
                            sfronts,
                            tfronts,
                            yfronts,
                            ajfronts,
                            alfronts,
                            aqfronts,
                            atfronts,
                            blfronts,
                            cmfronts,
                            cqfronts,
                            dpfronts,
                            drfronts,
                            dsfronts,
                            dtfronts,
                            clfronts,
                            eofronts,
                            ezfronts,
                            fffronts,
                            fofronts,
                            fpfronts,
                            fqfronts,
                            fxfronts,
                            grfronts,
                            hlfronts,
                            jsfronts,
                            hyfronts,
                            iofronts,
                            igfronts,
                        )
                        and rise > 0.20
                    ) or (block is jifronts and p.indices == (1, 6, 0)):
                        pos = np.array(p.pt(x, 0, p.depth + 0.35))
                        hits = intersections(
                            local(block, key, pos, 1.2), pos, [0, 0, 1]
                        )
                        rise = -max(s for s in hits if s < 0.1)
                        self.assertAlmostEqual(
                            rise,
                            0.036 if key == "VGIN:2307907" else 0.102,
                            delta=0.0001,
                        )
                    self.assertTrue(0 < rise < 0.20, (key, p.indices, x, rise))
                    # Check all posts, trim and returns emitted with the
                    # building, in addition to any separate porch owner.
                    shell = local(block, key, origin, 2.915)
                    own = intersections(shell, origin, [*p.n, 0])
                    self.assertFalse(
                        ((own > p.depth + 0.011) & (own < 2.915)).any(),
                        (key, p.indices, x, own),
                    )
                # A narrow post can fit between the centre and jamb rays.
                # Check the two intermediate lines within 2 m of the outer wall.
                approach = (
                    (-0.43 * p.w, 1.2, 3.9),
                    (0, 1.2, 3.9),
                    (0.43 * p.w, 1.2, 3.9),
                    (-0.20 * p.w, 1.1, p.depth + 2.0),
                    (0.20 * p.w, 1.1, p.depth + 2.0),
                )
                center = np.array(p.pt(0, 1.2, 0))
                for i in getattr(block, "PORCHES", ()):
                    xyz = local(block, f"VGIN:{i}", center, 3.9 + p.w / 2)
                    if not len(xyz):
                        continue
                    for x, height, reach in approach:
                        origin = np.array(p.pt(x, height, 0))
                        hits = intersections(xyz, origin, [*p.n, 0])
                        self.assertFalse(
                            ((hits > p.depth) & (hits < reach)).any(),
                            (key, i, p.indices, x, hits),
                        )

    def test_forbes_gallery(self):
        entry = next(
            q for q in gsfronts.panels("VGIN:2322112") if q.mat == "BalconyDoor"
        )
        for x in (-0.388, 0, 0.388):
            at = np.array(entry.pt(x, 0, entry.depth + 0.531))
            hits = intersections(
                local(gsfronts, "VGIN:2322113", at, 1.35), at, [0, 0, 1]
            )
            self.assertAlmostEqual(-max(h for h in hits if h < 0), 0.106, delta=0.001)

    def test_dixon_galleries(self):
        for owner, slab in ((2316369, 2316361), (2317607, 2317607)):
            p = next(
                q for q in cyfronts.panels(f"VGIN:{owner}") if q.mat == "BalconyDoor"
            )
            for x in (-0.41, 0, 0.41):
                pt = np.array(p.pt(x, 0, p.depth + 0.521))
                hits = intersections(
                    local(cyfronts, f"VGIN:{slab}", pt, 1.65), pt, [0, 0, 1]
                )
                self.assertAlmostEqual(
                    max(t for t in hits if t < 0.09), -0.106, delta=0.0001
                )

    def test_raised_entries(self):
        for owner, (depth, count, width, _, _) in kfronts.PORTICOS.items():
            key = f"VGIN:{owner}"
            door = next(p for p in kfronts.panels(key) if p.mat == "HouseDoor")
            for x in (-width * 0.48, 0, width * 0.48):
                z = door.origin[2]
                for i in range(count):
                    d = door.depth + depth + i * 0.346 - 0.13
                    pos = np.array(door.pt(x, 0, d))
                    hits = intersections(local(kfronts, key, pos, 1.5), pos, [0, 0, 1])
                    elevation = door.origin[2] + max(s for s in hits if s < 0.10)
                    self.assertTrue(
                        0.04 < z - elevation < 0.20, (key, x, i, z - elevation)
                    )
                    z = elevation
                toe = kfronts.group.grade(door, x, d + 0.14)
                self.assertTrue(0.035 < z - toe < 0.20, (key, x, z - toe))

    def test_washington_steps(self):
        for block, key, bay, landing, tread, rise, half, count in (
            (ajfronts, "VGIN:2312506", 11, 0.681, 0.294, 0.182, 0.986, 3),
            (alfronts, "VGIN:2312759", 0, 0.746, 0.347, 0.14, 1.365, 3),
            (aqfronts, "VGIN:2324479", 4, 0.94, 0.293, 0.134, 1.3175, 4),
        ):
            door = next(
                p
                for p in block.panels(key)
                if p.indices[0] == bay and p.mat == "HouseDoor"
            )
            for x in (-half + 0.01, 0, half - 0.01):
                for k in range(count):
                    d = door.depth + landing + tread * k - 0.105
                    pt = np.array(door.pt(x, 0, d))
                    hits = intersections(local(block, key, pt, 1.5), pt, [0, 0, 1])
                    self.assertAlmostEqual(
                        max(t for t in hits if t < 0.1), -0.102 - k * rise, delta=1.0e-4
                    )
                toe = block.group.grade(door, x, d + 0.13)
                delta = door.origin[2] - 0.102 - (count - 1) * rise - toe
                self.assertTrue(0.08 < delta < 0.2, (key, x, delta))

    def test_balconies(self):
        # The four vertical bays on Amelia have a raised door at each floor.
        panels = affronts.panels("VGIN:2312567")
        doors = [q for q in panels if q.mat == "BalconyDoor"]
        self.assertEqual(
            {p.indices for p in doors},
            {(i, 1, k) for i in (5, 11, 15, 21) for k in range(1, 5)},
        )
        for block, key, count in (
            (affronts, "VGIN:2312567", 16),
            (ajfronts, "VGIN:2312491", 68),
            (ajfronts, "VGIN:2312506", 88),
            (byfronts, "VGIN:2316600", 30),
            (byfronts, "VGIN:2316496", 1),
            (cefronts, "VGIN:2311218", 2),
            (eofronts, "VGIN:2321993", 161),
            (eyfronts, "VGIN:2311045", 24),
            (eyfronts, "VGIN:2311050", 20),
            (eyfronts, "VGIN:2311094", 114),
            (eyfronts, "VGIN:2311113", 20),
        ):
            doors = [p for p in block.panels(key) if p.mat == "BalconyDoor"]
            self.assertEqual(len(doors), count)
            if block in (ajfronts, byfronts, eofronts, eyfronts):
                # Avoid mirrored pairs of too-close stacks at the setbacks.
                decks = [
                    public.sh.Polygon(
                        [
                            p.pt(x, 0, p.depth + d)[:2]
                            for x, d in (
                                (-1.39, 0.002),
                                (1.39, 0.002),
                                (1.39, 1.293),
                                (-1.39, 1.293),
                            )
                        ]
                    )
                    for p in doors
                    if p.indices[-1] == 1
                ]
                for a, b in combinations(decks, 2):
                    self.assertGreater(a.distance(b), 1.65)
            for p in doors:
                pt = np.array(p.pt(0, 0, p.depth + 0.53))
                hits = intersections(local(block, key, pt, 1.36), pt, [0, 0, 1])
                self.assertAlmostEqual(
                    max(t for t in hits if t < 0.02), -0.081, delta=1.0e-4
                )

        key = "VGIN:2316686"
        doors = [p for p in blfronts.panels(key) if p.mat == "BalconyDoor"]
        self.assertEqual(len(doors), 11)
        for p in doors:
            for x in (-p.w * 0.42, 0, p.w * 0.42):
                pt = np.array(p.pt(x, 0, p.depth + 0.53))
                hits = intersections(local(blfronts, key, pt, 1.36), pt, [0, 0, 1])
                self.assertAlmostEqual(
                    max(t for t in hits if t < 0.02), -0.106, delta=1e-4
                )
        for owner, portico in bafronts.PORTICOS.items():
            door = next(
                p
                for p in bafronts.panels(f"VGIN:{owner}")
                if p.mat == "HouseDoor" and p.indices[0] == 4
            )
            porch = bafronts.walls(bafronts.group.site(portico))[2]
            delta = np.array(porch.pt(porch.w / 2, 0, 0)[:2]) - np.array(
                door.origin[:2]
            )
            self.assertLess(abs(delta @ (door.n[1], -door.n[0])), 0.01)
            self.assertTrue(1.49 < delta @ door.n < 1.84)
        for owner in bafronts.MIA.keys() | bafronts.SOPHIA.keys():
            key = f"VGIN:{owner}"
            doors = [p for p in bafronts.panels(key) if p.mat == "BalconyDoor"]
            self.assertEqual(len(doors), 1)
            p = doors[0]
            for x in (-p.w * 0.42, 0, p.w * 0.42):
                pt = np.array(p.pt(x, 0, p.depth + 0.711))
                hits = intersections(local(bafronts, key, pt, 1.36), pt, [0, 0, 1])
                self.assertAlmostEqual(
                    max(t for t in hits if t < 0.02), -0.066, delta=1e-4
                )

    def test_wolfe_entries(self):
        for owner, plan in cmfronts.PLANS.items():
            if not plan.landing:
                continue
            key = f"VGIN:{owner}"
            door = next(p for p in cmfronts.panels(key) if p.mat == "HouseDoor")
            for x in (-0.749, 0, 0.749):
                pt = np.array(door.pt(x, 0, door.depth + 1.18))
                hits = intersections(local(cmfronts, key, pt, 1.25), pt, [0, 0, 1])
                step = max(h for h in hits if h < 0)
                self.assertTrue(0.09 < -step - 0.102 < 0.19, (key, x, step))
                toe = cmfronts.group.grade(door, x, door.depth + 1.28)
                self.assertTrue(
                    0.035 < pt[2] + step - toe < 0.195, (key, x, pt[2] + step - toe)
                )

    def test_highway_fronts(self):
        # A square obstacle mask used to silently suppress both rows of
        # windows around the rounded shoulder of the showroom.
        lights = gwfronts.panels("VGIN:2320452")
        self.assertEqual(
            {p.indices for p in lights if 5 <= p.indices[0] <= 9},
            {(i, 0, floor) for i in range(5, 10) for floor in (0, 1)},
        )
        self.assertEqual(
            {
                p.indices
                for key, p in gufronts.entrances()
                if key == "VGIN:2320535" and p.indices[0] == 28
            },
            {(28, bay, 0) for bay in (3, 11, 19)},
        )

    def test_wellford(self):
        key = "VGIN:2320378"
        shape = gofronts.group.site(2320378)
        a = packed(gofronts, key)[0]
        pts = a[a[:, :, 2] >= a[:, :, 2].max() - 2.84]
        self.assertGreater(len(pts), 40)
        for x, y in np.unique(pts[:, :2], axis=0):
            self.assertTrue(gofronts.h.sh.contains_xy(shape, x, y), (x, y))

    def test_monitor(self):
        key = "VGIN:2309187"
        shape = fjfronts.group.site(2309187)
        a = packed(fjfronts, key)[0]
        # Isolate the glazed lantern and mechanicals above the projecting cornice.
        pts = a[a[:, :, 2] >= a[:, :, 2].max() - 1.87]
        self.assertGreater(len(pts), 40)
        for x, y in np.unique(pts[:, :2], axis=0):
            self.assertTrue(fjfronts.h.sh.contains_xy(shape, x, y), (x, y))

    def test_shaw_steps(self):
        for block, count in ((hyfronts, 20), (iofronts, 51)):
            count_actual = 0
            for key, p in block.entrances():
                count_actual += 1
                reach = p.depth + 1.28
                for x in (-0.67, 0, 0.67):
                    pt = np.array(p.pt(x, 0, reach))
                    hits = intersections(local(block, key, pt, 2.1), pt, [0, 0, 1])
                    tread = max(t for t in hits if t < 0.02)
                    rise = pt[2] + tread - block.group.grade(p, x, reach)
                    self.assertTrue(0.03 < rise < 0.20, (key, x, rise))
            self.assertEqual(count, count_actual)

    def test_king_stair(self):
        key, p = next(iter(jsfronts.entrances()))
        depth = p.depth + 1.474
        for x in (-0.811, 0, 0.811):
            pt = np.array(p.pt(x, 0, depth))
            hits = intersections(local(jsfronts, key, pt, 2.14), pt, [0, 0, 1])
            step = max(t for t in hits if t < 0.02)
            rise = pt[2] + step - jsfronts.group.grade(p, x, depth)
            self.assertTrue(0.03 < rise < 0.20, (key, x, rise))

    def test_greenbrier(self):
        for b in (jcfronts, jdfronts):
            for key in b.TARGETS:
                for p in b.panels(key):
                    if p.mat != "BalconyDoor":
                        continue
                    for x in (-0.46, 0, 0.46):
                        pt = np.array(p.pt(x, 0, p.depth + 0.65))
                        hits = intersections(local(b, key, pt, 1.2), pt, [0, 0, 1])
                        self.assertAlmostEqual(
                            max(t for t in hits if t < 0), -0.081, delta=0.001
                        )

    def test_beatson(self):
        for b, count in (
            (flfronts, 10),
            (fmfronts, 20),
            (fnfronts, 13),
            (hjfronts, 28),
            (hkfronts, 63),
            (hlfronts, 83),
            (hwfronts, 24),
            (isfronts, 14),
            (itfronts, 12),
            (iufronts, 25),
            (iyfronts, 8),
            (izfronts, 12),
            (jafronts, 21),
        ):
            keys = included(
                b,
                b.town.targets
                if b in (hlfronts, isfronts, iyfronts, izfronts, jafronts)
                else b.TARGETS,
            )
            self.assertEqual(len(keys), count)
            self.assertEqual(len([k for k, _ in b.entrances() if k in keys]), count)
            for key in keys:
                (balcony,) = [p for p in b.panels(key) if p.mat == "BalconyDoor"]
                for x in (-0.445, 0, 0.445):
                    pt = np.array(balcony.pt(x, 0, balcony.depth + 0.618))
                    hits = intersections(local(b, key, pt, 1.456), pt, [0, 0, 1])
                    self.assertAlmostEqual(
                        max(t for t in hits if t < 0), -0.081, delta=0.001
                    )
        for a, k in enumerate(fnfronts.ESTIMATES):
            for l in list(fnfronts.ESTIMATES)[:a]:
                self.assertLess(
                    (fnfronts.ESTIMATES[k] & fnfronts.ESTIMATES[l]).area, 0.00001
                )

    def test_cobblestone(self):
        from expansion.cobblestone import COURTS

        for i, (front, _, _, _) in COURTS.items():
            block = (
                drfronts
                if i in drfronts.PLANS
                else (igfronts if i in igfronts.PLANS else dsfronts)
            )
            key = f"VGIN:{i}"
            balconies = 0
            for panel in block.panels(key):
                if panel.mat == "HouseDoor" and panel.indices[0] == front:
                    self.toe(block, key, panel, 0.896 if i == 2315738 else 1.35, 1.544)
                if panel.mat != "BalconyDoor":
                    continue
                balconies += 1
                for x in (-0.45, 0, 0.45):
                    pt = np.array(panel.pt(x, 0, panel.depth + 0.581))
                    hits = intersections(local(block, key, pt, 0.646), pt, [0, 0, 1])
                    self.assertAlmostEqual(
                        max(v for v in hits if v < 0), -0.081, delta=0.001
                    )
            self.assertGreaterEqual(balconies, 15)
        key = "VGIN:2309228"
        entry = next(
            p
            for p in dpfronts.panels(key)
            if p.mat == "HouseDoor" and p.indices == (2, 1, 0)
        )
        self.toe(dpfronts, key, entry, 2.375, 2.776)

    def toe(self, block, key, door, half, reach):
        for x in (-half, 0, half):
            pt = np.array(door.pt(x, 0, door.depth + reach - 0.111))
            hits = intersections(local(block, key, pt, 1.4), pt, [0, 0, 1])
            step = max(v for v in hits if v < 0)
            toe = block.group.grade(door, x, door.depth + reach + 0.023)
            self.assertTrue(
                0.033 < pt[2] + step - toe < 0.195, (key, x, pt[2] + step - toe)
            )

    def test_forbes_steps(self):
        key = "VGIN:2322048"
        door = next(
            p
            for p in grfronts.panels(key)
            if p.mat == "HouseDoor" and p.indices == (0, 2, 0)
        )
        self.toe(grfronts, key, door, 1.62, 2.231)

    def test_uphill_windows(self):
        row = {
            p.indices: p for p in ijfronts.panels("VGIN:2317356")
            if p.indices[0] == 0 and p.indices[-1] == 0
        }
        neighbor = row[0, 2, 0]
        for bay in (0, 1):
            pane = row[0, bay, 0]
            self.assertAlmostEqual(
                pane.origin[2] + pane.h, neighbor.origin[2] + neighbor.h
            )
            for x in (-pane.w / 2, 0, pane.w / 2):
                grade = ijfronts.group.grade(pane, x, pane.depth + 0.08)
                self.assertGreater(pane.origin[2] - grade, 0.21)

    def test_dunmore_porticos(self):
        # A window beneath a separate porch roof can pass the door clearance
        # checks because there is no door to test at that bay.
        for roof, owner, wall, bay in (
            (2315767, 2315797, 3, 0),
            (2315778, 2315797, 14, 0),
            (2315784, 2315797, 16, 2),
            (2315794, 2315797, 19, 2),
            (2315813, 2315834, 0, 2),
            (2315830, 2316226, 11, 1),
            (2316179, 2316226, 8, 1),
            (2316215, 2316226, 0, 2),
        ):
            plan = iefronts.group.site(roof)
            doors = [
                p for p in iefronts.panels(f"VGIN:{owner}")
                if p.indices == (wall, bay, 0) and p.mat == "HouseDoor"
                and plan.covers(public.sh.Point(p.pt(0, 0, p.depth + 0.55)[:2]))
            ]
            self.assertEqual(len(doors), 1, (owner, roof))
            self.assertGreater(doors[0].depth, 0)

    def test_dixon_court(self):
        # Four small outlines intersect the walk and one occupies the court aisle.
        omitted = {2315729, 2316060, 2316070, 2316079, 2316086}
        owners = {int(k[5:]) for k in iafronts.TARGETS}
        self.assertFalse(owners & omitted)
        self.assertCountEqual(iafronts.REGIONAL, owners | omitted)
        doors = {
            p.indices: p for p in iafronts.panels("VGIN:2315732") if p.mat == "HouseDoor"
        }
        self.assertEqual(
            set(doors), {(0, 2, 0), (0, 7, 0), (3, 2, 0), (3, 5, 0), (3, 8, 0)}
        )
        for bay, roof in ((2, 2315725), (5, 2315728), (8, 2315731)):
            door = doors[3, bay, 0]
            point = public.sh.Point(door.pt(0, 0, door.depth + 0.6)[:2])
            self.assertTrue(iafronts.group.site(roof).covers(point), (bay, roof))

    def test_augustine_steps(self):
        key = "VGIN:2309703"
        door = next(
            p
            for p in fxfronts.panels(key)
            if p.mat == "HouseDoor" and p.indices == (2, 1, 0)
        )
        self.toe(fxfronts, key, door, 0.911, 3.538)

    def test_college_steps(self):
        for block, i in (
            (fofronts, 2315633),
            (fofronts, 2315636),
            (fpfronts, 2315650),
            (fpfronts, 2315653),
            (fqfronts, 2315613),
            (fqfronts, 2315615),
            (ezfronts, 2310017),
            (ezfronts, 2310031),
            (fffronts, 2310347),
            (fffronts, 2310409),
        ):
            key = f"VGIN:{i}"
            door = next(q for q in block.panels(key) if q.mat == "HouseDoor")
            self.toe(block, key, door, 0.871, 1.26)

    def test_charlotte_and_hill_steps(self):
        for i in (2311505, 2311516, 2311520, 2311524):
            key = f"VGIN:{i}"
            door = next(q for q in clfronts.panels(key) if q.mat == "HouseDoor")
            self.toe(clfronts, key, door, 0.871, 1.26)
        key = "VGIN:2321774"
        door = next(
            q
            for q in dtfronts.panels(key)
            if q.mat == "HouseDoor" and q.origin[2] - dtfronts.group.grade(q, 0) > 0.22
        )
        self.toe(dtfronts, key, door, 4.081, 2.994)

    def sloping_steps(self, block, key, door, samples, offset, run, rise, count):
        # The upper end of the stair meets the sloping walk at an earlier tread.
        for x in samples:
            prev = door.origin[2]
            for k in range(count + 1):
                d = door.depth + offset + run * k
                pt = np.array(door.pt(x, 0, d))
                terrain = block.group.grade(door, x, d)
                if k < count:
                    # The school flight descends well beyond the landing's search radius.
                    near = pt - [0, 0, k * rise]
                    hits = intersections(local(block, key, near, 1.55), pt, [0, 0, 1])
                    step = door.origin[2] + max(t for t in hits if t < 0.02)
                    self.assertAlmostEqual(
                        door.origin[2] - step, 0.102 + k * rise, delta=0.0001
                    )
                    top = max(step, terrain)
                else:
                    top = terrain
                self.assertTrue(-0.081 < prev - top < 0.185, (x, k, prev - top))
                prev = top

    def test_gunnery_steps(self):
        key = "VGIN:2315736"
        door = next(
            p for owner, p in jifronts.entrances()
            if owner == key and p.indices == (1, 6, 0)
        )
        self.sloping_steps(
            jifronts, key, door, (-0.81, -0.45, 0, 0.45, 0.81), 1.345, 0.31, 0.17, 16
        )

    def test_church_steps(self):
        key = "VGIN:2320637"
        door = next(
            q for q in cqfronts.panels(key) if q.mat == "HouseDoor" and q.w > 1.45
        )
        self.sloping_steps(
            cqfronts, key, door, (-1.091, -0.671, 0, 0.671, 1.091), 1.151, 0.333, 0.143, 5
        )

    def test_caroline_steps(self):
        key = "VGIN:2321822"
        door = next(
            q for q in eofronts.panels(key)
            if q.mat == "HouseDoor" and q.indices == (1, 1, 0)
        )
        # The two handrails run at ±1.007 m. Probe inside their clear width.
        self.sloping_steps(
            eofronts, key, door, (-0.91, -0.49, 0, 0.49, 0.91), 0.996, 0.297, 0.158, 7
        )

    def test_station_entry(self):
        key = "VGIN:2316751"
        p = next(q for q in blfronts.panels(key) if q.indices == (11, 1, 0))
        for x in (-1.163, 0, 1.163):
            z = p.origin[2]
            for i in range(3):
                d = p.depth + 0.823 + i * 0.274 - 0.08
                point = np.array(p.pt(x, 0, d))
                hits = intersections(local(blfronts, key, point, 1.4), point, [0, 0, 1])
                t = max(t for t in hits if t < 0.01) + p.origin[2]
                self.assertTrue(0.09 < z - t < 0.18, (x, i, z - t))
                z = t
            toe = blfronts.group.grade(p, x, d + 0.101)
            self.assertTrue(0.045 < z - toe < 0.195, (x, z - toe))

    def test_gable_view(self):
        # Sightlines just above both raised sills from AWGable.
        ground = awfronts.awpublic.surface(c.xyz(554, 420, 0)[:2])[0]
        origin = np.array(c.xyz(554, 420, ground + 1.7))
        lower = packed(awfronts, "VGIN:2316704")[0]
        pair = [p for p in awfronts.panels("VGIN:2316720") if p.indices[0] == 0]
        self.assertEqual(len(pair), 2)
        for p in pair:
            self.assertGreater(p.origin[2] - lower[:, :, 2].max(), 1.00)
            for x in (-0.41 * p.w, 0, 0.41 * p.w):
                v = np.array(p.pt(x, 0.043, 0.081)) - origin
                hits = intersections(lower, origin, v / np.linalg.norm(v))
                self.assertEqual(len(hits), 0)

    def test_solar(self):
        # A narrow L-shaped return on 1112 Sophia can leave a panel hanging.
        for block, owner, n, finish in (
            (jfronts, 2317518, 10, c.SLATE),
            (jfronts, 2317523, 8, c.LIB + "pale"),
            (rfronts, 2317366, 12, c.SLATE),
            (agfronts, 2312678, 4, c.SLATE),
            (apfronts, 2324369, 5, c.SLATE),
            (arfronts, 2312924, 5, c.SLATE),
            (befronts, 2313071, 12, c.SLATE),
            (bgfronts, 2321363, 3, c.LIB + "pale"),
            (bgfronts, 2321444, 4, c.SLATE),
            (bhfronts, 2321492, 14, c.SLATE),
            (bofronts, 2311568, 5, c.SLATE),
            (bofronts, 2316429, 5, c.SLATE),
            (cbfronts, 2311622, 14, c.SLATE),
            (cdfronts, 2311890, 15, c.SLATE),
            (cdfronts, 2311898, 15, c.SLATE),
            (clfronts, 2311551, 12, c.LIB + "tan"),
            (clfronts, 2311569, 8, c.LIB + "pale"),
            (cmfronts, 2311455, 32, c.SLATE),
            (cofronts, 2311396, 20, c.SLATE),
            (cofronts, 2316329, 24, c.LIB + "pale"),
            (cqfronts, 2321507, 42, c.SLATE),
            (crfronts, 2320905, 12, c.SLATE),
            (csfronts, 2321715, 5, c.SLATE),
            (cufronts, 2321759, 14, c.SLATE),
            (cufronts, 2321763, 14, c.SLATE),
            (cxfronts, 2316254, 10, c.SLATE),
            (cxfronts, 2316278, 8, c.SLATE),
            (cxfronts, 2316360, 10, c.SLATE),
            (cyfronts, 2316410, 8, c.SLATE),
            (fcfronts, 2309775, 20, c.SLATE),
            (fcfronts, 2310213, 4, c.LIB + "pale"),
            (flfronts, 2309081, 8, c.SLATE),
            (fmfronts, 2309007, 8, c.SLATE),
            (fmfronts, 2308996, 8, c.SLATE),
            (fpfronts, 2315679, 8, c.SLATE),
            (fqfronts, 2315590, 5, c.SLATE),
            (frfronts, 2315543, 4, c.SLATE),
            (fufronts, 2309393, 4, c.SLATE),
            (fzfronts, 2310267, 8, c.SLATE),
            (gjfronts, 2309475, 9, c.SLATE),
            (gpfronts, 2320399, 7, c.SLATE),
            (gpfronts, 2320400, 7, c.SLATE),
            (gtfronts, 2322141, 14, c.SLATE),
        ):
            mesh = block.group.build(f"VGIN:{owner}")[0]

            def points(rows):
                return np.array([t for t, _, _ in rows], dtype="<f4") * [
                    0.01,
                    -0.01,
                    0.01,
                ]

            roof = points(mesh[finish])
            panes = points(mesh[c.LIB + "Zinc"][-2 * n :])
            corners = np.unique(panes.reshape(-1, 3), axis=0)
            self.assertEqual(len(corners), 4 * n)
            for pos in corners:
                hits = intersections(roof, pos, [0, 0, -1])
                self.assertTrue((abs(hits - 0.055) < 0.0001).any(), (owner, pos, hits))

        # The flat BI array uses raised boxes. Check the bottom and top
        # independently against the roof below the full nine-panel bank.
        mesh = bifronts.group.build("VGIN:2324482")[0]
        roof = points(mesh[c.LIB + "Tar"])
        panels = points(mesh[c.LIB + "Sash"][-12 * 9 :])
        corners = np.unique(panels.reshape(-1, 3), axis=0)
        self.assertEqual(len(corners), 8 * 9)
        for pos in corners:
            hits = intersections(roof, pos + [0, 0, 0.2], [0, 0, -1])
            self.assertTrue(
                ((abs(hits - 0.2) < 0.0001) | (abs(hits - 0.307) < 0.0001)).any(),
                (pos, hits),
            )

    def test_reveals(self):
        for block in district_blocks():
            for key in included(block, block.TARGETS):
                for p in block.panels(key):
                    center = np.array(p.pt(0, p.h * 0.43, p.depth * 0.53))
                    faces = local(block, key, center, max(2.75, p.h * 0.57 + 0.1))
                    # A single float32 centimeter coordinate above 131072 cm
                    # rounds by up to .078125 mm. At oblique walls both axes
                    # contribute. Bound the half-cell diagonal in metres.
                    ulp = np.spacing(np.float32((abs(center[:2]) + 2.75) * 100))
                    tol = max(0.0001, 0.005 * float(np.linalg.norm(ulp)) + 0.0000001)
                    for x in (-0.4 * p.w, 0.15 * p.w, 0.4 * p.w):
                        hits = intersections(
                            faces, np.array(p.pt(x, 0.648, 0)), [*p.n, 0]
                        )
                        self.assertTrue(
                            (abs(hits) < tol).any(), (key, p.indices, x, hits)
                        )
                        self.assertFalse(
                            ((hits >= p.depth - 0.001) & (hits < 1.0)).any(),
                            (key, p.indices, hits),
                        )
                    for axis, s in (
                        ([0, 0, 1], p.h * 0.57),
                        ([p.n[1], -p.n[0], 0], p.w / 2),
                        ([-p.n[1], p.n[0], 0], p.w / 2),
                    ):
                        hits = intersections(faces, center, axis)
                        self.assertTrue(
                            (abs(hits - s) < tol).any(), (key, p.indices, hits, s)
                        )


if __name__ == "__main__":
    unittest.main()
