"""Hand-edited Landscape 02 finish controls. Positions are estimates, not survey outlines.

C2 control points use the 1024 by 1280 local NAIP comparison frame with
4 pixels per metre. They are original guides, adjusted to the actual building
and walk positions. Thin connectors and material choices are interpretations.
"""
from landscape2_ground import (BASE,OUT,CLASS,Image,LOT,ROOT,ROADS,
                              load_data,reference,publish,read,save,sh,np,sites,triangles)
from landscape_ground_finish import KEY,footprint

# Surface geometry independent from graybox triangles. Ends overlap hidden
# paving/buildings intentionally, the installed owners clip the result.
# Ring is an area. Line is a path with width in metres.
RINGS = {
 'anne_lot_north': ('asphalt', [(583,153),(767,61),(825,177),(801,189),
       (825,237),(769,265),(731,188),(683,212),(667,180),(609,209)]),
 'anne_lot_south': ('asphalt', [(772,265),(832,236),(852,274),(843,279),
       (939,457),(861,497),(802,374),(807,371),(761,279)]),
 'anne_access': ('asphalt', [(798,218),(853,191),(886,257),(829,285)]),
 'anne_front': ('concrete',[(715,176),(749,159),(805,271),(786,281),(825,361),(798,374),(734,249)]),
 'hawke_court': ('asphalt',[(449,252),(533,210),(546,237),(464,278)]),
 'hawke_rear': ('concrete',[(469,277),(544,239),(559,268),(596,249),(606,269),(493,326)]),
 'charles_apron': ('asphalt',[(492,334),(527,316),(545,352),(575,337),(596,379),(520,417)]),
 'charles_side': ('concrete',[(565,454),(599,437),(610,462),(582,477),(604,527),(579,540),(549,478)]),
 'fauquier_front': ('concrete',[(596,545),(673,507),(710,579),(632,618)]),
 'fauquier_parking': ('asphalt',[(718,530),(786,496),(809,543),(741,577)]),
 'edward_parking': ('asphalt',[(256,655),(298,634),(323,686),(281,707)]),
 'edward_rear': ('concrete',[(226,544),(266,524),(284,560),(243,581)]),
 'charles_garden': ('concrete',[(469,425),(500,409),(524,457),(493,473)]),
 'charles_south_court': ('asphalt',[(630,740),(667,721),(704,795),(659,817),(650,800),(659,796)]),
 'lewis_rear': ('asphalt',[(640,873),(688,849),(716,905),(667,929)]),
 'lewis_corner': ('concrete',[(671,1036),(766,988),(790,1036),(696,1083)]),
 'edward_apron': ('asphalt',[(330,904),(395,871),(407,897),(343,929)]),
 'edward_drive': ('asphalt',[(353,966),(421,932),(439,968),(369,1003)]),
 'edward_patio': ('concrete',[(462,974),(486,962),(499,988),(475,1000)]),
 'lewis_back': ('concrete',[(477,1078),(515,1059),(525,1079),(487,1098)]),
 'charles_north_lot': ('asphalt',[(385,285),(424,265),(506,428),(478,441),(436,373),(448,365),(419,310),(403,316)]),
 'charles_north_drive': ('concrete',[(486,326),(550,294),(574,342),(519,370)]),
 'fauquier_estimate': ('asphalt',[(396,613),(407,608),(439,696),(414,712)]),
 'lewis_rear_drive': ('concrete',[(409,766),(476,733),(489,758),(422,791)]),
}
LINES = {
 'hawke_to_garage': ('asphalt',3.1,[(540,186),(570,246),(588,237)]),
 'hawke_service': ('concrete',1.5,[(599,159),(618,197),(643,185)]),
 'charles_cross': ('concrete',1.8,[(567,499),(640,462)]),
 'charles_rear': ('concrete',1.5,[(596,378),(649,352),(659,371)]),
 'anne_walk': ('concrete',1.8,[(815,455),(912,407)]),
 'fauquier_access': ('concrete',2.9,[(749,584),(726,538)]),
 'edward_lane': ('asphalt',3.4,[(200,695),(275,657),(303,713)]),
 'edward_house': ('concrete',1.3,[(136,541),(200,509)]),
 'edward_steps': ('concrete',1.1,[(159,576),(215,548)]),
 'edward_yard': ('concrete',1.2,[(169,599),(244,561)]),
 'hawke_drive': ('concrete',2.8,[(178,351),(210,416)]),
 'charles_approach': ('asphalt',3.2,[(513,447),(469,469),(491,514)]),
 'fauquier_walk': ('concrete',1.7,[(412,727),(383,669)]),
 'fauquier_west': ('concrete',1.4,[(288,791),(262,739)]),
 'fauquier_south': ('concrete',2.6,[(421,748),(457,820),(495,801)]),
 'fauquier_outhouse': ('concrete',1.9,[(508,689),(551,775)]),
 'edward_alley': ('asphalt',3.0,[(359,967),(474,910),(513,894)]),
 'lewis_drive': ('concrete',2.5,[(581,1137),(539,1053)]),
 'lewis_garden': ('concrete',1.4,[(520,1169),(486,1101)]),
 'lewis_walk': ('concrete',1.4,[(667,1077),(632,1007),(699,974)]),
 'charles_ramp': ('asphalt',3.5,[(726,874),(664,905)]),
 'charles_terrace': ('concrete',1.7,[(728,912),(666,943)]),
}


