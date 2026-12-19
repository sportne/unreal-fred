"""Score three same-frame standalone snapshots against the 600 m detail grid."""

import re

from regional import MAP, OUT, STOPS, read, selected, write


def check():
    ids = read("runtime_ids")
    detail = read("prepared")["actors"]
    far = read("reload")
    log = (OUT / "sweep.log").read_text(encoding="utf8")
    assert not re.search(
        r"Error:|Failed to load .*?/Game/|Couldn.t find file for package", log
    )
    world = re.escape(MAP) + r"/(\w+)\.L_RegionalStream:PersistentLevel\."
    component = r"\) \w*InstancedStaticMeshComponent " + world + r"(\S+)\."
    rows = []
    for frame, x, y in STOPS:
        active = set()
        for f, action, cell in re.findall(
            r"\[ *(\d+)\]LogWorldPartition: Verbose: UWorldPartitionStreamingPolicy::(SetCellStateToActivated|UnloadCells) (\w+)",
            log,
        ):
            if int(f) > frame:
                break
            if action == "UnloadCells":
                active.discard(cell)
            else:
                active.add(cell)
        lines = "\n".join(line for line in log.splitlines() if f"[{frame:3d}]" in line)
        assert f"Pos: X={x},Y={y}," in lines
        near = {
            ids[k]
            for c, k in re.findall(
                r"\) StaticMeshActor "
                + world
                + r"(StaticMeshActor_\d+)\.StaticMeshComponent =",
                lines,
            )
            if c in active and k in ids
        }
        visible = {
            (c, key)
            for c, key, v in re.findall(component + r"bVisible = (\w+)", lines)
            if c in active and v.lower() in ("true", "1")
        }
        meshes = {
            (c, key): "SM_Regional02_" + n
            for c, key, n in re.findall(
                component + r"StaticMesh = .*?SM_Far_(\d+)", lines
            )
            if c in active
        }
        assert visible <= meshes.keys()
        proxies = {meshes[key] for key in visible}
        assert len(proxies) == len(visible)
        missing = set(ids.values()) - near - proxies
        overlap = near & proxies
        mismatch = near ^ selected(detail, x, y)
        sky = [
            l.split("]")[-1]
            for l in lines.splitlines()
            if ".RelativeRotation =" in l or ".Status =" in l
        ]
        print(
            frame,
            len(active),
            len(near),
            len(proxies),
            len(missing),
            len(overlap),
            len(mismatch),
        )
        rows.append(
            {
                "frame": frame,
                "xy": [x, y],
                "active_cells": len(active),
                "near": sorted(near),
                "proxies": sorted(proxies),
                "outside": sorted(missing),
                "overlap": sorted(overlap),
                "mismatch": sorted(mismatch),
                "near_tri": sum(detail[k]["tri"] for k in near),
                "far_tri": sum(far[k]["tri"] for k in proxies),
                "sky": sky,
            }
        )
    write("sweep", rows)
    assert all(
        sum(line.endswith(".Status = Playing") for line in row["sky"]) == 2
        for row in rows
    )
    assert (
        len(
            {
                line
                for row in rows
                for line in row["sky"]
                if ".RelativeRotation =" in line
            }
        )
        == 3
    )
    assert all(r["proxies"] and not r["overlap"] and not r["mismatch"] for r in rows)
    assert rows[0]["near"] == rows[2]["near"] != rows[1]["near"]
    assert not rows[0]["outside"] and not rows[2]["outside"]
    assert rows[1]["outside"] == [
        "SM_Regional02_0311",
        "SM_Regional02_0312",
        "SM_Regional02_0319",
    ]
