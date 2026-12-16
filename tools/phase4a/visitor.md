# N22 • 218 William gable

SM_Fred_VisitorBoard is one editable 6.70 × 2.30 m asset with the pivot
on the existing brick wall. It projects 140 mm toward local −Y. Attach
to SM_3L_William_West facing the plaza. The twin carriers, eight shoes
and exact dimensions are inferred. Three material slots cover the enamel
artwork, shaded metal fittings and folded blue rim. No separate collider.

## Sources

W16 in the 4A survey. The [City ARB packet for 218 William, 11 May 2026, p.48](https://www.fredericksburgva.gov/AgendaCenter/ViewFile/Agenda/_05112026-2163?packet=true#page=48)
shows the blue board between the front corner and the forward attic
window. The aerial is dated 23 April 2026. The street photo is undated.
The [Wiley / UMW intersection view, 2018](https://fhm.umwhistory.org/markers/first-town-hall-market-house/)
shows a different graphic with the same heading. Private comparison only.
Image rights unverified. The riverfront illustration is an original
stylization. No city logo, seal, photo or address is reproduced.

The [city relocation record](https://www.fredericksburgva.gov/AgendaCenter/ViewFile/Item/18393?fileID=16035#page=1)
documents the move from 706 to 601 Caroline Street. The [City of Fredericksburg](https://www.fredericksburgva.gov/1371/Visitors)
and [tourism office](https://fxbg.com/contact-us/) both list 601 Caroline
Street, checked 15 December 2026. The painted board retains VISITOR CENTER
without the historical arrow, block count or route information. The sign
is at 218 William. The destination is elsewhere.

## Revision

Edit Art/Library/Streetscape/Visitor.blend directly. The background
visitor_seed.py -- --seed command is for initial creation only. It stops
if a saved scene exists. Keep the street-facing UVs when editing fittings.
Change the two heading lines or color palette in visitor.json. Run
python tools/phase4a/visitor.py --paint, then run the same script with
--check. Only T_Fred_Visitor.png and visitor.hashes.json are refreshed.
The atlas is 1024 × 512, stretched to its intended wider aspect by the
board. check_atlas(path) validates the recipe and texture without Pillow.

Use Pillow 13.0.0 and the [Oswald recipe](signs.md) for painting. Oswald
copyright 2016 The Oswald Project Authors, SIL Open Font License 1.1.
The script checks the pinned font digest. Only composed artwork ships.
