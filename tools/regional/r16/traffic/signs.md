# R16B street plates

[signs.py](signs.py) composes names and traffic faces into one opaque 4096 × 2048 sRGB atlas. Each plate is a closed mesh 6 mm thick. Name blades read independently on each face. Regulatory plates have bare metal backs. The same finish covers the edge, fittings and post. Existing Market Square meshes and artwork remain separate.

## Evidence and estimates

- [R16 roads](../roads.md) supplies the VGIN Q3 2026 centerlines retrieved 13 December 2026 under CC0. Of 145 distinct labels on links touching the playable area, nine describe turning movements containing “ To ”. The offline check exercises the other 136 names. This is the available vocabulary. Placement depends on the junction and the road network. Speeds 25, 35 and 45 occur in the source. The speed field alone does not establish where a plate stands.
- The brown face, cream rules and smaller low suffix follow the [4A name artwork and sources](../../../phase4a/signs.md#sources). The [4A one-way and restriction artwork](../../../phase4a/reg.md) informs the dark arrow panels and red enamel. Only original art and project code are reused. No photograph is distributed. The full name PRINCESS ANNE replaces the abbreviation on **new** blades. Widths from 0.915 to 1.83 m and a common 20 cm height favor reading at walking speed. Green outside the brown treatment, the extent of either color, post dimensions and brackets are estimates.
- [FHWA MUTCD 11th edition, revision 1, Part 2](https://mutcd.fhwa.dot.gov/pdfs/11th_Editionr1/part2r1.pdf), consulted 30 December 2026, guides shapes, symbols and approximate sizes for R1-1, R1-2, R1-3P, R2-1, R6-1, W11-2 and W16-7P. The artwork is drawn in the generator. The pedestrian warning uses yellow-green and a black walker. Place the matching diagonal arrow below it, pointing down toward the crossing. These are game estimates. They establish neither field locations nor engineering compliance.
- Oswald © 2016 The Oswald Project Authors, SIL Open Font License 1.1. Use the [pinned Google Fonts revision](https://github.com/google/fonts/tree/97b86ff6f36da243cc5de16185f9e82eebec2970/ofl/oswald) and keep the font with its OFL.txt license in the [4A cache](../../../phase4a/signs.md#sources). An alternate local cache accepts Oswald.ttf and OFL.txt under Saved/R16Traffic/sign. The painter checks the same SHA-256 in either location. Only composed text ships.

## Build and place

The 76.2 cm square `@closed` plate carries DO NOT ENTER. It follows the [4A restriction recipe](../../../phase4a/reg_Restrictions.json), including its red disc, white bar and two lines of lettering. Face it toward the prohibited approach. Keep the existing plate on the gray George and Princess Anne lamp. The [4A installation](../../../phase4a/character.json) also retains the William and Caroline blades, overhead names and two one-way plates at William and Princess Anne. The [older block sign fixtures](../../blocks/street.py) use blank panels.

Use Python 3.12, Pillow 13.0.0 and the [road dependencies](../roads.md). Call signs.build(names) once with the full list of unique street keys. Use raw street strings for green and prefix a key with “brown:” for brown. The script writes T_R16_Signs.png and atlas.json under Saved/R16Traffic/sign and returns local arrays keyed by name or traffic code. Each corner stores Unreal x, y, z in centimetres followed by UV0. Repack the entire signage batch together with the sheet when adding or removing names. Packing order and density can change.

| Part | Placement |
| --- | --- |
| signs.post(height_cm) | Translate the returned local XYZ by the pole position in world cm. The cap ends at the given height. The tail extends 8 cm below grade. Shaft radius is 3.2 cm. |
| signs.place(kit, key, pole_cm, normal_en, center_cm) | Returns absolute triangles including fittings. Use the post base in world cm and the plate center height **above that base**. The normal points from the front toward the viewer in east, north coordinates. |
| Top blades | First center at post height + 13 cm. Space following centers 23 cm apart on standalone name posts. On shared posts use 26 cm and pass `extension_cm=3` for each upper blade. Align the long edge parallel to the named road. |
| Existing pole | Pass radius_cm at the specific mounting height. For names, side=1 projects the blade to the viewer’s right and side=-1 to their left. The far end extends 4 cm plus the blade width beyond the shaft. |
| Regulatory plates | Use side=0. A rear block offsets the back 2 cm beyond the shaft. Allow clearance for the full dimensions returned by signs.dimensions(key). |
| Traffic keys | @stop, @allway, @closed, @yield, @ped, @down_left, @down_right, @oneway_left, @oneway_right, @speed_25, @speed_35, @speed_45. Directions are from the approaching viewer. |

Local front is Unreal −Y. A raw plate rotates by yaw atan2(east, north). A viewer north of the face looks south, so their right is west. Use signs.place to handle that conversion and the mounting offset together. Collision belongs on the support.

### Shared posts

The old STOP top extended 1.1 cm above the bottom of the first name blade. From walking height the near edge hid part of the letters on Wolfe (`353024e`), Parcell (`353119s`) and Pitt (`353234e`). A check against the 31 December 2026 layout for build `f7b507836e9b18f7` found 288 shared posts with overlapping heights. The highest plate was a STOP on 238, a ONE WAY arrow on 44, YIELD on four and DO NOT ENTER on two. Fourteen of the 238 had a DO NOT ENTER on the reverse at the same height.

Once a host is selected, [streets.py](streets.py) calls `signs.blade_post_height` with all its traffic plates. Extend the shaft and collar until the lower name edge clears each STOP by at least 15 cm and other plates by at least 24 cm. The wider top corners need more space in an upward view. Round the collar height up to whole centimetres. The upper blades use longer brackets to leave 6 cm between names as the view gets steeper. Each bracket seats 6 mm into the pieces above and below. The regulatory plates, posts carrying only names, side mounts and collision pins keep their heights. These gaps are visual estimates.

After the changes at Race, Amaret and Rocky Lane, 221 surviving shared posts gained 17 cm and 63 gained 26 cm. The new Race post carries STOP, Race and Amaret with centers at 251, 315 and 341 cm. DO NOT ENTER stands separately on Amaret. The resulting 285 shared posts carry 579 names. Keep the unused Rocky Ln slot in [bundle.py](bundle.py) so the same sign sheet and UVs still work.

The offline test projects plate corners toward the blade plane from 1.60 m eye height, up to 45° off normal, at horizontal distances of 2.5 m for the STOP and 5 m for the wider plates. Also inspect the upper blade from both sides. At close range one name can still obscure part of a crossing name, especially from an angle.

### Unreal and checks

In the traffic commandlet [signs_ue.prepare](signs_ue.py) takes True to import and False to verify against the staged receipt. It returns /Game/World/Regional/Traffic/M_Faces. This is a single-sided, default-lit material. BC7 with [Sharpen2](https://dev.epicgames.com/documentation/en-us/unreal-engine/python-api/class/TextureMipGenSettings) uses the World texture group's anisotropic filter under the device profile. The resident sheet occupies about 10.7 MiB with mips. Keep the game independent of Saved.

Run the offline check from the repository root.

```powershell
python -B tools/regional/r16/traffic/signs_check.py
```

[The check](signs_check.py) uses a temporary directory and exercises both colors for all 136 names, three spelling and route examples and 12 traffic plates. It checks face winding, reading direction, blank backs, float32 triangle areas, nonoverlapping padded islands, cap and bracket fit. For installation, also read both sides from the street and check the actual support, pole collision and approach direction in the integrated level.
