"""Packaged traffic sweep. Run phase_test.py city|main TAG, optionally --check.

The compact signal table is checked in. No authoring inputs are needed.
Both maps visit the two-sided fixture at William and Princess Anne.
"""
from collections import defaultdict
import argparse
import json
from pathlib import Path
import re
import subprocess
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
sys.path.insert(0, str(HERE.parents[1]))
import playtest

TABLE = ROOT / "Plugins/FredLighting/Source/FredLighting/Private/FredTraffic.inl"
LEVELS = {"main":"/Game/MarketSquare/L_MarketSquare_Main", "city":playtest.CITY}
WP = "J353033e"
# A three-quarter view of the Princess Anne red/amber/green array and pedestrian pair.
CAMERA = "-9639 4193 995 8 63.435 0"
TIMER = "-9502 4917 995 7.5 63.435 0"
WILLIAM = "-10069 4973 1033 4.4 -26.565 0"
STATES = ((32,"Green"),(40,"Count"),(41.5,"Flash"),(55,"Last"),
          (57,"Wait"),(59,"Amber"),(63,"Both"),(0,"Red"),(27,"OtherAmber"),(31,"OtherBoth"))


def controllers():
    rows = re.findall(r'\{TEXT\("(\w+)"\), ([-.0-9]+), ([-.0-9]+), [^}]*?, (\d+)\}', TABLE.read_text())
    assert len(rows)==len({r[0] for r in rows})==27
    return {k:(float(x),float(y),int(s)) for k,x,y,s in rows}


def schedule(folder, city):
    table = controllers()
    events = {24:"FOV 62", 28:"Ghost", 33:"Fred.Dev noon", 35:"Fred.Dev clouds", 45:"BugItGo "+CAMERA}
    samples = {}
    def inspect(tick, key, phase=None, shot=""):
        clock = None if phase is None else (phase-table[key][2])%64
        if clock is not None:
            events[tick-9] = f"Fred.Traffic.Time {clock}"
        events[tick] = "Fred.Traffic.Status"
        samples[tick] = (key, clock)
        if shot:
            events[tick+1] = f"shot -nosuffix filename={(folder/shot).as_posix()}.png"
    inspect(170, WP)
    inspect(201, WP)
    # Princess Anne faces axis 1. Cycle through walk, clearance, amber and red.
    for i, (seconds, shot) in enumerate(STATES):
        inspect(221+i*18, WP, seconds, shot)
    events[409] = "BugItGo "+TIMER
    inspect(439, WP, 32, "GoNear")
    inspect(459, WP, 40, "TimerNear")
    inspect(479, WP, 58, "WaitNear")
    # Render matching instants on the cross street for a paired phase review.
    events[484] = "BugItGo "+WILLIAM
    for i, (seconds, shot) in enumerate(STATES):
        inspect(515+i*18, WP, seconds, "Side"+shot)
    events[690] = "Fred.Traffic.Time -1"
    t = 704
    if city:
        # Move the streaming source to each actual junction. Verify that its
        # controller gets loaded and nearby spatial fixtures unload and return.
        for key,(x,y,_) in sorted(table.items(), key=lambda kv:kv[1][0]):
            if key==WP:
                continue
            events[t] = f"BugItGo {x:.1f} {y:.1f} 6400 -60 0 0"
            inspect(t+78, key)
            t += 82
    events[t] = "BugItGo "+CAMERA
    events[t+8] = "Fred.Dev dusk"
    inspect(t+128, WP, 41, "Return")
    inspect(t+152, WP, 59, "AmberDusk")
    events[t+160] = "Fred.Traffic.Time -1"
    inspect(t+191, WP)
    events[t+202] = "quit"
    return dict(sorted(events.items())), samples


