"""Hand-reviewed C1 roof regions. Read with divisions.py after screening.

All cuts and seeds use the ROT street frame. Each row specifies a stable
child number, estimated unit number, interior point, roof elevation and role.
Several children may refer to one unit. IDs are explicit and never re-sorted.
"""


def decisions():
    return {
        **additional(),
        2317291: (
            [[(-17,129),(-17,155)]],
            [(1,1,(-40,140),16.5,"roof"), (2,1,(-13,140),20.7,"front")],
            "One parcel. The old 2B break and a persistent high strip along Caroline support two roof levels only.",
            (1,1,130)),
        2317315: (
            [[(110,28.5),(124,28.5)], [(110,34.5),(124,34.5)], [(121.5,35),(121.5,49)]],
            [(1,1,(116,19),28.1,"front"), (2,2,(116,31),26.9,"front"),
             (3,3,(116,42),32.3,"front"), (4,3,(134,42),30.5,"rear")],
            "Three Princess Anne bands from 2B. Three parcel intervals and USGS heights agree. Keep the long return wing lower.",
            (0,1,111.8)),
        2317343: (
            [[(63,-10),(63,-23)],[(74,-10),(74,-23)],[(53,-23),(63,-23),(74,-23),(92,-23)],
             [(63,-23),(63,-39)]],
            [(1,1,(58,-15),24.1,"front"), (2,2,(70,-15),26.4,"front"), (3,3,(80,-15),32.0,"front"),
             (4,1,(58,-32),19.0,"rear"), (5,2,(72,-32),27.5,"rear")],
            "Old William roof breaks at 63 and 74 m match parcel intervals near 65 and 74. The high corner drops behind the front. Rear levels simplify the mixed returns.",
            (1,-1,-11)),
        2317360: (
            [[(16,-10),(16,-21.8)],[(30,-10),(30,-21.8)],[(39,-10),(39,-21.8)],[(46.5,-10),(46.5,-21.8)],
             [(8,-21.8),(16,-21.8),(30,-21.8),(39,-21.8),(46.5,-21.8),(55,-21.8)],
             [(52.8,-37),(52.8,-56)],[(65,-38),(65,-49)]],
            [(1,1,(12,-15),21.5,"front"),(2,1,(20,-15),21.3,"front"),(3,2,(33,-15),20.6,"front"),
             (4,3,(43,-15),23.4,"front"),(5,4,(50,-15),22.4,"front"),(6,1,(12,-36),19.6,"rear"),
             (7,1,(59,-43),22.4,"rear"),(8,5,(77,-43),28.6,"front")],
            "Retain the 2B William rhythm and high Princess Anne wing. The weak first break stays within one group. The court and rear are approximated separately.",
            (1,-1,-11.2)),
        2317336: (
            [[(116,-10),(116,-23)],[(129,-10),(129,-23)],[(144,-10),(144,-23)],
             [(109,-23),(116,-23),(129,-23),(144,-23),(166.8,-23),(166.8,-27)]],
            [(1,1,(113,-16),27.2,"front"), (2,2,(123,-16),30.7,"front"), (3,3,(136,-16),27.8,"front"),
             (4,4,(160,-16),29.5,"front"), (5,1,(135,-32),24.6,"rear")],
            "Extend the four supported William bands from 2B, grouping close heights beyond the earlier clip. One lower rear roof simplifies the long wing.",
            (1,-1,-11)),
        2317271: (
            [[(23.5,130),(23.5,177),(21.5,179.2),(23.5,182),(23.5,186.5)],
             [(39.5,130),(39.5,157)],[(8,186.5),(23.5,186.5),(52,186.5)],
             [(8,201.5),(32,201.5)],[(42,201.5),(52,201.5)]],
            [(1,1,(16,138),23.8,"front"), (2,2,(32,140),20.3,"front"), (3,3,(44,135),21.6,"front"),
             (4,4,(15,194),25.6,"front"), (5,5,(15,208),20.0,"front")],
            "George cuts follow 2B at 23.5 and 39.5 m. Caroline parcel lines near 186 and 201 coincide with a high band then a drop. Keep the fragmented court wing coarse.",
            (1,1,132.2)),
    }


