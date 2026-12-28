# Milestone 5 · Ten buildings outside the development set

28 December 2026 UTC · Blender 5.2.1 · [Roadmap](../../../../REGIONAL_BACKLOG.md)

**Use Light as the starting point for the neighborhood test.** The blind art reviewer preferred a new version to the regional model on all ten streetside comparisons. Light tied Detailed on eight. On the other two, the visible improvement was the standing seam on a porch roof. Keep the more elaborate trim for entrances where it reads clearly in the game.

**What transferred.** The existing [multi-wing controls](../urban/README.md) could express all ten designs. Each still needed an agent to interpret imagery, orient the front, choose volumes, place openings and set heights. These are ten authored descriptions with generated models. This trial gives no estimate of an unattended conversion rate. No changes were made to the building kit, installed buildings or Unreal levels.

## Which fits to try

Each linked description separates observations, estimates and fitting decisions. The three counts include repeated triangles for the earlier Phase 2 model, Light and Detailed. The recommendations describe a future test.

| Description | Passes | Earlier | Light | Detailed | Recommendation and limitation |
|---|---:|---:|---:|---:|---|
| [1087 Winchester](fits/T01.json) | 2 | 990 | 1,957 | 4,063 | Hold. The opening above the ground-floor windows may be recessed behind a rail. The projecting bay and redder brick could change its identity. |
| [1083 Winchester](fits/T02.json) | 2 | 826 | 2,472 | 5,100 | Try Light. The right arch and left bay distinguish the pair. Check the missing dark rail. |
| [518 Sophia](fits/T03.json) | 2 | 984 | 2,558 | 4,886 | Hold. Confirm ownership of the canopy before replacing either front. Check terrace clearance beside 516. |
| [317 Wolfe](fits/T04.json) | 1 | 312 | 1,092 | 2,322 | Try Light. The pin falls on the lower wing. The approach and left entry are inferred. |
| [504 Sophia](fits/T05.json) | 2 | 386 | 1,174 | 2,374 | Try Light. Preserve the off-white door and check contrast at the frame. Some side windows are missing. |
| [324 Wolfe](fits/T06.json) | 2 | 1,138 | 1,362 | 2,588 | Compare the seamed porch with Light. Check the side steps, blank flank and dark middle window from the lot. |
| [319 Wolfe](fits/T07.json) | 1 | 234 | 1,362 | 2,576 | Try Light. Both paths meet the walk. The center recess may be too deep. |
| [320 Wolfe](fits/T08.json) | 2 | 42 | 1,422 | 3,930 | Compare the seamed red roof with Light. A plain shell becomes a paired gable bay and single right window. Door position inferred. |
| [520 Caroline](fits/T09.json) | 1 | 280 | 1,628 | 3,034 | Hold. The steep gable reads well. Check the side gallery and a roughly 1.2 m ridge offset before placing it. |
| [2010 Princess Anne](fits/T10.json) | 3 | 378 | 2,440 | 4,954 | Try Light. The right arch crowds a window. Keep the forecourt canopy separate. Check the sloped approach. |
| **Total** | **18** | **5,570** | **17,467** | **35,827** | Light uses 51% fewer triangles than Detailed and 3.14 times as many as the earlier models. |

**Milestone 6 proposal.** Compare the existing block with 317, 319, 320 and 324 Wolfe together in Unreal. Try Light first and check the two porch roofs against Detailed from the same walk. Inspect the transitions to neighbors, entry collision and real runtime cost. All three hipped houses at 317, 320 and 324 use approximate gable ends. Decide from that walk whether the kit needs the ability to combine hip ends and porch setbacks.

## What the reviews measured

