"""Offline signal checks. No UE process, asset writes or native build.

Requires MSVC, Clang or GCC for syntax-only evaluation of the actual
constexpr controller. Add --network after the local network fit.
"""
import argparse
import json
from math import cos, dist, radians, sin
import os
from pathlib import Path
import shutil
import subprocess
from tempfile import TemporaryDirectory

import signals as s
import signals_charles as charles
from signals_existing import existing
from signals_materials import geometry, symbols


def check_meshes():
    assert {k: sum(r.count("#") for r in v) for k, v in symbols().items()} == {"HAND": 176, "WALK": 111}
    for name, n in (("Lens", 1104), ("Hand", 4224), ("Walk", 2664), ("Bar", 96)):
        (vertices, ids), sig = geometry(name)
        assert len(ids) == n and len(vertices) == 3*n and set(ids) == {0}
        assert sig == geometry(name)[1]
        for i in range(0, len(vertices), 3):
            (a, b, c) = vertices[i:i+3]
            # Projected area is strictly positive looking into the +Y face.
            assert (b[0]-a[0])*(c[2]-a[2]) - (b[2]-a[2])*(c[0]-a[0]) > .001
        for x, y, z, u, v, gain, g, b in vertices:
            assert (u, v) == (x/32, z/32) and 0 < gain <= 1
            if name in ("Hand", "Walk"):
                assert 11.4 < y < 12.1 and abs(x) < 16.4 and abs(z) < 18.4
            elif name == "Lens":
                assert x*x + z*z < 15**2 and .29 < y < 1.71
            else:
                assert abs(x) < 3 and abs(z) < 1


def direction(part):
    yaw = radians(part["rotation"][1])
    return -sin(yaw), -cos(yaw)


def check_assembly():
    xyz = [189.35, -26.5, 12.5]
    for angle in range(-180, 180, 5):
        facing = (cos(radians(angle)), sin(radians(angle)))
        for side in (-1, 1):
            dx, dy = s.arm_vector(facing, side)
            post, = s.post("A", xyz, facing=(dx, dy))
            assert dist(post["xyz_cm"], [18935, 2650, 250]) < .001
            arm, h1, h2 = s.arm("A", xyz, facing, side=side)
            assert dist(direction(arm), direction(post)) < 1e-9
            for head, station in ((h1, 495), (h2, 845)):
                assert dist(direction(head), facing) < 1e-9
                assert dist(head["xyz_cm"], [18935 + dx*station, 2650 - dy*station, 845]) < .001
        for mast in (True, False):
            for upper in (True, False):
                bracket, head = s.pedestrian("A", xyz, facing, mast, upper)
                assert dist(direction(head), facing) < 1e-9
                radius = 40 * bracket["scale"][0]
                z = (284 if mast else 272) + (72 if upper else 0)
                seat = [18935 - facing[1] * radius, 2650 - facing[0] * radius, 250 + z]
                assert dist(seat, head["xyz_cm"]) < .001

    j = {"xy": [0, 0]}
    a = dict(incoming=True, outgoing=True, width=7, out=[0, 1], lanes=2, rcl=0)
    for x in (-5, 5):
        for y in (-10, 10):
            site = {"xyz": [x, y, 16]}
            fit = s.fit(j, a, site)
            assert fit["side"] == (-1 if x > 0 else 1)
            arm, h1, h2 = s.arm("N", site["xyz"], **fit)
            # Driver arriving from the north uses the west half.
            assert all(-350 < h["xyz_cm"][0] < 0 for h in (h1, h2))
            assert s.fit(j, dict(a, incoming=False), site) is None
            assert s.fit(j, a, dict(site, road_z=17)) is None
            both = s.fit(j, dict(a, outgoing=False), site)
            _, first, last = s.arm("N", site["xyz"], **both)
            assert first["xyz_cm"][0] * last["xyz_cm"][0] < 0


def check_network():
    path = s.ROOT / "Saved/R16Traffic/network/junctions.json"
    total = valid = 0
    nodes = {j["id"]: j for j in json.loads(path.read_bytes())["junctions"]}
    for r in existing():
        arms = nodes[r["junction"]]["arms"]
        if r["kind"] == "vehicle":
            assert any(a["incoming"] and dist(a["out"], r["facing"]) < .05 for a in arms)
    for j in nodes.values():
        for a in j["arms"]:
            for site in a["right"] + a["left"]:
                total += 1
                fit = s.fit(j, a, site)
                if not fit:
                    continue
                assert a["incoming"]
                arm, *heads = s.arm("A", site["xyz"], **fit)
                assert heads and all(dist(direction(h), a["out"]) < 1e-6 for h in heads)
                valid += 1
    assert total and valid
    print(valid, "candidate arm fits among", total, "site records including exits")