def additional():
    return {
        2317268: (
            [[(-22,160),(-22,192),(-32,192),(-32,208),(-30,208),(-30,235)],
             [(-22,176.5),(-8,176.5)],[(-22,185.5),(-8,185.5)],[(-22,192),(-8,192)],
             [(-32,201),(-8,201)],[(-30,208),(-8,208)]],
            [(1,1,(-15,168),18.5,"front"),(2,2,(-15,180),16.5,"front"),
             (3,3,(-15,188),19.1,"front"),(4,4,(-15,196),25.8,"front"),
             (5,5,(-15,204),22.1,"front"),(6,6,(-15,219),20.9,"front"),
             (7,1,(-30,175),15.2,"rear")],
            "Caroline toward Hanover. Keep sustained changes near parcel transitions at 176.5, 186, 193, 200 and 208 m. Coarse shared rear roof. Similar adjacent levels stay grouped.",
            (0,-1,-10)),
        2317424: (
            [[(-23,-98.3),(-8,-98.3)],[(-22,-98.3),(-22,-40.7)],
             [(-22,-91),(-8,-91)],[(-22,-82),(-8,-82)],[(-22,-75),(-8,-75)],
             [(-22,-61),(-8,-61)],[(-22,-54),(-8,-54)],[(-26,-40.7),(-8,-40.7)]],
            [(1,1,(-17,-105),21.1,"front"),(2,2,(-16,-95),23.9,"front"),(3,3,(-16,-86),22.2,"front"),
             (4,4,(-16,-79),19.9,"front"),(5,5,(-16,-69),23.4,"front"),
             (6,6,(-16,-58),21.4,"front"),(7,7,(-16,-47),20.5,"front"),
             (8,8,(-16,-22),17.8,"front"),(9,4,(-30,-65),17.4,"rear")],
            "Caroline north of William. Group adjoining similar heights at the 68 and 47 m parcel lines. Use one coarse level for the mixed rear extensions. The wide corner has a lower roof.",
            (0,-1,-10.5)),
        2317298: (
            [[(171.5,6),(171.5,28),(192,28)]],
            [(1,1,(161,40),24.6,"roof"),(2,1,(178,17),29.0,"roof")],
            "The William and Charles corner has a persistent higher area. Mixed roof slopes. Retain one group.",
            None),
        2317372: (
            [[(-92,-18),(-72,-18),(-72,-9)]],
            [(1,1,(-78,-14),18.8,"front"),(2,1,(-65,-16),15.5,"roof")],
            "A high William strip ends near u -72 and drops to the rear at v -18. No distinct frontage parcel at that step.",
            None),
        2317388: (
            [[(47,-94),(47,-71)],[(62,-62),(62,-89),(70,-89)]],
            [(1,1,(20,-80),22.5,"roof"),(2,1,(54,-93),30.0,"roof"),(3,1,(78,-78),23.2,"roof")],
            "Broad central and northern high roof between low wings. Unusually tall localized returns need review, so omit speculative tower detail. Keep one parent group.",
            None),
        2317462: (
            [[(-71.5,-142),(-71.5,-130)],[(-84,-141),(-71.5,-141)]],
            [(1,1,(-77,-135),18.4,"front"),(2,2,(-68,-140),19.1,"front"),(3,1,(-77,-144),14.7,"rear")],
            "The western roof drops behind the street row. Group near the notch and parcel boundary. The front contrast is modest.",
            None),
        **simple(),
    }