def frame(vertices):
    return [(x/4-496,392-y/4) for x,y in vertices]


def automatic(d,area):
    """Keep connected hard cells. Smooth only their boundary, retaining gaps and islands."""
    k=(d['area']==area)&(d['initial_class_id']==4)
    x,y=d['x'][k],d['y'][k]
    cells=sh.coverage_union_all(sh.box(x-.5,y-.5,x+.5,y+.5))
    candidates=[]
    for p in sh.get_parts(cells):
        if p.area>=5:
            # Fit straight runs to the stair-stepped survey at subcell tolerance.
            region=p.simplify(.65).buffer(.38,quad_segs=3).buffer(-.38,quad_segs=3).simplify(.17)
            if not region.is_empty:
                candidates.append(region)
    return sh.union_all(candidates)


# Only retain estimated connectors supported by the old hard cover and
# adjoining paved areas or buildings. These use the 2023 comparison frame.
# They are never a general rule for extending a walk or placing a curb cut.
ESTIMATED = {
    'anne_service':(2.4,[(798,478),(824,530)]),
    'anne_cross':(2.0,[(739,410),(819,370)]),
    'edward_side_north':(2.3,[(113,443),(187,591)]),
    'edward_north_back':(2.4,[(122,493),(176,466)]),
    'edward_steps_south':(1.8,[(183,615),(265,574)]),
    'edward_house_south':(1.8,[(390,1014),(448,985)]),
    'fauquier_yard':(1.7,[(388,620),(428,700)]),
    'charles_path':(2.4,[(494,448),(583,626)]),
    'charles_apron_south':(3.8,[(640,876),(725,834)]),
    'charles_walk_south':(2.0,[(517,919),(685,835)]),
    'lewis_lane':(2.2,[(650,1043),(685,1113)]),
    'lewis_apron':(4.,[(558,1170),(529,1112)]),
    'prince_walk':(1.8,[(231,720),(272,699)]),
}


def paths(d):
    controls = {'C1':[('bank_parking','asphalt',LOT)],'C2':[]}
    for key,(kind,coords) in RINGS.items():
        controls['C2'].append((key,kind,sh.Polygon(frame(coords))))
    for key,(kind,width,coords) in LINES.items():
        geom=sh.LineString(frame(coords)).buffer(width/2,cap_style='square',join_style='mitre')
        controls['C2'].append((key,kind,geom))
    prior=automatic(d,'C2')
    for name,(width,coords) in ESTIMATED.items():
        p=sh.LineString(frame(coords)).buffer(width/2,cap_style='flat')
        assert p.intersection(prior).area>=4
        controls['C2'].append((name,'hard',p))
    for group in controls.values():
        for name,kind,poly in group:
            assert poly.is_valid,(name,sh.is_valid_reason(poly))
    return controls


def surfaces(group):
    concrete = sh.union_all([g for _,kind,g in group if kind=='concrete'])
    asphalt = sh.union_all([g for _,kind,g in group if kind in ('asphalt','hard')]).difference(concrete)
    return asphalt,concrete


def classify(d,controls):
    p = d['area']=='C2'
    k=p&d['ground']
    q = sh.points(d['x'][k],d['y'][k])
    hard = sh.union_all([g for _,_,g in controls['C2']])
    dist = sh.distance(q,hard)
    d['clearance'][k]=np.minimum(dist,d['clearance'][k])
    prior=d['class_id'][k]
    # Retain 2021 lawn, low growth and woodland observations in open yards.
    # Prior roof/road conflicts and old paving outside interpreted polygons
    # receive a provisional yard finish only. They stay closed to planting.
    d['class_id'][k]=np.where(dist==0,4,np.where(np.isin(prior,[0,4]),1,prior))
    d['hardscape'][k]=dist==0
    d['eligible'][k] &= dist>=1.5
    disputed=(d['initial_class_id']==4)&(d['class_id']==1)&k
    assert not d['eligible'][disputed].any()
    trees = read(BASE.parent/'trees/placements.json')['placements']
    conflicts=[]
    for t in trees:
        if t['area']!='C2':continue
        sep=hard.distance(sh.Point(t['x'],t['y']))
        if sep<1.5:conflicts.append([t['id'],round(sep,3)])
    print('changed tree clearances',conflicts)
    save(OUT/'decisions.json',dict(frame='local EN metres',
         scope='Proposed finishes only. No planting clearance granted by inferred drive and parcel edits.',
         reference='USDA NAIP via USGS. Matching source tile dated 11 October 2023. Actual capture per pixel unconfirmed. See original metadata.',
         bank='2022 USGS 3DEP elevation evidence, 2023 image, terrain and water margins. Estimated base classes.',
         c2='Broad lots interpreted from imagery. Narrow drives, walks and paving types estimated against modeled gaps.',
         prior_hard_provisional_turf=int(disputed.sum()),closed_to_new_planting=True,
         estimated_connectors=list(ESTIMATED),no_new_curb_cuts=True,
         previous_trees_close=conflicts,
         controls={key:[dict(id=n,finish=k,polygon=sh.geometry.mapping(p)) for n,k,p in rows] for key,rows in controls.items()}))


if __name__=='__main__':
    reference()
    d,meta=load_data()
    classify(d,paths(d))
    publish(d,meta)