def check(folder, key):
    text = (folder/"run.log").read_text(encoding="utf-8-sig", errors="replace")
    assert re.findall(r"LogLoad: LoadMap: ([^?\s]+)", text)==[LEVELS[key]]
    assert "LogFredTraffic: Warning:" not in text
    status = re.findall(r"LogFredTraffic: (?:Display: )?((?:status |junction=)[^\n\r]+)", text)
    events,samples = schedule(folder,key=="city")
    table = controllers()
    groups = []
    for line in status:
        fields = dict(v.split("=") for v in line.split() if "=" in v)
        if line.startswith("status "):
            groups.append((fields,defaultdict(dict)))
        else:
            groups[-1][1][fields["junction"]][int(fields["axis"])] = fields
    assert len(groups)==len(samples), (len(groups),len(samples))
    visited = set()
    for (when,(target,clock)),(row,areas) in zip(samples.items(),groups,strict=True):
        assert row["mismatch"]==row["unassigned"]==row["fallback"]=="0", (when,row)
        assert target in areas and len(areas)==int(row["controllers"]), (target,when,row)
        assert int(row["vehicles"])>0 and sum(int(row[k]) for k in ("red","amber","green"))==int(row["vehicles"])
        actual = float(row["seconds"])
        assert clock is None or actual==clock, (when,clock,row)
        for jid,axes in areas.items():
            assert set(axes)=={0,1}
            visited.add(jid)
            assert not all(r["light"]!="red" for r in axes.values())
            for axis,ind in axes.items():
                assert int(ind["offset"])==table[jid][2]
                t = (actual + int(ind["offset"]) + 32*axis)%64
                assert ind["light"]==("green" if t<26 else "amber" if t<30 else "red")
                assert int(ind["walk"])==(t<8)
                assert int(ind["hand"])==(t>=25 or (8<=t<25 and t==int(t)))
                assert int(ind["clearance"])==(25-int(t) if 8<=t<25 else 0)
        if target==WP:
            assert int(row["timers"])==1 and int(row["pedestrians"])>=5, row
            assert (int(row["segments"])>0)==(int(areas[WP][1]["clearance"])>0), row
    assert groups[0][0]["seconds"]!=groups[1][0]["seconds"]
    assert WP in groups[-1][1]
    if key=="city":
        # The six original downtown groups have persistent heads. For example
        # the Princess Anne timer stays visible to the system across the map.
        # Its neighbor one block south is entirely spatial.
        persistent = {"J353033e", "J353047s", "J353165s", "J353064e", "J353151s", "J353400s"}
        active = [set(area) for _,area in groups]
        assert set(table)==visited and set.intersection(*active)==persistent
        returned = (active[0] & active[-1]) - persistent
        assert "J353033s" in returned and active[0]==active[-1], (active[0],active[-1])
        for field in ("vehicles","pedestrians","timers"):
            assert groups[0][0][field]==groups[-1][0][field], field
        print(len(returned), "streamed controllers unloaded and returned", flush=True)
    for event in events.values():
        if event.startswith("shot "):
            p = Path(event.split("=",1)[1])
            assert p.stat().st_size>10000 and p.read_bytes()[:8]==b"\x89PNG\r\n\x1a\n"
    print(key,len(visited),"controllers",len(samples),"snapshots, live clock, freeze, aspect and return passed")


@playtest.exclusive()
def record(folder,key):
    stage = playtest.stage
    package = playtest.fingerprint()
    playtest.verify_city(ROOT/"Fredericksburg.uproject",package)
    assert package==stage.current_playtest().read_text().strip()
    exe = stage.LOCAL_PLAYTEST/"Windows/Fredericksburg/Binaries/Win64/Fredericksburg.exe"
    folder.mkdir(parents=True)
    (folder/"package.txt").write_text(package+"\n")
    commands,_ = schedule(folder,key=="city")
    launch = [*playtest.CITY_COMMANDS,"t.IdleWhenNotForeground 0","r.MotionBlurQuality 0",
              "r.VSync 0","csvprofile START",f"csvprofile FRAMES={max(commands)+8}"]
    args = [str(exe), LEVELS[key], "-RenderOffscreen", "-windowed","-ResX=1280","-ResY=720",
            "-ForceRes","-NoScreenMessages","-NoVSync","-d3d11",*stage.STANDALONE_FLAGS,
            "-unattended","-NoSplash","-NoSound","-NoWrite","-NoSaveConfig","-nop4",
            f"-UserDir={folder}/user",f"-abslog={folder}/run.log","-UseFixedTimeStep","-fps=30",
            "-ExitAfterCsvProfiling","-ExecCmds="+",".join(launch),
            "-csvExecCmds="+",".join(f"{t}:{v}" for t,v in commands.items())]
    assert len(subprocess.list2cmdline(args))<16000
    subprocess.run(args,cwd=exe.parent,check=True,creationflags=subprocess.CREATE_NO_WINDOW,timeout=1200)


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("map", choices=LEVELS)
    parser.add_argument("tag")
    parser.add_argument("--check",action="store_true")
    opts = parser.parse_args()
    out = ROOT/"Saved/R16Traffic/phases"/opts.tag/opts.map
    if not __debug__ or not re.fullmatch(r"[A-Za-z0-9_-]+",opts.tag) or out.resolve()!=out or re.search(r'[\s,"]',str(out)):
        parser.error("Use assertions and a simple tag inside the checkout")
    if not opts.check:
        record(out,opts.map)
    check(out,opts.map)
