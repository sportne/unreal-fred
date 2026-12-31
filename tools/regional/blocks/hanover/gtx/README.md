# Core city routes on the GTX 1650 SUPER

The 28 December 2026 test covered three downtown blocks and 134 homes before Hanover and Lee planting. Use these schedules for the [outward comparison](../../expansion/gtx/README.md) and [later city benchmarks](../../../r15/gtx/README.md).

Across the original 39 runs, 4,166 of 14,116 frames exceeded 16.67 ms. The four walks averaged 66.62 FPS with 320 late frames out of 1,920. The Caroline terrace averaged only 58.84 FPS without level additions. Its median GPU time was 16.71 ms, including 6.49 ms TSR and 2.90 ms shadow depth. The central flight reached 51.94 FPS with 18.44 ms median GPU time. Check rendering before attributing these slowdowns to streaming.

## Street and flight checks

Repeat in reverse order on the second pass. Speeds refer to simulation time.

| Schedule | Camera |
|---|---|
| Walks | William shops, Caroline gables and terrace, Lee Avenue. Each travels 12 m at 1.5 m/s. |
| Square | MS01–MS06 then Skyline above Caroline. Score 80 frames per hold. Both jumps to Skyline stayed in World Partition Slow through scoring. |
| Street passes | Caroline toward and from Amelia and from George at 12.5 m/s, William downhill at 10 m/s and Lee row at 3.5 m/s. |
| Flights | 900 m through downtown, Lafayette approach with a third pass, and Fast at 90 m/s. Score the second 4.8 km lap of Fast. |
| Legacy | Sophia, sidewalk boundary and join, terrain and central crossings at 15 m/s, low riverbank. |

## Historical comparison

The six local [R8i routes](../../../rollout/R8i.md#gtx-comparison) averaged 76.88 FPS windowed versus 64.89 here offscreen. Differences in sessions, builds and rendering mode limit attribution.

The old Town profile was labeled Market Square. Converting [its positions](Town.csv) to the [local street grid](../../viewpoints.py) places it 93.2 m toward Sophia, running from 32.4 to 12.3 m north of William. The [Sophia sidewalk](../../../baseline/access.py) follows that line. MS01–06 cover the square itself.

## Method

The host verified 41 files in Windows Development package `cc88894657ef1032` against the [local receipt](../../../playtest.py) before each batch.

- UE 5.9.0-61469031 on Windows 11, i7-10700F, GTX 1650 SUPER 4 GiB, driver 617.24. Explicit map `/Game/World/Regional/L_RegionalStream`. D3D11, native 1920 × 1080, 100% TSR and history, Epic groups, two 1024 shadow cascades. No VSync, frame cap, dynamic resolution, sound or timed screenshots.
- Scripted 78° camera at 30 fixed simulation ticks per second. Elapsed frame times use uncapped rendering. The scorer checks observed eye positions within 5 cm, orientation, quality settings, capture identity and CSV headers. FPS divides frames by summed elapsed time. Late means over 1/60 second. Percentiles use nearest rank. Camera movement bypasses character collision. These runs cover short visits with one streaming source.

## Repeat the measurement

1. From the checkout, run `python -B tools/regional/blocks/hanover/gtx/routes.py` after a verified city cook. This writes a manifest and camera schedules to `Saved/regional-rollout/Blocks02/gtx`. The three CSV inputs retain original R8i capsule positions in Unreal centimetres. New schedules use the project’s [downtown grades](../../street_ground.py), [Lee and square cameras](../../../streetscene/preview.py), [Lafayette approach](../../../buildings/rehearsal/routes.py) and [90 m/s flight](../../../rollout/fast_flight.py).
2. Use the dedicated GTX machine’s empty `FredPlaytest` directory. Copy `Saved/LocalPlaytest/Windows`, the manifest, schedules and [bench.ps1](bench.ps1) there. Pass the local SHA-256 of `package_files.json` as `-ManifestHash`. Run Windows PowerShell with `-NoProfile -NonInteractive -File FredPlaytest/bench.ps1 -Batch first -ManifestHash <hash>`. Repeat sequentially for `flight`, `citya`, `second`, `cityb`, `walka`, `flightb`, `walkb` and `repeat`. The long flight uses temporary command files beside the native game at `Fredericksburg/Binaries/Fast90`.
3. Copy the named result directories into the local schedule folder and run `python -B tools/regional/blocks/hanover/gtx/score.py`. Keep only the measurement summary after review. Retire the remote test files and local capture directory.
