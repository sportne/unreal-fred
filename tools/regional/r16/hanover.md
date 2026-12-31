# Hanover Street uphill from Sunken Road

Leave the bank on the south side exposed between the corner at Sunken and the first fitted curb toward College. Keep the uphill walk, the opposite walk, the road and the existing ground collision. This revision removes a visual paving layer. It does not establish a pedestrian route up the slope.

## Evidence and limits

Measure from Sunken on VGIN 353361, positive offset left toward the south bank. The asphalt ends at 5.10 m. The [HTH walk](../blocks/expansion/htstreet.json) extended to 8.41 m. At station 30 m this band rises 1.87 m across 3.31 m. At 80 m it rises 1.23 m. [Roads 06](../../phase4roads/regional.md) first fits a south gutter and curb at 120.41 m. Below that, the later [block infill](../blocks/expansion/street.py) followed the bare slope.

- [VGIN Q3 2026 centerlines and USGS 3DEP](../../../data/README.md) provide the CC0 alignment and public-domain 2022 elevation data. Between stations 20 and 30 m, median class 2 returns in half-metre bins centered at offsets 5.25, 6.25, 7.25 and 8.25 m lie about −15, +24, +77 and +190 cm relative to a local linear fit through the middle six metres of roadway. A lower shelf appears near station 110 m.
- The city's [sidewalk presence check](../../phase4roads/sidewalk_evidence.py) on 20 December 2026 classified the south side as partial and the north side as present. Survey date unknown. Only the factual classifications are used. They cannot locate an endpoint. The [2025 VGIN view](roads.md#local-centerlines) near DO_N16_7779_43 shows heavy tree shadow along the south edge. A continuous south walk is unclear. The HT January 2026 oblique is a private visual reference. No imagery or city features enter the assets.
- The exposed bank and both ends are estimates. Check again if street photography or field measurements establish steps, a path or retaining work. The [HT planting plan](../blocks/expansion/htplants.json) already leaves the wooded verge to the regional ground. Its original C314 color page gives predominantly rough grass and woodland here.

## Exact scope

The [selection](hanover.py) uses the first straight of 353361 as a fixed local frame. The lower edge runs from station 2.60 m at the road to 3.58 m at the back. Uphill, it follows the first curb at 120.41 m and angles back to 118.40 m at the outer edge. The lamp and base remain together at 124.43 m. The cut follows existing triangle edges and covers 387.26 m² in plan. The underlying C314 ground is 8 mm below the old finish at all 132 removed triangle centers.

| CityBlocks surface | Slab slot | Original faces | Removed | Retained |
| --- | ---: | ---: | ---: | ---: |
| X96Y102 | 5 | 16,105 | 68 | 16,037 |
| X96Y103 | 4 | 4,309 | 64 | 4,245 |

## Apply once and verify

From the project root with the editor closed, run [hanover_run.py](hanover_run.py) in separate UE 5.9 processes. For an already corrected checkout use only `verify`. It reads the level and installed assets without requiring transfer caches or backups.

```powershell
$ue = 'C:/Program Files/Epic Games/UE_5.9/Engine/Binaries/Win64/UnrealEditor-Cmd.exe'
foreach ($mode in 'inspect', 'apply', 'verify') {
    $env:FRED_HANOVER = $mode
    & $ue "$PWD/Fredericksburg.uproject" -run=PythonScript "-script=$PWD/tools/regional/r16/hanover_run.py" -AllowCommandletRendering -RenderOffscreen -d3d11 -UDPMESSAGING_TRANSPORT_ENABLE=false -NoAssetRegistryCache -NoSaveConfig -NoTraceServer -nop4 -unattended
    if ($LASTEXITCODE -ne 0) { throw "Hanover $mode failed" }
}
```

The default `inspect` rehearses both edits in memory against the two pinned original packages. Before saving either mesh, `apply` backs up both originals in `Saved/R16/bankCheck/before` and checks both proposed meshes. Source and render fingerprints independently cover every retained oriented triangle, material slot, location, normal and UV0–2 value. Checks also cover build settings, bounds, collision, surface bindings, nearby CityBlocks prop centers and seven ground traces. The two saves are separate. If either save or the independent verification fails, inspect the log and restore both original packages together from the hash-checked backups before retrying. Keep the backups through review.

Compare the uphill view from station 20 m, the reverse at the lamp and both ends at walking height. Check the cut across the streaming boundary and confirm the corner and north walk still read as paving.

## Walking view

The bank is more convincing from the street with the concrete removed. From the upper end, a narrow grass wedge still cuts diagonally across the last slab near the lamp. The lamp stands on the remaining pavement. For the next street layout, fit a landing and a clean end at a supported grade. Avoid extending a full slab down the slope. Across William at College, the existing sidewalk also follows a steep bank. Verify the footway there independently of the stop line.

## Future block edits

The `CityBlocks` tag identifies the original input. The separate `R16_Hanover` tag identifies the retained source geometry. A raw import must never accept these packages as unchanged originals. For an exact replay use the pinned pre-repair packages and the procedure above. For a newly authored block, subtract the south bank from the HTH walk plan before `Surface.lay` in a separate build. Preserve the corner, the first fitted curb, the adjacent links and the EYH walk across the street. Recheck the grade and props, regenerate cell identities and review the two transitions. Retire this adjustment for those new identities. Do not copy its tags or reuse old triangle numbers on a new export.
