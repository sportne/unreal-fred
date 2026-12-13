"""3K working dimensions, metres in the 2A street frame.

The edge endpoints below select NEAREST top vertices on the actual 2B solid.
Shop rhythm is a spacing study. No geocoded address is used as a wall edge.
Adjust module count, upper windows, doorway fraction, color and canopy here.
3G owns the inward elevations unless specifically noted in block.py.
"""
# All visual colors are rough linear RGB, designed for the current neutral greybox.
COLORS = dict(cream=(.73,.676,.565), stone=(.47,.427,.36),
              clay=(.32,.125,.079), umber=(.213,.091,.064),
              pale=(.63,.58,.497), shade=(.036,.065,.082),
              blue=(.063,.138,.17), dark=(.037,.039,.042),
              sage=(.072,.157,.126), plum=(.245,.056,.057),
              copper=(.12,.304,.278), ash=(.33,.325,.306),
              steps=(.51,.452,.365), marker=(.61,.584,.50),
              fence=(.045,.050,.049), walk=(.26,.106,.072),
              shrub=(.115,.197,.092))

# Group E staircase study. Six risers on the tower are observed. Side
# counts, landing depths and widths account for the estimated street slope.
# Landing depth, width, rise count, tread and top elevation in metres.
FLIGHTS = {'left':(.82,2.65,5,.31,20.35),
           'center':(1.,3.36,6,.31,20.35),
           'right':(.82,2.65,6,.31,20.35)}

# Group C. Open gate and a dogleg to the Hall. Keep marker clusters to
# either side. These are massing coordinates, not surveyed plots.
PATH = [(90.52,78.30),(79.1,78.30),(73.75,72.),(73.75,66.24)]

# The source shells retain all 2A roof pitches and each wall's unique street skew.
# Eave band, glass and entrance accents are deliberately schematic.
# (group, section, from, to, outward normal hint, modules, upper bays,
#  horizontal door fraction in each module, shopfront color, canopy depth)
SHOPS = [
    ('A','Alley_South_Low',(9,45),(9,53),'-u', 1,0,.53,'plum',.84),
    ('A','Caroline_01',(9,53),(9,60),'-u', 1,3,.32,'dark',0),
    ('D','William_Corner',(9,9),(8.71,23.57),'-u', 2,6,.51,'sage',.53),
    ('D','William_Corner',(9,9),(33,9),'-v', 3,8,.32,'sage',0),
    ('D','William_02',(33,9),(40,9),'-v', 1,3,.52,'plum',.65),
    ('D','William_03',(40,9),(47,9),'-v', 1,2,.25,'dark',0),
    ('B','William_04',(47,9),(53,9),'-v', 1,3,.51,'dark',.5),
    ('B','William_05',(53,9),(61,9),'-v', 1,3,.74,'cream',0),
    ('B','William_06',(61,9),(68,9),'-v', 1,3,.26,'plum',0),
    ('B','William_West',(68,9),(75,9),'-v', 1,3,.52,'sage',.55),
    ('F','Caroline_02',(9,61),(9,69),'-u', 1,3,.50,'dark',0),
    ('F','Caroline_03',(9,69),(9,85),'-u', 2,6,.32,'plum',.68),
    ('F','Caroline_04',(9,85),(9,93),'-u', 1,3,.5,'sage',0),
    ('F','Caroline_05',(9,93),(9,106),'-u', 2,6,.64,'cream',0),
    ('F','George_Low',(9,106),(9,112),'-u', 1,2,.5,'dark',0),
    ('F','George_Low',(9,112),(15,112),'+v', 1,2,.31,'dark',0),
]

# Each original 2B section is owned by one group. Colors on the original
# 3G square-facing shells stay close to the accepted proxies.
WALLS = {
    'A': dict(Alley_South_Low='ash',Alley_South_Gable='clay',Caroline_01='umber'),
    'B': dict(William_04='clay',William_04_Rear='clay',William_05='umber',
              William_06='clay',William_West='umber',William_West_Rear='pale'),
    'C': dict(Church_Hall='pale',Church_Annex='pale',Church_West='pale'),
    'D': dict(William_Corner='pale',William_02='clay',William_03='stone'),
    'E': dict(Church_Nave='pale',Church_East='pale',Church_Link='pale',
              Church_Tower='pale',Church_Spire='copper',
              **{'Church_Belfry_'+str(i):'cream' for i in range(1,5)}),
    'F': dict(Caroline_02='clay',Caroline_03='stone',Caroline_04='umber',
              Caroline_04_Rear='umber',Caroline_05='clay',George_Low='cream',
              George_Court='ash',George_Rear='clay'),
}