def simple():
    # A single manually located line. Adjacent roof-only regions keep one
    # grouping, independent parcel and roof evidence can support two groups.
    rows = {
        # ID, split axis, station, seed A/B, levels A/B, groups, rationale
        2317228: (0,36,(19,224),(44,224),27.1,23.5,2,
                  "The Hanover opening separates a tall Caroline end and a lower eastern wing on different parcels."),
        2317261: (1,76.2,(188,66),(188,83),22.7,25.3,2,
                  "Charles parcel line at 76.3 m aligns with the raised southern wing. Group the two lower northern bays."),
        2317283: (1,24.8,(213,15),(214,33),28.9,24.8,2,
                  "The William corner ends at the parcel line near 24.4 m. Two lower Charles sections remain grouped."),
        2317448: (0,-26,(-32,-139),(-19,-139),19.6,24.5,1,
                  "A single Caroline mass with six adjacent scan windows showing a higher front roof."),
        2317257: (1,102,(146,96),(146,104),33.0,29.7,1,
                  "One footprint with a repeated cross-roof drop in five adjacent scan windows."),
        2317299: (1,-20,(247,-27),(250,-15),23.6,30.4,1,
                  "The high William strip and two lower rear fingers read as one mass with two roof levels."),
        2317294: (1,-22,(266,-26),(266,-16),23.4,29.5,1,
                  "The low rear and taller William end persist across most of this narrow footprint."),
        2317318: (1,-31,(214,-38),(216,-20),24.5,33.0,1,
                  "Keep the narrow rear extension low and the broad William roof tall in one mass."),
        2317502: (0,-28,(-32,-195),(-20,-195),17.8,20.5,1,
                  "Repeated higher front roof over four scan windows. Approximate the variation along both strips."),
    }
    result = {}
    for oid,(axis,at,a,b,za,zb,groups,note) in rows.items():
        line = [(at,-400),(at,400)] if axis==0 else [(-400,at),(400,at)]
        result[oid] = ([line],[(1,1,a,za,"roof"),(2,groups,b,zb,"roof")],note,None)
    return result


# A flag queues human inspection. It is not permission to invent a split.
HOLD = {
    2317219: "Five address labels, one qualifying lot and a broad 24–25 m roof. No persistent step.",
    2317223: "Raised southeast corner appears to cross the parcel line. Mixed slopes and sparse points leave the start uncertain.",
    2317230: "Elevated central ridge between lower sides. A pitched roof could explain the variation.",
    2317233: "Compact single lot. Continuous high ridge between lower edges despite three addresses.",
    2317238: "High central ridge with isolated tall returns. Individual facade boundaries unresolved.",
    2317264: "Gentle longitudinal fall, no reliable break between addresses.",
    2317269: "Broad rise across a single lot, with mixed marginal returns. No clear step location.",
    2317284: "Two perpendicular local hits, mixed low southeast corner. Verify footprint and occlusion before cutting.",
    2317306: "Small corner. Narrow raised strip near u 158 and separate high rear returns. Insufficient evidence for the extent.",
    2317320: "Roughly continuous 25 m roof with slightly lower tail.",
    2317327: "Two small parcel overlaps. Variation follows the middle of the roof, consistent with a ridge.",
    2317339: "Five parcel overlaps beneath a continuous longitudinal roof profile. One address.",
    2317340: "Two addresses and almost level roof around 14.7 m.",
    2317341: "Two parcel overlaps, mixed heights and sparse edge information. No sustained boundary.",
    2317347: "Two linked wings. Height gradient does not clearly follow the parcel boundary.",
    2317348: "Thin courtyard infill. Two parcel overlaps and no interior address. Keep original coverage.",
    2317356: "Two addresses under a nearly level 14.7 m roof.",
    2317395: "Small near-continuous roof with two addresses, sparse lower hits.",
    2317473: "Localized high ridge and low tip on a notched plan. Boundary position uncertain.",
    2317477: "Three address and parcel bands but similar frontage heights. Check facades before separating.",
    2317483: "Irregular pitched roof with a high center. Address count does not locate a step.",
    2317491: "Two long wings with a changing slope around the bend, no consistent cross-wing discontinuity.",
    2317496: "Low continuous roof despite two addresses.",
    2317505: "Sparse short roof with gradual changes across its width.",
    2317529: "One broadly level roof with low returns concentrated at its edge.",
}
