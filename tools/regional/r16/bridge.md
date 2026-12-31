# US 1 at Cambridge Street

On the Stafford side of the bridge, one road record meets two carriageways. The original mesh closed off each end independently. The deck continued beneath short transverse walls. On a 12 m walk the character stopped after 5.66 m southbound and 4.76 m northbound. A diagonal route through the narrow gap was a poor test of access. Both straight walks cover the full 12 m in the revised game.

## What changed

- Join the parapets at the shoulders. Keep a short return on each side where the road narrows. End the median where its two sides meet and close the two small slits at the bends.
- Follow the existing deck to the far landing. Three exposed rails now meet the existing end barrier. The fourth is outside the playable area. Keep the exit barrier `X-MAIN-VGIN-757386` and the far limit of play in place.
- In the [road marking pass](roads.md), extend the double yellow 27.36 m to about 55 cm before the median and fit three white dashes. Only the existing `Finish_X97Y93` paint cell changes. Continue to omit an unsupported outside stripe southbound.

The three regional actors keep their identities, transforms, materials, streaming settings and collision roles. They reference two derived visible meshes (C320 and C326) and one hidden collision mesh (C399) in `/Game/World/Regional/StreetFinish`. Together those meshes have 10,458 triangles, down from 10,538. Deck heights, the original C3 assets, the source scenes and the Market Square startup map are unchanged.

The [later river crossing pass](bridges/README.md) builds on these three repaired meshes. They remain inputs to the installed city. Use the later records for the current visual and collision package names.

## Packaged result

Game `7f9ef02e695e97a5` passed the original four probes and all four 34 m lane walks at 1.5 and 4.5 m/s. The rendered player stopped at both returns (3.66 m each), the outside edge (3.02 m), the median (3.85 m) and the far exit (4.34 m). Distances start at the [individual test positions](bridge_check.py). They measure travel to contact.

On seven unlabeled image pairs, an independent review favored the revised model in six and saw no material difference in the northbound approach. The shoulders still step abruptly at the deck joint. The unmarked edge on parts of the span, the plain rail ends and the kink in the outer stripe at the landing are candidates for a later highway pass.

## Evidence and limits

The [C3 meshes](../../phase4handoff/c3.md) supply the modeled deck, grades and boundary. The [source notes](../../../data/README.md) cover VGIN Q3 2026 centerlines retrieved 13 December 2026 (CC0) and USGS 3DEP elevation data of 27 December 2022 (public domain). The join uses 823755, 757386 and 757387. The [2025 aerial reference](roads.md) supports two through lanes each way. The rail ends, median taper and dash spacing are modeling estimates. The source image stays out of the game.

## Verification

The [pins](bridge_pins.json) identify the original packages, three actors and their replacements. For the installed release, run [bridge_run.py](bridge_run.py) with the Unreal PythonScript commandlet, `FRED_BRIDGE=verify`, `-AllowCommandletRendering -RenderOffscreen -d3d11` and the editor closed. The read-only check uses Content and the embedded probes. It checks the saved triangles, settings, actor references and 23 traces. It needs no prior installation receipts. The release pins disable the initial write modes.

To inspect the editable construction from the original local C3 tiles and publish records, run these from the repository root in the [regional Python environment](../baseline/README.md).

```powershell
python -B tools/regional/r16/bridge.py
python -B tools/regional/r16/bridge_check.py
python -B tools/regional/r16/bridge_plan.py
python -B tools/regional/r16/bridge_test.py
python -B tools/regional/r15/walk.py Cambridge --legs Saved/R16/bridge/open.json --nullrhi
python -B tools/regional/r15/walk.py CambridgeRun --legs Saved/R16/bridge/open.json --nullrhi --full
```

The four 34 m routes follow both lane centers in each direction. The five contact probes in [bridge_check.py](bridge_check.py) target the shoulder returns, median, outer edge and far boundary. Their expected distances include the 34 cm player radius. Use the first point of contact for those tests. A stop would be a failure on a through route.
