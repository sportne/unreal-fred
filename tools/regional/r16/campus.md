# R16 · University of Mary Washington walks

The broad brick route runs from Jefferson Square past George Washington Hall and the Link, east of Ball Circle, to Palmieri Plaza and the existing arcade at Woodard. It continues past Simpson Library to the curved Hurley terrace and Alvey Green. Narrower walks join the William Street sidewalk, both sides of Double Drive, College Avenue, Sunken Road and the arena. The Alvey branch ends at the asphalt approach. The northern branch reaches the closed tower of the retained US 1 bridge. The span is still a building mass.

## Evidence and estimates

- The local [Chesapeake Bay land cover](https://doi.org/10.5066/P14BEBRC) is CC0, 2021 observations in the 2024 edition. Compare grid codes 22 and 25 in `Saved/regional-rollout/R3/codes.npy` with [the retained HS paving](../blocks/expansion/hsstreet.json) and [its January and March 2026 observations](../blocks/expansion/campus.md). These 1 m cells show impervious land, including service areas and parking. Tree cover and later construction obscure some alignments.
- The [UMW map updated summer 2026](https://documents.umw.edu/documents/2026/07/map-of-fredericksburg-campus.pdf/) informed destinations and connectivity. The [university catalog](https://catalog.umw.edu/university/campuses/) identifies the wide brick Campus Walk. Both were consulted December 29–30, 2026 for visual and factual reference only. No map artwork, imagery or city geometry enters this pass.
- The centerlines and paving are original estimates. The 2026 VGIN outlines are CC0. The terrain uses public-domain 2022 USGS 3DEP data, fitted to the regional mesh. See [geographic notes](../../../data/README.md). Entrances follow the modeled halls. Branch widths, the ring at Palmieri, concrete extents and ties to the earlier western promenade are estimates. Southeast paths near Sunken follow the older ground pattern and retained buildings. The current map shows theatre construction in this area. Revisit the connections when that site changes in the level.

## Build and review

Run `python -B tools/regional/r16/campus.py` from the project root with the regional caches present. Edit [the centerlines](campus_plan.py) in Blocks01 metres. The script clips them against the [earlier paving plans](../blocks/expansion/yards.py), building outlines and tree wells, then cuts them on the existing ground triangles. It reuses the HS brick, scored slab and formed concrete materials. The new finish is 16 mm above terrain and 8 mm above retained lawn. Terrain still supplies collision. [Packing](pack.py) reads `Saved/R16/campus/surfaces.npz` and `materials.json`.

The 68 alignments and the Ball Circle adjustment add 14,757 m² of horizontal coverage in 4,231 triangles. [Checks](campus_check.py) cover grade samples, overlap, winding, clearance to R8i trunk cylinders and the seven HS trees, plus a connected 80 cm strip in plan. The test excludes the two open arcade roofs from passage obstacles. Their columns, street furniture, exact façades, branch heights and the built game still require walking checks. Old paving fragments can remain isolated. The seven straight probes in `routes.json` include William, Jefferson, Double Drive, a Ball Circle join, Monroe, Simpson and Alvey Green.

An eighth probe passes the eastern tree well on Ball Circle. A tapered 6 m extension widens the narrow side from 0.90 to 1.44 m, adding 1.62 m² of brick. This is an estimated connection. It starts flush with the older brick and rises by 8 mm across the extension. Both surfaces follow the same UV origin. The path leaves the tree and its well intact.

About 204 m² of the new surface has a gradient over 35%. The steepest brick face is at the Link approach (54%) and the steepest slab is by the US 1 tower (46%). These are local steepest directions, including crossfall. The walk follows the existing grades without grading banks or adding steps. No accessible route is implied.

## Alvey Drive

The earlier [C3 correction](../../phase4handoff/ue_c3_install.py) raised the underside of `C320` canopy `canopy:-78:22` without moving its top. Modeled minimum clearance went from 0.21 m to 2.96 m. For vehicle work, check the saved underside and collision against the vehicle envelope on the actual road profile. The earlier walking tests do not establish vehicle clearance.
