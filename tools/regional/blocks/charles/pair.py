"""Walking route from William to Amelia, then George, on the installed regional city."""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
import compare
from hanover import pair

ROOT = compare.preview.ROLL / "Blocks03"
STREETS = {
    "F": (353133, 353491, -353468, -353255),
    "G": (353538, 353419, -353133, -353033),
}
# Across and along from William and Caroline. Pitch is in degrees and height in m.
ROUTE = [
    ("Cafe", "F", "William at Princess Anne", -98, -4, -115, 14, 10, 1.7, "The corner shop turns onto Princess Anne. Follow the canopy around the corner."),
    ("Walk", "all", "Uphill on William", -110, 3, -169, 1, 6, 1.7, "Look along William toward Charles. Both sidewalks and the corners are in this pass."),
    ("Air", "all", "Both sides of William", -47, -55, -150, 5, -47, 127, "Amelia is to the right, George to the left. Charles runs behind both blocks."),
    ("Bank", "G", "A chamfered corner", -96, 3, -115, -17, 11, 1.7, "The upper trim continues along the angled wall facing the crossing."),
    ("Lunch", "F", "The restaurant windows", -133, -3, -146, 11, 8, 1.7, "The lower restaurant frontage sits between taller shop windows."),
    ("Side", "F", "North sidewalk", -136, 7.75, -115, 9.5, 3, 1.7, "Look along the shop windows from a pedestrian’s angle."),
    ("Gables", "F", "Toward Charles", -154, -4, -179, 12, 8, 1.7, "Look across the road at the smaller shop bays under the dormers."),
    ("Cross", "all", "Charles crossing", -207, -2, -163, 1, 6, 1.7, "The road runs downhill toward Market Square from here."),
    ("Turn", "F", "Charles at William", -206, -5, -187, 19, 8, 1.7, "Follow the corner roofline from the crossing onto Charles."),
    ("Charles", "F", "The west sidewalk", -202, 18, -190, 49, 6, 1.7, "The shop row gives way to residential courts."),
    ("Court", "F", "Inside the Charles court", -187.5, 47.5, -173, 62, 12, 1.7, "The row faces inward, across a small forecourt."),
    ("Mews", "F", "Between the houses", -155, 81, -185, 86, 7, 1.7, "A sheltered strip separates the row from the backs of the Amelia houses."),
    ("Amelia", "F", "Charles at Amelia", -204, 125, -183, 104, 9, 1.7, "The residential corner sits farther back from the pavement than the William shops."),
    ("Hip", "F", "The house on Amelia", -158, 125, -158, 106, 8, 1.7, "Compare the roof, frontage and planting at the edge of the parking lot."),
    ("Island", "F", "From Amelia into the lot", -142, 124, -141, 73, -2, 1.7, "Follow the entry across the walk to the two parking aisles."),
    ("NorthLot", "F", "Amelia from above", -93, 134, -145, 73, -32, 46, "Compare the open space by Princess Anne with the smaller court behind Charles."),
    ("Aisle", "F", "Parking along Princess Anne", -100, 79, -131, 61, 0, 1.7, "Look past the tree line toward the shop backs."),
    ("Return", "F", "Princess Anne toward William", -99, 48, -111, 18, 6, 1.7, "The long sidewalk carries the route back to the corner."),
    ("Brick", "G", "On Princess Anne", -97, -37, -111, -16, 9, 1.7, "The brick block fronts the street opposite Market Square."),
    ("Portico", "G", "The curved portico", -96, -57, -119, -69, 16, 1.7, "The freestanding columns and rounded roof project into the forecourt."),
    ("Lower", "G", "The George corner", -98, -125, -121, -102, 11, 1.7, "The long brick wing turns a gable toward Princess Anne."),
    ("Row", "G", "Uphill along George", -118, -123, -165, -104, 9, 1.7, "Compare the steps and the upper levels of the row farther up the hill."),
    ("Stoop", "G", "The raised entrances", -153, -126, -172, -105, 12, 1.7, "Several address records share an entrance sequence here."),
    ("Rails", "G", "At the foot of the steps", -184.4, -115.9, -171, -108, 9, 1.7, "Check how the steps meet the sloping sidewalk."),
    ("West", "G", "George at Charles", -205, -125, -178, -109, 10, 1.7, "The end of the row and the side street meet at the crest."),
    ("CharlesSouth", "G", "Charles below William", -204, -87, -190, -65, 5, 1.7, "A much lower frontage leads to the rear parking area."),
    ("Rear", "G", "The service court", -166, -86, -138, -66, 6, 1.7, "The back walls of the larger buildings are visible from the car park."),
    ("RearHigh", "G", "South block from above", -217, -106, -145, -57, -33, 55, "The service court links the different buildings along George and William."),
    ("Terrace", "G", "The restaurant corner", -205, 5, -179, -10, 8, 1.7, "The outer corner and the long glass front face William."),
    ("Showcase", "G", "The south shopfronts", -172, 3.7, -151, -10, 7, 1.7, "Look at the differences in frontage and roof height toward the small lot."),
    ("Drive", "G", "William parking court", -133, 1.8, -135, -29, 5, 1.7, "There is a narrow opening between the last small shop and the east corner."),
    ("WilliamHigh", "all", "The full commercial row", -166, -30, -148, 15, -26, 31, "Compare the corner buildings, changes in roof height and both edges of William."),
    ("WilliamEast", "ABC", "William below Princess Anne", 16, 4, 43, -10, 4, 1.7, "A check on the existing shops farther down the hill."),
    ("Exchange", "ABC", "Caroline across from the square", -6, 5, 15, -19, 6, 1.7, "An earlier corner shares a group of meshes with the two new blocks. Check that it is intact."),
    ("BankEast", "ABC", "The arched bank windows", -104, -9, -83, 16, 11, 1.7, "Check the arched windows on the earlier William block and the shared intersection."),
]
SHOTS = [(key, name, *pose) for key, _, name, *pose, _ in ROUTE]


def cameras(only=None):
    from charles.public import surface

    return pair.poses(SHOTS, lambda xy, _: surface(xy), only)


if __name__ == "__main__":
    args = pair.options(__doc__)
    compare.run_city(ROOT, "charles", cameras(args.only), args)
