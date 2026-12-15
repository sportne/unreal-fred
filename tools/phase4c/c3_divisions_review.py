"""C3 candidate regions in street-frame metres. No seed or transfer authorization."""


def reviewed():
    plans={}

    def add(number,lines,cells,reason):
        key=f"VGIN:{number}"
        assert key not in plans
        plans[key]=dict(lines=lines,reason=reason,regions=[
            [i,unit,[u,v],z,role] for i,(unit,u,v,z,role) in enumerate(cells,1)])

    def strips(number,axis,cuts,cells,reason):
        lines=[[(t,-5000),(t,5000)] if axis==0 else [(-5000,t),(5000,t)] for t in cuts]
        add(number,lines,[(1,u,v,z,"roof") for u,v,z in cells],reason)

    add(2316913,[[(-10,v),(42,v)] for v in (564.7,571.3)]+[[(20.4,530),(20.4,564.7)]],
        [(1,14,554,20.6,"front"),(2,15,568,18.3,"front"),(3,15,576,21.6,"front"),
         (1,26,556,17.4,"rear")],
        "Caroline. Keep the low bay between a grouped northern frontage and high southern end. Lower rear fingers behind the north group are approximate.")
    add(2310069,[[(1328,v),(1346,v)] for v in (144.1,150)],
        [(1,1337,141,46.8,"front"),(2,1337,147,49.5,"front"),(3,1337,159,47.4,"front")],
        "The second parcel carries a locally raised roof over the width. Hold similar adjacent southern lots together.")
    add(2310965,[[(1282,v),(1305,v)] for v in (145.9,152,158,164)],
        [(1,1290,142,45.7,"front"),(2,1290,148,47.7,"front"),(3,1290,155,44.5,"front"),
         (4,1290,161,47.7,"front"),(5,1290,167,44.4,"front")],
        "Two tall ridges separated by low roofs across five lots. Preserve the alternation and simplify pitch.")
    add(2321822,[[(74,-1008),(74,-976)],[(74,-960),(92,-960)]],
        [(1,45,-989,22.8,"roof"),(1,81,-990,20.2,"roof"),(1,81,-951,23.6,"roof")],
        "Two wings joined by a narrow neck. Long low arm has a pronounced higher end.")
    strips(2310998,1,[144.5],[(1212,140,41.8),(1208,149,38.9)],
           "Low extension below a continuous pitched ridge across separate lots.")
    strips(2310972,1,[158.7],[(1249,155,39.4),(1249,162,41.8)],
           "Broad lower extension behind the long high ridge.")
    strips(2317670,1,[756.4],[(-86,742,20.1),(-86,768,17.2)],
           "Repeated clear three metre drop across a narrow long building.")
    strips(2316893,0,[80.3],[(66,533,15.8),(85,533,18.7)],
           "Distinct elevated end with a level lower extension behind it.")
    strips(2324578,0,[21.3],[(15,-637,21.4),(23,-637,18.7)],
           "Repeated lower band along the full length. Ignore the small return at one end.")
    strips(2310237,0,[1269,1296],[(1260,-276,59.8),(1280,-276,57.1),(1301,-276,61.6)],
           "Two elevated flat wings flank a broad low middle connection.")
    strips(2321801,1,[-881.6],[(17,-902,19.0),(17,-860,20.9)],
           "Broad step near the change in width. Keep the narrow tail coarse.")
    strips(2316686,1,[702.5],[(64,690,16.1),(70,710,21.6)],
           "Long low arm and higher pitched wing across a narrow connection.")
    strips(2316385,0,[123,129.8],[(117,882,21.8),(127,882,19),(137,882,22.3)],
           "A distinct low connector between two high sections. Keep a single roof group.")
    strips(2324601,0,[-34.5],[(-37,-666,19.5),(-24,-666,23.3)],
           "Strong roof drop at the short return near the change in depth.")
    add(2320211,[[(522,-1518),(515,-1490)]],
        [(1,511,-1505,24.6,"roof"),(1,533,-1496,33.4,"roof")],
        "A low angled wing abuts a broad roof nearly nine metres higher.")
    strips(2307480,0,[1704.5,1721],[(1672,-719,48),(1712,-720,52.8),(1728,-717,48.4)],
           "A tall flat section interrupts a long low pitched wing. Retain the low end.")
    add(2311045,[[(1198,80),(1198,100)],[(1225,80),(1225,100)]],
        [(1,1186,90,37.0,"front"),(2,1212,90,39.0,"front"),(3,1240,90,41.2,"front")],
        "Three sustained roof levels correspond to three frontage offsets along an 81 metre row. "
        "One parcel and three interior addresses. The two joins are estimated close to the plan returns.")
    return plans
