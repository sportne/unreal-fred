# Milestone 6 · Four Wolfe Street houses in Unreal

28 December 2026 UTC · [Backlog](../../../../REGIONAL_BACKLOG.md) · [Milestone 5 descriptions and references](../transfer/README.md)

**Use Light by default.** Keep standing seams available for roofs visible from above. Prioritize hip ends on exposed houses and a credible front on the blue building between 320 and 324 before adding trim. The four trial houses use the approved, interpreted descriptions. This exercise tested integration and appearance. It did not establish an automatic fitting rate or authorize rollout.

## Street and art review

A blind Astra reviewer inspected 15 sheets of shuffled in-game pairs, then read the earlier oblique observations. They preferred the new option for all four houses and for the street. Separately, they compared Light and Mixed on the even side. Opus returned no review because of its five-hour limit.

| House | Earlier / Light / Mixed triangles | Judgment and limitations |
|---|---:|---|
| [317](../transfer/fits/T04.json) | 312 / 1,136 / 1,136 | Shutters and full porch read well. A tree hides the real entrance. Position inferred. The gabled side should turn down into a hip. |
| [319](../transfer/fits/T07.json) | 234 / 1,498 / 1,498 | The two peaked entrances distinguish the duplex. The center recess may be exaggerated. |
| [320](../transfer/fits/T08.json) | 42 / 1,474 / 3,982 | Keep the offset front gable. The main roof needs a hip. The door is inferred. Mixed has a slight edge at the porch and clearly wins above. The street fronts tie. |
| [324](../transfer/fits/T06.json) | 1,138 / 1,468 / 2,694 | Replaces buried openings. The dark upper opening matches the evidence. The exposed gable is the clearest hip mismatch. Mixed wins slightly across the street and clearly above. The close views tie. |

The blue neighbor interrupts the row. The dark glass and doors lose detail in shade. The 320 rear outline VGIN:2316783 has no separate owner in the existing near mesh. Leave it unclaimed. Distant proxies are unchanged, so the trial cannot settle a distant handoff.

## Integration and walking

The staged R8i level was `/Game/World/Regional/L_RegionalStream` in UE 5.9. Each house is one static mesh baked from the kit with the per-panel UV mapping applied. The test uses fixed-UV materials, approximating the Blender finishes. Five paths add 338 triangles to each new profile. Both profiles use 42 material sections across four components.

Reconstructing batch 0196 matched its source hash before removing the four owners. The other 172 near owners retained 59,437 of 61,163 triangles byte for byte. The five earlier upgrades retained their component fingerprint. Each install was reopened in a clean process. Checks covered source and rendered faces, collision, seven neighbor probes and eight trunks. The six Market Square control views showed no visible change. Five matched exactly and the sixth differed on 10 of 2,073,600 pixels in Mixed.

The reviewer caught five paths extending 25–41 cm onto the sidewalk. The corrected paths meet its actual edge and grade, with 8 mm buried underneath. The reviewer preferred the repair in all six readable comparisons. One view was inconclusive. A line remains at 320. [Entrance guidance](../../../../practices/entrances.md).

Five sidewalk starts and the 324 yard start passed three capsule approaches each. At five samples per joint, the slab and path supported their respective sides. The largest height difference across 6 cm was 5.5 mm including slope. The packaged BP_MarketWalker reached all six closed doors and returned at 1.5 and 4.5 m/s in both versions, 24 successful trips. No interiors or through-passage tests.

## Packaged GTX result

GTX 1650 SUPER, Windows Development, D3D11, 1920 × 1080, TSR at 100%, Epic with R8i shadow settings. Separate lateral camera flights facing each side. Three runs per direction for each final candidate and six for the original. No screenshots during timing. The first combined script failed before producing a CSV. Splitting it into two routes kept the argument length under the existing launcher limit. The failed launch contributes no frames.

| Version | Near triangles | Mean frame ms | FPS | p95 ms | Draw calls | Frames over 16.67 ms |
|---|---:|---:|---:|---:|---:|---:|
| R8i | 1,726 | 12.13 / 12.14 | 82.4 / 82.4 | 13.19 / 12.91 | 733 / 499 | 2 of 2,640 |
| Light | 5,576 | 12.26 / 12.25 | 81.6 / 81.6 | 13.38 / 13.01 | 850 / 583 | 3 of 1,320 |
| Mixed | 9,310 | 12.40 / 12.38 | 80.7 / 80.8 | 13.80 / 13.18 | 866 / 579 | 3 of 1,320 |

Read pairs as odd / even. Each run uses the same middle 220 camera samples. Rates use the median run mean for each direction. The largest spread among baseline run means was 0.28 ms. The approximately 0.13 ms between the new versions is too small to isolate the price of seams, especially as the odd models are identical. The roughly 16–18% rise in scene draw calls merits a shared-material test before scaling. This is a local result for two views.

## Local inputs and tools

The trial package and review gallery were retired after review. To check the four houses without cooking a build, run the following from the repository root on the machine with the [regional inputs](../transfer/README.md#replay-with-the-local-regional-inputs). The first two commands also prepare the other six descriptions for the transfer tests. The last two suites skip the geometry checks if their generated inputs are absent.

```powershell
$b = 'tools/regional/buildings'
python -B "$b/transfer/context.py"
python -B "$b/transfer/build.py"
python -B "$b/wolfe/geometry.py"
python -B "$b/wolfe/residual.py"
python -B -m unittest discover -s "$b/transfer"
python -B -m unittest discover -s "$b/wolfe"
```

Preserve the reference package and main project. Use a temporary staging project with independent copies of the files verified by `Saved/regional-rollout/R8i/packaged.json` under `Saved/regional-rollout/Wolfe6/region`. All paths below start in the repository root.

1. Use the buffers from the commands above. For a Wolfe-only build, add `--refs T04 T06 T07 T08` to the build command and omit the ten-site transfer tests.
2. Set `WOLFE6_PROFILE` to `light` or `mixed`. Run [ue_install.py](ue_install.py) on that copy via separate Unreal Python commandlets with `WOLFE6_MODE` set to `install`, then `verify`. Run [ue_probe.py](ue_probe.py) on the reopened level. Keep the Light probe for the matched entry poses.
3. Use [the shared playtest path](../../../../practices/transfer.md#local-playtests) to cook one profile at a time. Run [walk.py](walk.py) with the profile name, then again with `--full`. Run [cameras.py](cameras.py) and use `--closeups --out Saved/regional-rollout/Wolfe6/closeups.json` for the second set.
4. [bench.ps1](bench.ps1) expects the verified Windows package, its relative-path SHA-256 manifest, and camera JSON beside the script on the test machine. Labels are unique per run. Use `-Poses closeups.json -Mode views` for the additional views. [timing.py](timing.py) reads local `<label>_gtx` folders using `baseline+repeat light mixed`. Read the returned camera events before comparing results.

The [M5 sources](../transfer/README.md) retain dates, observations and estimates. City EagleView imagery from January and March 2026 was visual reference only. VGIN 2026 Q4 outlines and Q3 roads are CC0. USGS 3DEP from 27 December 2022 is public domain. No photos or derived photo textures were included.

**Usage.** Through 02:40 UTC, the coordinator and five Astra teammates used 1,071,933 tokens excluding cache hits, including 154,071 output tokens. The rounded weekly account meter went from 3% to 7% used. The count includes the initial builds, repairs, review and repeat tests. Claude reported zero tokens on its rate-limited attempt. Implementation and entry testing used 525,313, independent technical and art checks 88,750, and coordination, integration, capture and reporting 457,870. Total including cached reads was 83,005,026. Account percentage also reflects any concurrent account use.
