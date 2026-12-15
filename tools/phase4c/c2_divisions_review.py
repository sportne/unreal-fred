"""Reviewed coarse C2 masses in the project street frame. Numbers are not ownership assertions."""


def reviewed():
    # (group, interior u, v, elevation NAVD88, role), listed in stable child ID order.
    plans = {}

    def add(k, lines, cells, reason, frontage=None):
        plans[f"VGIN:{k}"] = dict(lines=lines, reason=reason, frontage=frontage,
            regions=[[i,g,[x,y],h,role] for i,(g,x,y,h,role) in enumerate(cells,1)])

    add(2317226, [[(-20.5,249),(-20.5,355)],
                  *[[(-20.5,v),(-9,v)] for v in (278,285.5,293.6,317,341)],
                  *[[(-20.5,v),(-32 if v==278 else -54,v)] for v in (278,302.5,316.9,337)]],
        [(1,-14,260,22.8,"front"),(2,-14,282,21.1,"front"),(3,-14,289,16.5,"front"),
         (4,-14,299,20.6,"front"),(5,-14,325,22.2,"front"),(6,-14,347,20.8,"front"),
         (1,-31,257,15.3,"rear"),(3,-32,290,14.4,"rear"),(4,-25,305,16.7,"rear"),
         (5,-31,327,18.2,"rear"),(6,-31,349,18.1,"rear")],
        "Caroline east. A low bay near v 286–293 separates higher stretches. Preserve supported changes near four parcel transitions and the drop at 341. Group similar fronts. Rear fingers have much lower returns. Simplify slopes and offsets.",(0,-1,-10.3))
    add(2317211, [[(8,278),(23,278),(23,285.5),(23,294),(23,305)],
                  [(8,285.5),(23,285.5)],[(8,293),(23,293)],[(23,278),(23,270)]],
        [(1,15,275,15.7,"front"),(2,15,281,18.6,"front"),(3,15,289,19.3,"front"),
         (4,15,296,20.0,"front"),(2,27,284,15.6,"rear"),(4,25,300,15.8,"rear")],
        "Caroline west. Four intervals agree with the rising roof profile, most clearly the low north end. Keep one low rear level behind them.",(0,1,9.7))
    add(2317194, [[(26,301),(26,317),(21,326),(21,338)]],
        [(1,15,311,23.1,"front"),(1,28,316,17.2,"rear")],
        "Caroline west. One continuous higher ridge across four lots. Lower rear wings deepen toward the south. Their exact join is estimated.",(0,1,9.7))
    add(2317126, [[(8,405.2),(31,405.2)]],
        [(1,27,385,25.7,"front"),(2,16,415,19.8,"front")],
        "Caroline west. The main flat roof drops about six metres at the short southern frontage on a separate parcel. Keep the two small lower tails coarse.",(0,1,10))
    add(2317054, [[(8,443.7),(33,443.7)]],
        [(1,16,440,18.6,"front"),(2,16,455,21.4,"front")],
        "Caroline west. Parcel line at 443.7 marks a lower northern bay. Other changes appear consistent with pitched roofs.",(0,1,10))
    add(2312489, [[(465,5),(465,19.5),(441,19.5)]],
        [(1,458,14,29.8,"front"),(2,474,14,24.1,"roof")],
        "William. Higher front group with broad return to a lower level behind and west. Retain the major parcel-aligned break only.",(1,1,7.7))
    add(2317680, [[(-140,v),(-100,v)] for v in (577,586,598)],
        [(1,-130,560,15.9,"roof"),(1,-130,581,14.2,"roof"),
         (1,-130,591,20.9,"roof"),(1,-112,600,18.2,"roof")],
        "Stepped wings. Repeated six metre jump across most of the width. Keep the lower levels adjoining this upper band.")
    add(2316964, [[(8,v),(36,v)] for v in (511.9,519.8)],
        [(1,14,509,18.6,"front"),(2,16,516,20.8,"front"),(3,15,522,18.5,"front")],
        "Caroline west. A taller central bay matches the middle of three lots. Keep shallow rear variations with the fronts.",(0,1,10))
    add(2317116, [[(-26,398),(-26,406.8),(-34,406.8)],[(-26,406.8),(-8,406.8)]],
        [(1,-16,404,18.9,"front"),(2,-20,416,20.1,"front"),(1,-30,404,14.7,"rear")],
        "Caroline east. A low rear section terminates at a parcel break. Use a coarse ridge level on the higher southern section.",(0,-1,-10))
    add(2317139, [[(156,308.5),(194,308.5)],[(142,289.5),(168,289.5),(168,299)]],
        [(1,155,282,28.3,"roof"),(1,152,294,25,"roof"),(1,178,318,30.3,"roof")],
        "Three levels across a large complex. Preserve the high rectangular southern end and lower central wing. The turn is approximate.")
    add(2312483, [[(487.5,60),(487.5,40.5),(512,40.5)]],
        [(1,495,47,27.4,"roof"),(1,477,49,25,"roof")],
        "Raised rectangular corner amid a broad lower roof. Model as one complex.")

    def pair(k,axis,at,a,b,reason):
        line = [(at,-700),(at,700)] if axis==0 else [(-700,at),(700,at)]
        add(k,[line],[(1,*a,"roof"),(1,*b,"roof")],reason)

    pair(2317557,1,-304,(-44,-307,17.1),(-44,-299,19.1),
         "Broad level change across the short axis. Ignore a local high cluster on the east side.")
    pair(2316977,0,24,(17,499,20.1),(31,498,16.0),
         "Caroline west. Much lower wing behind a raised front ridge. One visible mass with a step.")
    pair(2316983,0,-27,(-33,531,18.7),(-16,525,23.8),
         "Caroline east. Much lower rear wing. Stop short of the notch to avoid implying precise depth.")
    pair(2317281,1,-23,(322,-18,28.1),(322,-34,25.8),
         "William. Retain a high front and lower rear plane. The step is approximate.")
    pair(2312960,1,-330,(226,-327,26.0),(223,-338,29.5),
         "Consistent low end at the short return, several metres below the main roof.")
    return plans


HOLDS = {
    "Oblique complex or several connected wings. No convincing straight break.":
        [2311982,2316967],
    "Continuous central roof, despite address or parcel multiplicity. Small edge variation.":
        [2312497,2312567,2312581,2317068,2317173,2312499,2317265,2317259,2317011,2317564],
    "Short tail, narrow end or small bay. Revisit the depth and significance at facade stage.":
        [2312498,2312674,2312844,2313074,2313083,2317121,2316937,2316975,2317118,
         2321514,2321560,2324498,2324501,2324489],
    "Sparse or absent returns or fragmented parcel evidence.":
        [2312778,2316915,2317073,2321518,2324641],
    "Isolated highs or mixed edge clusters. Poor support for full-width level change.":
        [2316925,2317072,2324420,2324423,2324475],
    "Similar heights, ridge patterns or gradual changes. No confident coarse seam.":
        [2317002,2317071,2317075,2317089,2317097,2317117,2317155,2317180,
         2317197,2317198,2317217,2317316,2317355,2317405,2317012,2324383,
         2324404,2324418,2324440,2324467,2324482,2324535],
    "Deck-like sloping levels merge toward one end. Flat strips would exaggerate these steps.":
        [2317136],
}
