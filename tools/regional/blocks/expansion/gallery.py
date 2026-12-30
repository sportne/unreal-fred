"""Make a compact review from matched standalone shots, including partial retakes.

python -B tools/regional/blocks/expansion/gallery.py H:base:trial IJK:north:revision --retake repairs
"""
import argparse
from collections import Counter
from functools import cache
import hashlib
import json
from pathlib import Path
import re
import subprocess
import tempfile

import pair as shoot
import district
import review

DEST = district.ROOT / "docs/regional-rollout/Blocks04"
HERE = Path(__file__).resolve().parent
LABELS = {
    "H": ("George to Hanover · Charles to Princess Anne", "The church, raised row and parking entrances share the grade along George."),
    "I": ("Amelia to Lewis · Princess Anne to Caroline", "A glazed porch faces the garden. The houses step closer to the curb near Caroline."),
    "J": ("Amelia to Lewis · Caroline to Sophia", "Two-story porches face Caroline. The smaller workshops and service courts open to Sophia."),
    "K": ("Amelia to Lewis · Charles to Princess Anne", "The white portico, garden walls and low pool terrace break up this residential block."),
    "L": ("William to Amelia · Prince Edward to Charles", "The loft near Prince Edward and the narrow shops follow the William Street frontage."),
    "M": ("George to William · Prince Edward to Charles", "The brick offices and their rear courts meet a walled cemetery at George."),
    "N": ("Hanover to George · Prince Edward to Charles", "A columned hall fronts George. Mature trees separate its parking court from Hanover."),
    "O": ("Charlotte to Hanover · Princess Anne to Caroline", "Look for the two civic entrances and the row of different shop roofs on Caroline."),
    "P": ("Charlotte to Hanover · Caroline to Sophia", "The Caroline shops back onto a large court whose opposite edge has a long run of balconies."),
    "Q": ("Charlotte to Hanover · Prince Edward to Princess Anne", "Towers, a walled lawn and a white chapel mark the church grounds. Houses continue west."),
    "R": ("Amelia to Lewis · Prince Edward to Charles", "Hipped roofs, deep porches and a U-shaped court enclose a wooded block."),
    "S": ("Lewis to Fauquier · Princess Anne to Caroline", "The field remains open between the two clusters of houses. Mature trees favor the western edge."),
    "T": ("Lewis to Fauquier · Caroline to Sophia", "The institutional frontage, rear parking lot and small homes meet at the brick walks by Caroline."),
    "W": ("Wolfe to Charlotte · Princess Anne to Caroline", "The fenced garden and pale roof centers stand out against the earlier brick houses."),
    "X": ("Wolfe to Charlotte · Caroline to Sophia", "The striped tower and parking deck meet smaller homes near Charlotte Street."),
    "Y": ("Wolfe to Charlotte · Prince Edward to Princess Anne", "Earlier Wolfe Street houses sit below the larger service complex and its work yard."),
    "U": ("Lewis to Fauquier · Charles to Princess Anne", "A broad garden runs behind the white house on Fauquier. A parking court opens toward Princess Anne."),
    "V": ("Lewis to Fauquier · Prince Edward to Charles", "Low metal roofs and deeper porches along Prince Edward give way to enclosed rear gardens."),
    "AA": ("George to William · Liberty to Prince Edward", "Brick walks cross at a small basin. Look west toward the hall, the shops and their loading court."),
    "AB": ("William to Amelia · Winchester to Prince Edward", "The townhouse courts sit behind the commercial frontage along William."),
    "AC": ("Hanover to George · Prince Edward and the bend", "A rear lane separates the porches along Hanover from the houses facing George."),
    "AD": ("Amelia to Lewis · Winchester to Prince Edward", "Garden sheds and a small pool behind the houses sit below the corner tower."),
    "AE": ("Lewis to Fauquier · Winchester to Prince Edward", "A round drive opens off Lewis. The garden pavilion and its size are approximate."),
    "AF": ("William to Amelia · Douglas to Winchester", "An open parking deck separates two rows of tall brick façades."),
    "AG": ("Amelia to Lewis · Douglas to Winchester", "Three pitched roofs on Amelia face the taller buildings across the street."),
    "AH": ("George Street island", "A small planted island separates the two approaches to George."),
    "AI": ("William Street wedge", "Buildings turn with the diagonal toward the park."),
    "AJ": ("William to Amelia · Washington to Douglas", "Long rows of balconies overlook an open lawn and a court with a double row of parking."),
    "AK": ("Amelia to Lewis · Washington to Douglas", "Front porches face Amelia. A narrow gravel passage runs past the back gardens."),
    "AL": ("Lewis to Fauquier · Washington to Winchester", "A pair of clipped hedges leads through a garden behind the manor."),
    "AM": ("Winchester to Prince Edward · Fauquier to Hawke", "Light roofs and verandas enclose a cluster of back gardens. Pool covers and outbuilding uses are estimates."),
    "AN": ("Prince Edward to Charles · Fauquier to Hawke", "A low brick hip stands between taller houses. The thinly planted lawn along Hawke is deliberate."),
    "AO": ("Charles to Princess Anne · Fauquier to Hawke", "Houses face Charles while a parking court and service bays face Princess Anne."),
    "AP": ("Princess Anne to Caroline · Fauquier to Hawke", "Low, flat-roofed workshops meet a street lined with porches and narrow gables."),
    "AQ": ("Caroline to Sophia · Fauquier to Hawke", "A lane separates metal-roofed houses along Caroline from the more open yards on Sophia."),
    "AR": ("Washington to Winchester · Fauquier to Hawke", "Deep gardens connect the red porch roof on Washington to the closely spaced Winchester houses."),
    "AS": ("Kenmore to Barton · William to Hanover", "The field sits on a different axis from downtown. Look for the basketball court beside the gabled field house."),
    "AT": ("Hanover to Charlotte · Kenmore to Prince Edward", "Workshops, a formal garden and apartments share an unusually large block."),
    "AU": ("Charlotte to Wolfe · Kenmore to Prince Edward", "A light residential row turns into garages around a small court."),
    "AV": ("Kenmore at Prince Edward · Wolfe", "The planted triangle between three roads has no building footprint."),
    "AW": ("Jackson, Charlotte and Kenmore", "The cream gable sits on a wedge of land with a parking court on the wide end."),
    "AX": ("Kenmore to Jackson · Wolfe to Charlotte", "The ridged workshops and flat commercial roofs meet along a narrow rear service lane."),
    "AY": ("Kenmore, Hanover and Jackson", "A low white building and one-way loop leave grass at the pointed end."),
    "AZ": ("Princess Anne to Caroline · Lafayette to Wolfe", "Buff church walls and a pale metal roof stand behind two branching paths. The front row backs onto private gardens."),
    "BA": ("Caroline to Sophia · Lafayette to Wolfe", "Two four-storey blocks, one charcoal roof and one white, stand behind the older houses on Caroline."),
    "BB": ("Prince Edward to Princess Anne · Lafayette to Wolfe", "Tightly spaced gables on Wolfe give way to parking courts and small offices."),
    "BC": ("Lafayette at Kenmore · Turn lane", "The small earthen island remains open between the two lanes."),
    "BD": ("Wolfe and Jackson · Lafayette to Kenmore", "An industrial block with a broad concrete apron and loading yards."),
    "BE": ("Washington to Winchester · Hawke to Pitt", "Deep porches, a corner bay and rooftop solar frame the gardens."),
    "BF": ("Winchester to Prince Edward · Hawke to Pitt", "A dark dormer row opens onto a broad strip of grass."),
    "BG": ("Prince Edward to Charles · Hawke to Pitt", "Narrow porches and small green metal roofs run along Charles."),
    "BH": ("Charles to Princess Anne · Hawke to Pitt", "Parallel rows meet a paved forecourt at Princess Anne."),
    "BI": ("Princess Anne to Caroline · Hawke to Pitt", "Workshops, a retail wall and the shaded parking court."),
    "BJ": ("Caroline to Sophia · Hawke to Pitt", "A pale hall sits beyond the narrow houses facing Caroline."),
    "BK": ("Charles to Princess Anne · Lafayette to Frederick", "A checker-band tower and a wedge of brick flank the railway."),
    "BL": ("Princess Anne to Caroline · Lafayette to Frederick", "The depot and parking loop sit beneath the retained platform canopies."),
    "BM": ("Caroline to Sophia · Lafayette to Frederick", "Parking bays run parallel to the railway embankment."),
    "BN": ("Lee to Jackson · Charlotte to Kenmore", "Narrow frontages on Lee hide the long roof in the center."),
    "BO": ("Spottswood to Jackson · Charlotte to Wolfe", "The fenced garden row gives way to an open yard and offices."),
    "BP": ("Spottswood to Jackson · Wolfe to Lafayette", "Porches and a garage break up the approach to the open industrial yards."),
    "BQ": ("William to Cornell · Kenmore to Washington", "Cottages, long backyard fences and cemetery markers on the rise."),
    "BR": ("Washington Avenue · Cornell to the monument", "A round walk with curved approaches marks the north end of the median."),
    "BS": ("Washington Avenue · Monument to Pitt", "A long open lawn flanked by two rows of trees."),
    "BT": ("Cornell to Mary Ball · West of Washington", "Porch houses face the avenue, with courts and parkland beyond their gardens."),
    "BU": ("Pitt to Canal · Prince Edward to Charles", "A row of dormers faces Prince Edward, sharing the block with a large white hall."),
    "BV": ("Pitt to Canal · Charles to Princess Anne", "Open yards behind a small shop and the houses on Charles."),
    "BW": ("Pitt to Canal · Princess Anne to Caroline", "Metal roofs and deep narrow houses lead up to Canal."),
    "BX": ("Prince Edward to Charles · South of Frederick", "Small porch houses overlook an open parcel by a long hall."),
    "BY": ("Charles to Princess Anne · South of Frederick", "The brick apartment building rises behind a low stepped row."),
    "BZ": ("Princess Anne to Caroline · South of Frederick", "Slender porches and long yards sit behind the chimneys on Caroline."),
    "CA": ("Caroline to Sophia · Frederick to Rocky Lane", "A formal garden stretches from the large house to the river street."),
    "CB": ("Weedon to Lee · Charlotte to Hanover", "A long gravel lane serves two rows of closely spaced houses."),
    "CC": ("Hanover to Marye · Littlepage to Kenmore", "Tight rows on Marye give way to an open garden on Hanover."),
    "CD": ("Marye to Brompton · Littlepage to Kenmore", "Small dormers, porches and solar roofs above a narrow strip of gardens."),
    "CE": ("Brompton to William · Littlepage to Kenmore", "The apartments share William Street with a low shop and paved yard."),
    "CF": ("William to Sylvania · Littlepage to Kenmore", "Two service canopies, flat shops and a pool behind the houses"),
    "CG": ("Sylvania to Mortimer · Littlepage to Kenmore", "Paired dormers, stoops and planted yards"),
    "CH": ("Mortimer to Cornell · Littlepage to Kenmore", "Brick corner house, gardens and a longer east wing"),
    "CI": ("Cornell to Monroe · Littlepage to Kenmore", "A low brick bar beside open grass and dormer houses"),
    "CJ": ("Monroe to Monument · Littlepage to Kenmore", "Brick courtyard, terraces, short houses and deep lots"),
    "CK": ("Hanover to Mercer · Littlepage to Weedon", "Courtyard paving, an east–west track and the blue porch"),
    "CL": ("Mercer to Charlotte · Littlepage to Weedon", "Rooftop panels, small dormers and raised entries"),
    "CM": ("Charlotte to Wolfe · Littlepage to Weedon", "Close rows of hip roofs and full porches"),
    "CN": ("Wolfe to Lafayette · Littlepage to Weedon", "A truck court and metal workshops behind the houses"),
    "CO": ("Charlotte to Lafayette · Weedon to Spottswood", "Gardens on the line of Wolfe and paired solar roofs"),
    "CP": ("Pitt to Mary Ball · Washington green", "Median lawn and flowering trees at the north end"),
    "CQ": ("Pitt to Maury · Washington to Prince Edward", "Steeple and church grounds, a dead end and the canal bend"),
    "CR": ("Green to Maury · Fall Hill", "The white house at the point and shaded yards"),
    "CS": ("Canal to Herndon · Charles to Princess Anne", "Porch row, shop court and the corner canopy"),
    "CT": ("Canal to Herndon · Princess Anne to Caroline", "Workshops and houses near the river"),
    "CU": ("Herndon to Ford · Charles to Princess Anne", "Red roof edging and narrow garden lots"),
    "CV": ("Herndon to Ford · Princess Anne to Caroline", "Angled brick wings, a mill stack and the plaza"),
    "CW": ("Dunmore to Princess Elizabeth · Prince Edward to Charles", "Gabled houses and a broad lawn at Dunmore"),
    "CX": ("Dixon to Princess Elizabeth · Charles to Princess Anne", "Tall gables, shallow metal roofs and the garden court"),
    "CY": ("Dixon to Princess Elizabeth · Princess Anne to Caroline", "Projecting porches and a dark brick row"),
    "CZ": ("Brompton to William · Sunken to Littlepage", "Corner dormers, a parking court and garden houses"),
    "DA": ("Marye to Brompton · Sunken to Littlepage", "Narrow houses, porches and the red gable"),
    "DB": ("Hanover to Marye · Sunken to Littlepage", "Garage court, garden pool and narrow porches"),
    "DC": ("Kirkland to Hanover · Sunken to Littlepage", "Small houses and the triangular service lane"),
    "DD": ("William to Sylvania · Sunken to Littlepage", "Brick fronts and a pale portico"),
    "DE": ("Sylvania to Mortimer · Sunken to Littlepage", "Cottages, dormers and side drives"),
    "DF": ("Mortimer to Cornell · Sunken to Littlepage", "Pitched white gables and fences behind"),
    "DG": ("Cornell to Monroe · Sunken to Littlepage", "Brick flats, portico and parking court"),
    "DH": ("Monroe to Monument · Franklin to Littlepage", "Gray roofs and the long back gardens"),
    "DI": ("Monroe to Monument · Sunken to Franklin", "Woodland edge and Franklin garden wings"),
    "DJ": ("Mercer to Kirkland · Freeman to Littlepage", "The brick house, dormers and pergola roofs"),
    "DK": ("Charlotte to Mercer · Shepherd to Littlepage", "The red end house and the deep yards"),
    "DL": ("Wolfe to Charlotte · Shepherd to Littlepage", "The brick block and the four porches"),
    "DM": ("Lafayette to Wolfe · Shepherd to Littlepage", "Corner shop and grass court"),
    "DN": ("Haw to Mercer · Willis to Shepherd", "Short terraces with separate walks"),
    "DO": ("Lafayette to Haw · Willis to Shepherd", "Narrow houses and parking courts"),
    "DP": ("Lafayette to Kirkland · Sunken to Freeman", "Visitor center, loop drive and park paths"),
    "DQ": ("Cobblestone to Lafayette · Willis to Essex", "Narrow houses above apartment terraces"),
    "DR": ("Cobblestone Circle · Rail side", "Entrances, courtyards and the pool"),
    "DS": ("Cobblestone Boulevard · West court", "Three apartment houses facing the court"),
    "DT": ("Canal and Fall Hill · Charles to Princess Anne", "Brick clinic, octagonal dropoff and canal edge"),
    "DU": ("Maury to Stuart · Washington to Fall Hill", "Hipped office roofs and the smaller porch houses"),
    "DV": ("Stuart to Pelham · Washington to Fall Hill", "Tight rows, side drives and the solar roof"),
    "DW": ("Pelham to Virginia · Washington to Elmhurst", "White dormers, garden sheds and open corner"),
    "DX": ("Pelham to Virginia · Elmhurst to Fall Hill", "Short porches, the yard tree and two narrow garages"),
    "DY": ("Pelham to Virginia · Fall Hill to Charles", "Roof panels, gables and small fenced gardens"),
    "DZ": ("Pelham to Virginia · Charles to Princess Anne", "Brick hall, motor court and rear yards"),
    "EA": ("Monument to Grove · Littlepage to Kenmore", "Garden walks and townhouse parking"),
    "EB": ("Monument to Grove · Franklin to Littlepage", "Closely spaced cottages around private gardens"),
    "EC": ("Monument to Grove · Sunken to Franklin", "Gray gables in the trees by the hill"),
    "ED": ("Grove to Madison · Franklin to Littlepage", "Canal-side garden court, white garden wall and corner pool"),
    "EE": ("Virginia to Bunker Hill · Charles to Princess Anne", "Canopy, forecourt and the line of evergreens"),
    "EF": ("Virginia to Bunker Hill · Fall Hill to Charles", "Dormers on brick cottages, a pool in long gardens"),
    "EG": ("Virginia to Bunker Hill · Elmhurst to Fall Hill", "Tall pale house with a dark roof and a broad lawn"),
    "EH": ("Virginia to Bunker Hill · Washington to Elmhurst", "Low side gables and detached garages"),
    "EI": ("Virginia to Bunker Hill · Dale to Washington", "The paired cottages on Virginia and an open yard"),
    "EJ": ("Pelham to Virginia · Dale to Washington", "Compact gardens and a turn toward the water"),
    "EK": ("Bunker Hill to Hunter · Fall Hill to Princess Anne", "Small gables, two solar roofs and parking by the shop"),
    "EL": ("Bunker Hill to Fall Hill · Washington bend", "The institutional complex, crescent entrance and smaller homes"),
    "EM": ("Hunter to Elm · Fall Hill to Charles", "Cross drives and the open parcel opposite 2300 Fall Hill"),
    "EN": ("Hunter to Germania · Charles to Princess Anne", "Dark roof, sheltered drive and bright southern roof"),
    "EO": ("Ford to Germania · Princess Anne to Caroline", "From the concrete tower and workshop roofs to the radial brick wings"),
    "EP": ("Elm to Germania · Fall Hill to Charles", "Townhouse drives, rear walks and the existing Elm fronts"),
    "EQ": ("Germania to Progress · Fall Hill to Charles", "Retained commercial building and striped parking courts"),
    "ER": ("Germania to Progress · Charles to Princess Anne", "The original houses, rear lots and street trees"),
    "ES": ("Germania to Progress · Princess Anne to Van Buren", "Canopies, shop apron and a garden corner"),
    "ET": ("Germania to Progress · Van Buren to Caroline", "The long brown residential wing and smaller houses"),
    "EU": ("Progress to Bridgewater · Charles to Princess Anne", "Service bays and the open work yard"),
    "EV": ("Progress to Bridgewater · Princess Anne to Van Buren", "Side yards, porch fronts and an open lot"),
    "EW": ("Progress to Bridgewater · Fall Hill to Charles", "Small gables and a long porch row near Charles"),
    "EX": ("Progress to Bridgewater · Van Buren to Caroline", "A hipped brick court and a row of spring blossom"),
    "EY": ("Hanover to William · Sunken to College", "Apartment lawns, varied office roofs and a formal court"),
    "EZ": ("College to Moncure · Hanover to William", "Low gables, a brick wing and narrow hedged drives"),
    "FA": ("Moncure to Bright · Hanover to William", "Short houses and a longer dormered roof"),
    "FB": ("Buckner to Brent · Colony to College", "A flat-roofed walkup and deep front yards"),
    "FC": ("Brent to Dandridge · Augustine to College", "Unequal roofs, garden paths and a white corner house"),
    "FD": ("Dandridge to Payne · Augustine to College", "Side drives, dormers and tall garden trees"),
    "FE": ("Payne to Parcell · Augustine to College", "Bungalows, pool yard and low courtyard wing"),
    "FF": ("Parcell to Rowe · Augustine to College", "Small porches, long wings and service drives"),
    "FG": ("Rowe to Seacobeck · Augustine to College", "Wider lots and small garden buildings"),
    "FH": ("Seacobeck to Thornton · Augustine to College", "Pediment, twin dormers and fenced garden"),
    "FI": ("Gunnery to Dunmore · Ferdinand", "Brick school, tall windows, striped parking and a play yard"),
    "FJ": ("Lafayette to Ludlow · Young to Willis", "Narrow homes and a long clerestory industrial wing"),
    "FK": ("Ludlow to Willis · Young Street", "An open site, small pitched building and surfaced play area"),
    "FL": ("Beatson to Drever · Willis Street", "Garage backs and the shared eastern lawn"),
    "FM": ("Orkney to Drever · Beatson Street", "Three runs around a common garden"),
    "FN": ("Willis to Orkney · Beatson Street", "Estimated homes observed in the aerials beyond the older footprint data"),
    "FO": ("Palmer to Summit · Railroad to White", "Narrow pairs and deep rear gardens below Summit"),
    "FP": ("Palmer to Summit · White to Myrick", "Solar panels on a white gable and narrow houses on Palmer"),
    "FQ": ("Gates to Palmer · White to Myrick", "Low homes and sheds under mixed roofs"),
    "FR": ("Gates to Palmer · Railroad to White", "Smaller houses and broader brick ranges"),
    "FS": ("Bright to Daniel · Hanover to William", "Side gables, cottages, detached sheds and pale walks"),
    "FT": ("Daniel to Adams · Hanover to William", "Open side lawn and compact houses with rear wings"),
    "FU": ("Adams to High · William and Hanover", "Narrow two-storey houses and shaded gardens"),
    "FV": ("Stafford to College · north of William", "Faceted church roof, paved forecourt, sheds and a garden pool"),
    "FW": ("Royston to Brent · Stafford to Augustine", "Hipped roofs, circular drive and back garden pool"),
    "FX": ("Brent to Dandridge · Stafford to Augustine", "Church and play yard at one end, older houses at the other"),
    "FY": ("Dandridge to Payne · Stafford to Augustine", "Porches and gardens on a shaded residential street"),
    "FZ": ("Payne to Parcell · Stafford to Augustine", "Solar roof, side drives and dormers"),
    "GA": ("Parcell to Rowe · Stafford to Augustine", "White dormers and shallower brick houses"),
    "GB": ("Rowe to Seacobeck · Stafford to Augustine", "Mixed heights, short drives and garden sheds"),
    "GC": ("Grove to Madison · Sunken to Franklin", "Dormers and garage drives behind a tree-lined street, with a pool in a fenced garden"),
    "GD": ("Madison to Fitzhugh · Sunken Road", "Long brick house with a lower wing, garage, formal planting and open lawn"),
    "GE": ("Thornton to Powhatan · College Avenue", "Red-edged shops and a broad parking court beside the houses"),
    "GF": ("Powhatan to Snowden", "Rear parking lot alongside gabled houses and garden trees"),
    "GG": ("Seacobeck to Thornton", "Dark mansard roof, dormers, parking islands and a low drive-through"),
    "GH": ("Emancipation Highway at Snowden", "Service yard and garage bays in a triangular plot"),
    "GI": ("Stafford and Powhatan", "Small highway businesses and striped lots with planted islands"),
    "GJ": ("Buckner to Royston · Rappahannock to Stafford", "Gabled ranch houses, garden pool and sheds"),
    "GK": ("Royston to Brent · Rappahannock to Stafford", "Modest pitched roofs, small patios and detached sheds"),
    "GL": ("Brent to Dandridge · Rappahannock to Stafford", "Front lawns and cottages shaded at the rear"),
    "GM": ("Dandridge to Payne · Rappahannock to Stafford", "Brick and pale clapboard homes, screened porches and car access"),
    "GN": ("Bridgewater · Fall Hill to Wellford", "A chain of roadside workshops with hardstands and narrow planted edges"),
    "GO": ("Wellford to Race", "One large industrial roof and a service court"),
    "GP": ("Race to Charles", "Solar roof strips, small houses and workshops on the same block"),
    "GQ": ("Bridgewater to Forbes · Charles to Princess Anne", "A garage court, paired canopies and a pair of houses"),
    "GR": ("Princess Anne to Van Buren", "Single red brick building with a raised entrance, billboard and parking"),
    "GS": ("Bridgewater to Forbes · Van Buren to Caroline", "Small houses and back gardens opposite the river trail"),
    "GT": ("Forbes to Amaret · Caroline", "Pale two-storey porches, narrow rear wings and fenced gardens"),
    "GU": ("Forbes and Princess Anne", "Aqua roof, shopping arcade, curved rows of parking and planted islands"),
    "GV": ("Amaret at the highway", "The brick hall and narrow parking row"),
    "GW": ("Wallace · Charles to Wellford", "Highway showroom and service sheds"),
    "GX": ("Wellford to Fall Hill", "Long retail arcade with parking and loading access"),
    "GY": ("Wallace to Woodford · Fall Hill", "Office and parking"),
    "GZ": ("Wellford to Charles", "Garage bays and rear gardens"),
    "HA": ("Charles to Hanson", "Solar workshop and houses"),
    "HB": ("Upper Woodford", "Dormers and back lanes"),
    "HC": ("Hanson median", "Curving frontage"),
    "HD": ("Hanson to Riverside", "Spire, church and rear pool"),
    "HE": ("Executive Center Parkway", "Small hipped office"),
    "HF": ("Eagle and Emancipation", "Garage deck and garden courts"),
    "HG": ("Fall Hill and Normandy", "Shops, offices and compact houses"),
    "HH": ("Stafford and Cowan", "Open trailer lot"),
    "HI": ("Cowan and Sam Perry", "Apartments, tank and shopping center"),
    "HJ": ("Trestle to Depot", "Stepped townhouses and garage pads"),
    "HK": ("Track Circle outer row", "Upper porches and turning lanes"),
    "HL": ("City View and Headquarters", "Terraces and the woodland edge"),
    "HM": ("Tyler and Summit", "Working yards, sheds and tanks"),
    "HN": ("Hanover at High", "House on a traffic island"),
    "HO": ("Nolan and Ramble", "Terraces and a fenced court"),
    "HP": ("Highland and Beverly", "Dormers, deep lots and gardens"),
    "HQ": ("Carter Street", "A short row against the woods"),
    "HR": ("Warrenton Road", "Rough lanes and woodland"),
    "HS": ("College Avenue and Washington", "Campus, grounds and school"),
    "HT": ("Hanover to Lafayette", "Playing fields, garages and courts"),
    "HU": ("Stafford to Olde William", "Gabled courtyard and workshops"),
    "HV": ("Chatham to Gordon", "Estate clearings and a street junction"),
    "HW": ("Track Circle inner rows", "Shared green between the rear lanes"),
    "HX": ("Hanson and Emancipation", "Canopy and service court"),
    "HY": ("Shaw Court inside bend", "Porches, decks and steps"),
    "HZ": ("Ferdinand to Charles", "Stacked porches and corner apartments"),
    "IA": ("Dixon and Princess Anne", "Paired apartments and parking courts"),
    "IB": ("Caroline south", "The gabled courtyard and lower row"),
    "IC": ("River side of Caroline", "Old houses and long gardens"),
    "ID": ("Lafayette at Charles", "Railway side of the commercial frontage"),
    "IE": ("Along Prince Edward", "Church and parking apron"),
    "IF": ("Cobblestone Circle and Gunnery", "Garages by the railway"),
    "IG": ("Cobblestone Drive", "Apartments and roof courts"),
    "IH": ("Sophia · South of the tracks", "The open lot, two utility forms and the low white building follow the edge of the bank."),
    "II": ("Sophia · The stack", "A tall brick chimney rises behind two white wings."),
    "IJ": ("Lower Sophia", "Little towers, narrow frontage and the William Street crossing."),
    "IK": ("Sophia at Amelia", "The terrace, broad openings and houses face the retained Amelia corner."),
    "IL": ("Sophia at 1305", "The flat centre gives way to residential gables and garden walls."),
    "IM": ("Pitt to Hawke", "The lots slope from narrow front walks toward the river."),
    "IN": ("Upper Caroline", "A crossing and small service buildings at the edge of the woods."),
    "IO": ("Shaw Court", "The outer townhouses, their approaches and the private edge of the loop."),
    "IP": ("Gordon Street", "The rear additions face the highway behind the gardens."),
    "IQ": ("West Cambridge · Island", "The gable, hip and red roof occupy the small triangular site."),
    "IR": ("West Cambridge · Washington Street", "The tall brick gable shares a corner with the lower wing."),
    "IS": ("Lafayette · The shops", "The long dark shop roof, a separate service court and the red metal ridge above Willis."),
    "IT": ("Kinross Lane", "Attached homes on the inside of the bend."),
    "IU": ("Moray Court", "Narrow planted front gardens and garage approaches share a steep grade."),
    "IV": ("Central and Summit", "Loading doors and industrial roofs face broad open courts."),
    "IW": ("Blue Gray Parkway", "A service lane above the parkway sits well back from the road."),
    "IX": ("Myrick to Dixon", "Brick and pale gables around long back gardens."),
    "IY": ("Cowan to Nolan", "The retail strip and bank give way to garage fronts along Nolan."),
    "IZ": ("The Ramble Drive offices", "Broad bands at the roof edge and rows of parking sit below the houses."),
    "JA": ("Gilmore Street", "Compact rows follow the outer bend of the street."),
    "JB": ("Armory Drive", "Striped lots on one side and loading yards on the other."),
    "JC": ("Greenbrier Court", "Brick houses, apartment balconies and the small pool house in the woods."),
    "JD": ("Alum Spring Road", "A long warehouse roof across the trees from the apartment court."),
    "JE": ("Beulah Salisbury Road", "Small service buildings and open ground at the edge of the city."),
    "JF": ("George Washington Way", "The house facing the river, the visitor building and garden."),
    "JG": ("Caroline · The field", "The old footprint appears to be a bare pad in the winter views."),
    "JH": ("1407 Sophia", "Five dormers, a low brick wing and a garden against the bank."),
    "JI": ("500 Gunnery", "The side canopy and multipane windows of the old school."),
    "JJ": ("1400 Emancipation", "Vehicle bays and a separate entrance under a shallow canopy."),
    "JK": ("Augustine and Thornton", "A small flat roof beside a wedge of parking."),
    "JL": ("Upper Keeneland", "Garage gables, side paths and wooded rear lots."),
    "JM": ("Olde William", "Three short ridges on a curved lot by the ramp."),
    "JN": ("Van Buren and Princess Anne", "The two roofs and narrow corner at 2619."),
    "JO": ("Charles at the highway", "A small booth near the edge of the parking lot."),
    "JP": ("The bank at Wallace", "A drive around the end of a green-grey metal roof."),
    "JQ": ("The riverside field", "A park building and a small open shelter share the path."),
    "JR": ("The picnic shelter", "A hipped roof on open supports between the trees."),
    "JS": ("100 King Street", "A pale house with a green metal roof at the end of the drive."),
}
GRID = ["VUST", "RKIJ", "LFAB", "MG@C", "NHDE", "QQOP", "YYWX"]
SPECIAL = {
    "HRow": "The raised row turns toward the church. Check the piers, entries and tree clearance.",
    "JOld": "Check that the earlier work across Amelia stays in place.",
    "JBoth": "The two sides of Caroline share one capture here. Compare the openings and roof heights.",
    "KPool": "The garden stair joins the pool deck to the lawn. The basin shape is approximate.",
    "LLoft": "The aerial shows this brick loft where the city inventory left an opening. The plan and balconies are estimates.",
    "MCemetery": "The low wall, canopy and markers identify the cemetery. Individual stone locations are illustrative.",
    "QRear": "The two pools, arbors and individual garden boundaries are estimates.",
}


