# City reconstruction research · December 2026

Research window · 27 November–27 December 2026. Dates below identify reports, project entries or releases. Project sizes, costs and timings come from the cited authors. We reviewed their methods and published results. We did not reproduce the demos or benchmark them on our GTX.

**Keep the measured city. Spend much less effort on routine addresses.** The most promising shortcut is to study several representative streets, write a few reusable local building and frontage designs, and let the generator fill intervening properties. Keep the ability to override any address. A passing view needs a convincing rhythm of lots, roofs, openings, yards and street furniture. A local landmark also needs its distinguishing features.

## Three especially useful comparisons

**Malé · 21 December.** Daniel Vogel reports 11,198 buildings across four islands in UE 5.9. The clip shows a small section. He combined simple shapes into meshes at load time, instanced repeated details and used procedural weathering. OpenStreetMap supplied streets and coastline. Satellite products supplied most massing estimates. The quoted 24.36 MB covers his generated environment representation excluding characters. It is not a whole-game download or GPU memory measurement. [Original clip](https://x.com/EpicVogel/status/2135074158677557334) · [Technical reply](https://x.com/EpicVogel/status/2135086649575145484) · [Thread with replies](https://xitter.gq/EpicVogel/status/2135074158677557334)

We can use the same design economy with our existing streamed batches. Reuse an entire porch or storefront composition, change its parameters and introduce variation through materials. Generating everything on the player's computer would introduce a separate load-time tradeoff. The published numbers give us no reason to switch how we package the city.

**Midtown Manhattan · 3 December.** Stanford and Google researchers attempted 3,788 buildings over 4 km². Stronger agents worked on a sample. Repeated architectural solutions became functions a cheaper model could call. In the library comparison, 85 consolidated functions performed better on the authors’ visual rankings than libraries of 368 or 1,421 more specialized functions. Examples include groups of windows, shopfronts and fire escapes. Geometry checks found misplaced parts. Render comparisons helped judge appearance. [Interactive Flatiron walkthrough](https://kyleleey.github.io/city_agent_web/) · [Paper, tables 2–3 and appendices B–C](https://arxiv.org/html/2612.07444v1)

I rotated 355 West 29th Street in the [interactive viewer](https://kyleleey.github.io/city_agent_web/). Its projecting bay, cornice and contrasting trim carry the street view. The long side is mostly blank. The viewer reports 308 parts, 89 moving joints and about 312,000 triangles for this example. We can borrow the façade treatment without paying for operable windows on every house. This single example gives no district-wide performance estimate.

The district run reports $1.77 and 4.45 million tokens per building including cache reads. Those figures describe model use. They exclude the work of shipping our game and cannot be converted directly to a weekly subscription percentage. A vision model scored the city comparisons. The authors say adjoining buildings were reconstructed independently. We should borrow their reusable assemblies and still inspect a whole street for repetition, gaps and continuity.

**Karachi · Devpost entry started 4 December.** A solo developer reports a month of work, 19,413 generated buildings, a Python pipeline dividing map data into 400 m chunks, headless Blender and UE 5.8. Twelve residential styles served 4,194 homes in two districts. Burns Road received special treatment with recessed shops and street props. The creator describes an initial version where districts looked too similar and identifies further integration work. [Chai and Chaos development account](https://devpost.com/software/chai-and-chaos)

This is the closest comparison to our production workflow. The important distinction is how often a person or agent must reason about a particular building. Give each street a recognizable family of treatments, then judge the result from a moving camera.

## Four different ways a clip can look convincing

| Published example | What it demonstrates | What remains unproven for us |
| --- | --- | --- |
| [Oldenburg Christmas market](https://www.reddit.com/r/GaussianSplatting/comments/1yrcs9n/a_walkable_christmas_market_with_70_million/) · 22 Dec · [Explore](https://digitaler-zwilling-360.de/lambertimarkt/) | A creator reports 7,560 camera views, roughly 70 million Gaussian splats, streaming, collision and ground following. A close visual analogue to Market Square. | The creator identifies pedestrian and skyline artifacts. The demo leaves open how to edit individual façades or change lighting throughout the day. |
| [Niantic Vega](https://www.nianticspatial.com/blog/vega) · 8 Dec · [Output formats](https://www.nianticspatial.com/products/reconstruct) | Niantic reports processing a San Francisco reconstruction with 15 billion splats over a weekend. It also offers textured meshes and collision exports. | Collection of suitable imagery is a separate task. The announcement describes custom integrations and plans general availability for January 2027. |
| [Bike Around NYC](https://bikearoundnyc.com/) · [22 Dec reporting](https://www.invenglobal.com/articles/30341/100-claude-opus-56-agents-rebuild-manhattan-and-you-can-bike-through-it) | Public records anchor streets and props. Shops and names are invented. An automated cyclist searched for places to get stuck. | Credible street life and address-level recognition are separate achievements. Our existing player tests can find the same kind of navigation failure. |
| [OpenGeoWorld](https://urbangeoanalytics.com/algorithms-softwares/opengeoworld/) · 16 and 23 Dec releases | The browser tool reports about 250 façade and roof tiles across 19 world regions and distinguishes measured, mapped, estimated and generated content. | A generic façade can look convincing at a distance while losing the door, porch or roofline a resident recognizes. |

## What our own results suggest

**Change where we spend the research time first.** On [Hawke–Pitt](R11.md#effort-and-forecast), records and images consumed 512,201 of 760,455 uncached tokens, about 67%. Of 13 confirmed detached houses, four got drafts and two of those missed visible porches. Check which sites the tool can handle before expensive individual research. Still inspect the whole block once to catch homes the inventory misclassified. This one block locates a cost. It does not predict how much of it we can save elsewhere.

The [R11 review](R11.md) found **111 of 114** drafts visually usable, including those with notes. A separate blind comparison preferred the new version 79 times, the older one 30 times and tied five. Only four of those sites had prior image review. That comparison tells us much more about appearance than resemblance to individual addresses.

## What the R11 fitter was missing

The [original screening](R11.md#how-much-of-the-region-is-reachable) flagged 1,741 of 2,648 priority records before the experimental house fitter could try them. The buildings already exist in the regional scene. The count includes 1,068 with only a terrain lookup issue, 278 with only a wall issue and 395 with both.

- **Ground heights.** On a slope, the ground under a doorstep can differ from the ground at the foot of the stairs. The [fitter](../buildings/r11/experiment.py#L113) read only three terrain tiles. Checking the six additional tiles already on disk alongside those three gave usable heights at 30,441 of 30,442 footprint corners, wall midpoints and available door points. One point at VGIN:2311661 remains unresolved. This checks data availability only. New steps and paths still need checking where they land.
- **Wall numbers.** All 673 affected records have [source outlines](../buildings/r11/inventory.py#L82). The simpler building records lack the matching numbered edges and front wall that the fitter expects. For example, [307 Hawke Street](../buildings/r11/block_observations.json#L261) has 16 edges. Knowing which one faces the street lets the generator attach the porch to the right face. The outline alone cannot establish the exact door position.

## What to borrow from Manhattan

The researchers made two versions of each of 50 varied buildings, one detailed and one inexpensive. They compared the code and renders to find recurring features the cheaper approach missed. They merged the code for those features across addresses, replayed it on the originals and tested on 50 different buildings. Their [entrance stoop example](https://kyleleey.github.io/city_agent_web/) combines 18 functions from nine buildings into one adjustable design. [Method](https://arxiv.org/html/2612.07444v1#S3.SS3) · [Worked examples](https://arxiv.org/html/2612.07444v1#A5)

The merged library saw use on 49 of 50 unseen buildings. In a separate district comparison, the model judge preferred the version with imagery and other reference material for resemblance 88% of the time over maps alone. Keep a quick visual check where evidence exists. Save deeper research for representative examples, exceptions and landmarks. [Tables 3–5](https://arxiv.org/html/2612.07444v1#S4.SS2)

Our [first automatic fit](../buildings/r11/README.md#automatic-fit-trial) at 1100 Caroline missed the side of the porch. A [revised rule](../buildings/r11/README.md#shared-edges-lower-wings-and-corner-porches) recovered the wraparound shape. That house helped us design the rule. The [subsequent trials](../buildings/manhattan/README.md) cover other houses, porch types and storefronts.

For shops, compare the [general recessed entrance](../../phase3l/kit.py#L369) with [Jewel Box](../../phase3l/william.py#L376). Its display cases turn twice at right angles. If that arrangement recurs, let the shared design vary the case widths, depth, turns and door offset. Keep the push bar on the door leaf and the jewelry displays specific to this shop.

## How this informed the toolkit

For a recurring porch or shop design, compare the existing generator and the revision on an unfamiliar block under matched light and cameras. Include a continuous walk, side views and the weakest example. Check street recognition, visible mistakes, manual minutes and uncached tokens. Account for the initial design effort separately from reuse.

The [building toolkit](../buildings/README.md) links the later local studies and active production methods. The examples in this research contributed ideas only. No external assets, code or imagery were imported.