- An independent Astra art reviewer saw the front, left and right approaches, entry and roof for each building. The three columns had anonymous labels and changed order per site. At the door, Detailed won six, three tied and the earlier green door won at 504 Sophia. Above the roofs Detailed won five and tied five. Blank flanks, shadowed doors and a missing gallery stood out.
- A separate Astra reviewer recorded observations directly from the oblique photos before seeing those comparisons. Light and Detailed tied for likeness on nine sites. Detailed won at 320 Wolfe for the red seams. The off-white door at 504 suits the photo even though the green door was easier to read. The aerial evidence often cannot resolve hardware, door leaves or trim. Claude reached its five-hour limit and returned no review.
- The comparison uses the actual regional02 meshes in a shared simplified setting with fixed lighting and cameras. The new descriptions include additional site evidence. The same proposed paths and 1.65 m entry cameras can miss older doors. The apparent path mismatch in an earlier model is a property of this test scene.
- The independent technical check caught a short path and coping near the neighboring property at 518. Both were corrected. Its projection (VGIN 2317003) belongs to 516 in the inventory. We included it in all versions for this trial only, alongside the main body at 518. The Winchester fronts also include separate mapped parts. Both sets of designs exclude the detached rear parts at 1087 and 320 and the pump canopy at 2010.
- All 2,133 high returns fell under the tested roof plans. These are fitting inputs. The largest discrepancies remain near the end walls on Winchester and Sophia, and the median error at 520 rose from 0.76 to 1.30 m. The centered gable there preserves the mapped side gap. The 14 ground landings cleared sampled grade, with lowest rises of 3–20 cm. All ten paths at nine buildings touched the modeled sidewalk across their width. At 2010 three doors face the paved lot. These checks cannot establish walkability.

## Sample and effort

We used the [fixed list](sample.json) and [generator fingerprints](controls.sha256) before fitting. Selection considered the 1000 block of Winchester, 500 block of Sophia and 300 block of Wolfe. Of 48 primary outlines, 23 had prior links or other exclusions. Seven more overlapped earlier footprints, sometimes by tiny amounts. We chose eight distinct cases from the remaining 18 plus two other commercial leads. No case was replaced. The two Winchester fronts are related architectural examples, so do not treat these as ten independent samples of the city. Exclude these sites and their linked parts from future unseen tests.

Site passes count changes to descriptions, including opening placement, approaches and material mapping. Three cases took one pass, six took two and the retail strip took three. Generating the two tiers from each description is automatic. Camera and tooling work is separate. At 2010 the last revision used ordinary wall pieces for the brick base so that the bond keeps a consistent scale.

**Astra usage through 01:33 UTC.** In about 47 minutes the team used 1,678,598 tokens excluding cache hits, including 172,280 output tokens. The four fitting workers accounted for 442,891 tokens on nine sites. Selection, shared survey and rendering tools took 456,450. Independent technical, art and photo reviews used 226,300. Coordination, research, the last fit and comparison work took 552,957. The rounded weekly account meter changed from 1% to 3% used. The tasks ran in parallel. Shared setup and review make a simple per-building extrapolation unreliable.

Sources follow the [project terms](../../../../data/README.md). VGIN 2026 Q4 outlines and Q3 roads are CC0. USGS 3DEP from 27 December 2022 and the US National Address Database from 30 September 2026 are public domain. Overture Places from 18 November 2026 informed local screening only. Each fit links to the City of Fredericksburg EagleView viewer with dates of the 2025–26 images used as visual reference. No photographs or photographic textures were copied into the assets.

## Replay with the local regional inputs

Run from the repository root with the existing R11 inventory, site data, R2 surfaces, R3 terrain and Phase 2 batches available. Selection verification also reads the earlier trial lists. The comparison outputs under `Saved/regional-rollout/Transfer5` are temporary. The controls check will report a mismatch if the source kit subsequently changes.

```powershell
$t = 'tools/regional/buildings/transfer'
python -B "$t/selection.py"
python -B "$t/context.py"
python -B "$t/build.py"
python -B -m unittest discover -s "$t"
& 'C:\Program Files\Blender Foundation\Blender 5.2\blender.exe' -b --factory-startup --python-exit-code 1 -P "$t/render.py" --
python -B "$t/check.py" --frames Saved/regional-rollout/Transfer5/render/frames
```