@cache
def run(name):
    if not re.fullmatch(r"[a-zA-Z][a-zA-Z0-9_]*", name):
        raise ValueError(name)
    return district.read(shoot.ROOT / name / "inputs.json")


@cache
def eyes(name, side):
    return district.read(shoot.ROOT / name / side / "eyes.json")


def block_scope(groups):
    modules = set(groups)
    if modules.intersection({"expansion.hvchatham", "expansion.hvcarter"}):
        modules.add("expansion.hvfronts")
    return {code for code in shoot.ROUTES if "expansion." + shoot.groups(code)[0] in modules}


def collect(runs, retakes, edition=4):
    """Base passes render the ordinary city. Only replacement passes hide meshes."""
    groups, views, stops, sources, owners = {}, [], [], {}, set()
    counts, signatures = Counter(), set()
    scopes = {}
    instances = {}
    fixes = {}
    for desc in retakes:
        left, sep, right = desc.partition(":")
        for key in eyes(right or left, "after"):
            fixes[key] = (left if sep else None, right or left)
    for desc in runs:
        area, previous, revised = desc.split(":")
        if revised not in scopes:
            after = run(revised)
            scopes[revised] = block_scope(after["groups"])
            if not scopes[revised]:
                raise ValueError(f"Use an ordinary district run for {revised}")
    requested = {k for desc in runs for a in [desc.split(":")[0]]
                 for k in (a.split(",") if "," in a or a in LABELS else a)}
    # A partial retake can render an updated district from only a few cameras.
    # Count the complete newer set when it replaces whole original sets.
    for desc in retakes:
        name = desc.split(":")[-1]
        modules = run(name)["groups"]
        scope = block_scope(modules)
        if scope and scope <= requested and all(not scope & v or v <= scope for v in scopes.values()):
            scopes.pop(name, None)
            scopes[name] = scope
    counted = set()
    for revised, scope in reversed(list(scopes.items())):
        if not scope <= requested:
            raise ValueError(f"Missing blocks from {revised} for counts: {scope - requested}")
        if scope <= counted:
            continue
        if scope & counted:
            raise ValueError(f"Partial count overlap at {revised}. Use a complete batch or a retake.")
        counted.update(scope)
        p = run(revised)["placements"]
        if scope == {"HV"}:
            # Carter and Chatham are two kilometres apart. Each local load
            # hides its own original batches. Count shared street IDs once.
            p = {actor: row for name, covered in scopes.items() if covered == scope
                 for actor, row in run(name)["placements"].items()}
        ids = {key for key, row in p.items() if row["role"] == "exterior"}
        # The two March views show a pad in place of outline 2322024.
        # It is the only site in this field. Verify the replacement itself.
        if scope == {"JG"}:
            if (ids or p.get("YD_JG_Pad", {}).get("role") != "open pad"
                    or "SM_Regional02_0150" not in run(revised)["hide"]
                    or p.get("Shared_0150", {}).get("role") != "retained"):
                raise ValueError(f"Incomplete riverside pad in {revised}")
        elif not ids:
            raise ValueError(f"Empty exteriors in {revised}")
        owners.update(ids)
        for actor, row in p.items():
            if row["role"] != "retained":
                instances[actor] = row["role"]
    for desc in runs:
        area, previous, revised = desc.split(":")
        before, after = run(previous), run(revised)
        for k in area.split(",") if "," in area or area in LABELS else area:
            if k in groups:
                raise ValueError(k)
            bounds, note = LABELS[k]
            groups[k] = [f"Block {k}", bounds]
            stops.append([shoot.ROUTES[k][0][0], k])
            route = [[k, key, name, SPECIAL.get(key, note)] for key, name, *_ in shoot.ROUTES[k]]
            if not views:
                controls = [row for row in review.VIEWS if row[0] == "MS"]
                if all(row[1] in before["views"] and row[1] in after["views"] for row in controls):
                    control = (previous, revised, controls)
                else:
                    control = None
            views.extend(route)
            for row in route:
                sources[row[1]] = (previous, revised)
    if control:
        a, b, rows = control
        groups["MS"] = ["Market Square", "Existing six-view route"]
        stops.append(["MS01", "Square"])
        views.extend(rows)
        sources.update({v[1]: (a,b) for v in rows})
    if set(fixes) - sources.keys() or len(sources) != len(views):
        raise ValueError("Unknown retake or duplicate shot")
    for k, key, *_ in views:
        before, fallback = sources[key]
        override, after = fixes.get(key, (None, fallback))
        if override:
            before = next((item for item in override.split("+") if key in eyes(item, "before")), before)
        sources[key] = before, after
        l, r = run(before), run(after)
        signatures.update([l["input_sha"], r["input_sha"]])
        names = ["expansion." + n for n in shoot.groups(k)] if k != "MS" else []
        if k == "HV":
            from importlib import import_module
            from expansion import hvfronts

            local = "expansion." + hvfronts.preview_module({key})
            required = {f"Building_{i}" for i in import_module(local).BLOCKS[k]}
            present = {n for n, v in r["placements"].items() if v["role"] == "exterior"}
            if not required <= present:
                raise ValueError(f"{after} lacks exteriors for {key}: {sorted(required - present)}")
            if not required <= owners:
                raise ValueError(f"Uncounted exteriors for {key}: {sorted(required - owners)}. Use a standalone HV retake.")
            if names[0] not in r["groups"]:
                names[0] = local
        if r["groups"] == ["expansion.join"]:
            targets = {n for n, v in run(fallback)["placements"].items() if v["role"] == "exterior"}
            if not targets <= {n for n,v in r["placements"].items() if v["role"] == "exterior"}:
                raise ValueError(f"Incomplete adjoining preview at {key}")
        elif not set(names).issubset(r["groups"]) or "expansion.regional" not in r["groups"]:
            raise ValueError(f"Incomplete integration at {key}")
        if l["views"][key] != r["views"][key] or eyes(before, "before")[key] != eyes(after, "after")[key]:
            raise ValueError(f"Camera moved at {key}")
        for name, side in [(before, "before"), (after, "after")]:
            if review.dimensions(shoot.ROOT / name / side / (key + ".png")) != (1280, 720):
                raise ValueError(f"Wrong capture size at {key}")
    if len(signatures) != 1:
        raise ValueError("Mixed city baselines")
    units = district.read(district.SAVED / "phase4c/references/inventory/buildings.json")["units"]
    addressed = {u["source_feature"].split(":")[-1] for u in units if u["kind"] == "building" and u["addresses"]}
    primary = len({x.removeprefix("Building_") for x in owners} & addressed)
    counts.update(instances.values())
    grid = [["MS" if k == "@" else k for k in row] for row in GRID]
    if edition == 5:
        grid = [["", "AL", "AE", "V"], ["AK", "AG", "AD", "R"], ["AJ", "AF", "AB", "L"],
                ["", "AI", "AA", "M"], ["", "AH", "AC", "N"]]
    elif edition == 6:
        grid = [["AR","AM","AN","AO","AP","AQ"],["AS","","","","",""],["","AT","","","",""],["","AU","","","",""]]
    elif edition == 7:
        grid = [["AY","AT","AU","W","X"],["AW","AX","AV","AZ","BA"],["","BD","BC","BB",""]]
    if not (set(groups) - {"MS"}) <= {k for row in grid for k in row}:
        ordered = [k for k in groups if k != "MS"]
        grid = [ordered[i:i+4] for i in range(0,len(ordered),4)]
        grid[-1] += [""] * (len(grid[0]) - len(grid[-1]))
    data = {
        "size": [1280, 720], "groups": groups, "views": views, "stops": stops,
        "columns": len(grid[0]), "cells": [k for row in grid for k in row],
        "exteriors": len(owners), "trees": counts["street tree"], "plants": counts["low planting"],
        "fixtures": sum(counts[k] for k in ("lamp", "bench", "bin", "pole", "sign", "signal", "rack")),
        "labels": {
            "edition": f"City expansion · {edition:02d}", "leftLabel": "Consolidated city",
            "rightLabel": "Block preview", "district": "Beyond Market Square.",
            "summary": f"{len(groups) - int('MS' in groups)} blocks include {primary} addressed building footprints.",
            "remaining": "including wings, additional structures and outbuildings",
            "references": "Visual guides came from the city’s January and March 2026 oblique photographs.",
        },
        "reports": [],
    }
    return data, sources