def check_charles():
    # Reconstruct the legacy proxy independently, through its original packer.
    import sys
    sys.path.insert(0, str(s.ROOT / "tools/regional/baseline"))
    import blocks_pack
    heads = [r for r in existing() if r["host"] == "FW_Signal"]
    assert len(heads) == 2 and dist(heads[0]["base_cm"], charles.BASE) < .001
    row = dict(role="signal", xyz_cm=heads[0]["base_cm"], scale=[1, 1, 1],
               rotation=[0, heads[0]["yaw"]-90, 0])
    faces = [(0, t) for t in blocks_pack.barrier(row, charles.PIVOT)]
    neighbors = [(0, ((30, 20, 10), (40, 30, 10), (30, 40, 10)))] * 5832
    assert charles._selection(neighbors + faces, False) == set(range(5832, 5868))
    assert not charles._selection(neighbors, True)
    try:
        charles._selection(neighbors + faces[1:] + faces[1:2], False)
    except AssertionError:
        pass
    else:
        raise AssertionError("Repeated proxy face was accepted")


def compiler():
    if shutil.which("cl"):
        return ["cl", "/nologo", "/std:c++20", "/Zs"]
    if os.name == "nt":
        vswhere = Path(os.environ["ProgramFiles(x86)"]) / "Microsoft Visual Studio/Installer/vswhere.exe"
        if vswhere.exists():
            paths = subprocess.check_output([vswhere, "-latest", "-products", "*", "-find",
                "VC/Tools/MSVC/*/bin/Hostx64/x64/cl.exe"], text=True).splitlines()
            if paths:
                return [sorted(paths)[-1], "/nologo", "/std:c++20", "/Zs"]
    return [shutil.which("clang++") or "g++", "-std=c++20", "-fsyntax-only"]


def check_controller():
    # Assert every half-second of both directions against an independent
    # interval specification. /Zs or -fsyntax-only never emits executables.
    with TemporaryDirectory() as d:
        root = Path(d)
        rows = [dict(id="West", xy=[100, 3], axis=[0, 1], offset=13,
                     heads=[{"xyz_cm": [10400, -292, 10], "phase": 1}]),
                dict(id="East", xy=[1, 0], axis=[1, 0], offset=0)]
        path = s.write_table(rows, root / "FredTraffic.inl")
        assert path.read_bytes() == s.write_table(rows[::-1], path).read_bytes()
        asserts = []
        for tick in range(128):
            for phase in (0, 1):
                t = (tick + phase * 64 + 26) % 128
                light = "Green" if t < 52 else "Amber" if t < 60 else "Red"
                countdown = (50 - t + 1) // 2 if 16 <= t < 50 else 0
                hand = t >= 50 or (16 <= t < 50 and not t % 2)
                asserts.append(f"static_assert(Check({tick},{phase},{light},{int(t<16)},{int(hand)},{countdown}));")
        digits = "ABCDEF BC ABDEG ABCDG BCFG ACDFG ACDEFG ABC ABCDEFG ABCDFG".split()
        for seconds in range(18):
            for k in range(14):
                char = "ABCDEFG"[k % 7]
                lit = seconds and (k < 7 or seconds >= 10) and char in digits[seconds % 10 if k < 7 else 1]
                asserts.append(f"static_assert(SegmentLit({seconds},{k}) == {int(lit)});")
        src = root / "timing.cpp"
        src.write_text(f'#include "{s.TABLE.with_suffix(".h").as_posix()}"\n' + """
using namespace FredTraffic;
#define TEXT(s) s
#define INDEX_NONE -1
struct FController { const char* Id; double X,Y,AxisX,AxisY; int Offset; };
struct FAssignment { double X,Y,Z; int Controller,Axis; };
#include "FredTraffic.inl"
constexpr bool Check(int tick,int axis,EAspect light,bool walk,bool hand,int remaining)
{
    const auto p = Phase(tick, axis, 13);
    return p.Light == light && p.Walking == walk && p.Waiting == hand && p.Remaining == remaining;
}
""" + "\n".join(asserts), encoding="utf8")
        subprocess.run([*compiler(), src], cwd=root, check=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--network", action="store_true")
    args = parser.parse_args()
    check_meshes()
    check_assembly()
    rows = existing()
    assert [sum(r["kind"] == k for r in rows) for k in ("vehicle", "pedestrian", "timer")] == [13, 5, 1]
    check_controller()
    if args.network:
        check_network()
        check_charles()
    print("Verified four display meshes, socket transforms, inbound fits, 256 phase states and 252 segment states.")
