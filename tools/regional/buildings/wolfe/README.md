# Four Wolfe Street houses in Unreal

28 December 2026 · [Descriptions and references](../transfer/README.md) · [Shared paint comparison](../runtime/README.md)

**Use Light and reserve standing seams for roofs visible from above.** The reviewer favored all four trial houses over the earlier fronts in an isolated copy of R8i. See [Ring](../production/Ring/README.md) for later integration of 324 Wolfe.

| House | Earlier / Light / Mixed triangles | Judgment and limitations |
|---|---:|---|
| [317](../transfer/fits/T04.json) | 312 / 1,136 / 1,136 | Shutters and full porch read well. A tree hides the real entrance. Position inferred. The gabled side should turn down into a hip. |
| [319](../transfer/fits/T07.json) | 234 / 1,498 / 1,498 | The two peaked entrances distinguish the duplex. The center recess may be exaggerated. |
| [320](../transfer/fits/T08.json) | 42 / 1,474 / 3,982 | Keep the offset front gable. The main roof needs a hip. The door is inferred. Mixed has a slight edge at the porch and clearly wins above. The street fronts tie. |
| [324](../transfer/fits/T06.json) | 1,138 / 1,468 / 2,694 | Replaces buried openings. The dark upper opening matches the evidence. The exposed gable is the clearest hip mismatch. Mixed wins slightly across the street and clearly above. The close views tie. |

The blue neighbor interrupts the row. The dark glass and doors lose detail in shade. The 320 rear outline VGIN:2316783 has no separate owner in the existing near mesh. Leave it unclaimed. Distant proxies are unchanged, so the trial cannot settle a distant handoff.

## Integration and walking

The staged R8i level was `/Game/World/Regional/L_RegionalStream` in UE 5.9. Each house is one static mesh baked from the kit with the per-panel UV mapping applied. The test uses fixed-UV materials, approximating the Blender finishes. Five paths add 338 triangles to each new profile. Both profiles use 42 material sections across four components.

A reconstruction of batch 0196 matched the source before removing four owners. Preserve the other 172 owners, earlier upgrades and surrounding trees. The five paths originally ran 25–41 cm onto the sidewalk. Follow the [actual edge and grade](../../../../practices/entrances.md), with an 8 mm buried return here. A line remained at 320. The packaged walker completed 24 exterior round trips across both profiles at 1.5 and 4.5 m/s, starting from five sidewalks and the 324 yard.

On the GTX 1650 SUPER, D3D11, Epic 1080p native TSR, the two lateral flights averaged about 82 FPS for Light and 81 for Mixed. Scene draw calls rose roughly 16–18% from R8i. Split odd and even sides into separate flights to stay under the launcher argument limit. The small timing differences cannot isolate the cost of seams.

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

The original Wolfe experiment used a temporary copy of the retired R8i project under `Saved/regional-rollout/Wolfe6/region`. The commands below record that experiment. For current work use [house staging](../production/README.md#recheck-locally).

1. Use the buffers from the commands above. For a Wolfe-only build, add `--refs T04 T06 T07 T08` to the build command and omit the ten-site transfer tests.
2. Set `WOLFE6_PROFILE` to `light` or `mixed`. Run [ue_install.py](ue_install.py) on that copy via separate Unreal Python commandlets with `WOLFE6_MODE` set to `install`, then `verify`. Run [ue_probe.py](ue_probe.py) on the reopened level. Keep the Light probe for the matched entry poses.
3. Use [the shared playtest path](../../../../practices/transfer.md#local-playtests) to cook one profile at a time. Run [walk.py](walk.py) with the profile name, then again with `--full`. Run [cameras.py](cameras.py) and use `--closeups --out Saved/regional-rollout/Wolfe6/closeups.json` for the second set.
4. [bench.ps1](bench.ps1) expects the verified Windows package, its relative-path SHA-256 manifest, and camera JSON beside the script on the test machine. Labels are unique per run. Use `-Poses closeups.json -Mode views` for the additional views. [timing.py](timing.py) reads local `<label>_gtx` folders using `baseline+repeat light mixed`. Read the returned camera events before comparing results.

The [M5 sources](../transfer/README.md) retain dates, observations and estimates. City EagleView imagery from January and March 2026 was visual reference only. VGIN 2026 Q4 outlines and Q3 roads are CC0. USGS 3DEP from 27 December 2022 is public domain. No photos or derived photo textures were included.