def publish(data, sources, dest=DEST):
    dest.mkdir(parents=True, exist_ok=True)
    stamp = dest / "captures.json"
    prior = district.read(stamp) if stamp.exists() else {}
    current = {}
    def digest(path):
        return hashlib.sha256(path.read_bytes()).hexdigest()

    for j, side in enumerate(("before", "after")):
        folder = dest / side
        folder.mkdir(exist_ok=True)
        files = [(shoot.ROOT / runnames[j] / side / (key + ".png"), folder / (key + ".jpg"))
                 for key, runnames in sources.items()]
        pending = []
        for a, b in files:
            key = f"{side}/{b.name}"
            current[key] = [digest(a), digest(b) if b.exists() else None]
            if not current[key][1] or current[key] != prior.get(key):
                pending.append((a,b))
        if pending:
            with tempfile.TemporaryDirectory(dir=dest) as temp:
                pattern = Path(temp) / "%05d.jpg"
                command = ["ffmpeg", "-hide_banner", "-loglevel", "error", "-f", "image2pipe", "-c:v", "png",
                           "-i", "pipe:0", "-pix_fmt", "yuvj444p", "-q:v", "2", str(pattern)]
                with subprocess.Popen(command, stdin=subprocess.PIPE) as proc:
                    for a, b in pending:
                        proc.stdin.write(a.read_bytes())
                if proc.returncode or len(list(Path(temp).glob("*.jpg"))) != len(pending):
                    raise RuntimeError("JPEG packing failed")
                for idx, (_, b) in enumerate(pending, 1):
                    (Path(temp) / f"{idx:05d}.jpg").replace(b)
                    current[f"{side}/{b.name}"][1] = digest(b)
    stamp.write_text(json.dumps(current), encoding="utf8")
    if (dest.parent / "Blocks/index.html").is_file():
        data["reports"].append(["../Blocks/index.html", "Block atlas ↗"])
    if (dest / "report.html").is_file():
        data["reports"].append(["report.html", "Coverage and review ↗"])
    text = (HERE.parent / "review.html").read_text("utf-8")
    text = text.replace(' + ".png"', ' + ".jpg"').replace("building groups and kept ", "exterior groups, ")
    text = text.replace("/*GALLERY*/", json.dumps(data, ensure_ascii=True))
    (dest / "index.html").write_text(text, encoding="utf8")
    print(data["labels"]["summary"], len(sources), "pairs", data["exteriors"], "exteriors")


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("runs", nargs="+", help="LETTERS:before_run:after_run")
    ap.add_argument("--retake", nargs="*", default=[])
    ap.add_argument("--edition", default=4, type=int)
    args = ap.parse_args()
    publish(*collect(args.runs, args.retake, args.edition),
            dest=DEST.parent / f"Blocks{args.edition:02d}")
