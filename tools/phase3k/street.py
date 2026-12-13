"""3K.3 street schedules. Entirely visual, retaining site and original collision.

Source keys refer to Saved/phase3k2/streets and william evidence sheets.
Latest cues from owner-provided street views, Saved/phase3l/refs. These are
visual references only. No source pixels, signage or photography in the model.
Units are metres. Dates indicate the documented view, not present tenancy.
Widths, heights, colors and uncertain continuations remain editable estimates.
"""
from math import cos, sin, pi


def streets(model, probe):
    Edge = model['Edge']
    grade = model['grade']
    model['COLORS'].update(redroof=(.29,.08,.058), paint=(.157,.361,.254),
                           ochre=(.65,.235,.075), tan=(.55,.437,.34),
                           blush=(.51,.324,.242), mauve=(.44,.33,.345),
                           steel=(.168,.212,.252), navy=(.048,.079,.143),
                           mist=(.405,.475,.528), cornflower=(.159,.29,.422))
    model['roofs']['SM_William_West']='redroof'
    model['WALLS']['B']['William_West']='clay'

    def shop(e,a,b,fraction,color,cover,h=None,width=1.16,door='dark'):
        # One door anchored to the actual pavement, shop windows on either side.
        s=a+(b-a)*fraction
        g=grade(e.xy(s,.08))
        if h is None:
            h=min(g+2.99,min(e.z,e.Z)-(.56 if e.name=='Alley_South_Low' else 2.76))
        if door=='dark':
            e.doorway(s,width,h-.04)
        else:
            # 216–218. The colored leaf ends below a dark transom band.
            head=g+2.25
            assert h>head+.22
            e.box(door,s,width,g-.13,head,.061,role='door')
            e.box('shade',(a+b)/2,b-a,head,h,.055,role='transom')
            model['thresholds'].append((e.name,*e.xy(s,.08),g,head-g))
        for x,X in ((a,s-width/2-.15),(s+width/2+.15,b)):
            if X-x>.60:
                display_top=h-.08 if door=='dark' else head
                e.box('blue',(x+X)/2,X-x,g+.49,display_top,.05,role='display')
        e.box(color,(a+b)/2,b-a+.13,h,h+.34,.12,role='fascia')
        if cover:
            e.box(color,(a+b)/2,b-a+.18,h+.015,h+.18,cover,drop=.38,
                  back=.105,role='canopy')
        return g

    def blind(e,s,w,g,top):
        e.arch('stone',s,w,g-.17,top,.049)
        e.arch('cream',s,w-.18,g-.19,top-.12,.057)

    def corner(e,william):
        # 200 William. Crown photographs show a deep porch on both faces.
        # Dark reveals in front of the intact 2B solid mark a closed entrance.
        e.band('cream',.31,.40)
        L=e.L
        e.box('clay',L/2,L,20.36,21.28,.056,role='parapet')
        e.box('cream',L/2,L+.20,20.18,20.47,.38,role='eave')
        g=grade(e.xy(1.48,.08))
        e.arch('stone',1.48,2.18,g-.15,g+3.76,.054)
        e.arch('dark',1.48,1.87,g-.13,g+3.54,.082)
        model['thresholds'].append((e.name,*e.xy(1.48,.08),g,3.54))
        e.box('cream',.20,.39,g-.16,17.31,.16)
        if william:
            # william205. After the shaded bays, a pale arcade with blind
            # intervals between the uphill entrances. Extent estimated.
            e.box('clay',(9.2+L)/2,L-9.2,17.33,20.31,.039)
            e.box('cream',(9.2+L)/2,L-9.2,g-.21,17.33,.031)
            e.box('blue',6.03,1.44,g+.83,g+2.95,.082,role='display')
            for s in [3.11,4.82,7.25,9.01]:
                e.box('cream',s,.29,g-.14,19.99,.16)
            uppers=[1.48,10.56,15.01,18.97,22.34]
            shades=[10.56,13.11]
            for s in [15.66,18.21,20.76,23.31]:
                blind(e,s,2.36,g,16.42)
            for s in [18.21,23.31]:
                base=grade(e.xy(s,.08))
                e.box('dark',s,1.16,base-.16,15.37,.088,role='door')
                model['thresholds'].append((e.name,*e.xy(s,.08),base,15.37-base))
        else:
            uppers=[1.48,5.4,9.24,13.1]
            shades=uppers[1:]
        for s in uppers:
            e.box('shade',s,1.13,17.42,19.45,.088,role='window')
        for s in shades:
            # Half-round shades expressed as a six-segment canopy volume.
            e.arch('stone',s,1.87,g+.56,g+3.83,.057)
            e.box('blue',s,1.22,g+.82,g+2.84,.079,role='display')
            y=g+2.77
            arc=[(s+.79*cos(i*pi/6),y+.72*sin(i*pi/6)) for i in range(7)]
            e.solid('sage',arc,.74,back=.02,drop=.15,role='canopy')

    for group,name,start,end,side,num,bays,fraction,color,cover in model['SHOPS']:
        e=Edge(name,start,end,side)
        assert group==e.group
        L=e.L
        if name=='William_Corner':
            corner(e,side=='-v')
            continue
        if name!='George_Low':
            e.band()
        if name=='William_02':
            # End of the pale arcade at left of william209.
            e.box('cream',L/2,L,12.89,20.12,.028)
            for s in (1.69,L-1.69):
                blind(e,s,2.96,13.1,16.66)
                e.box('shade',s,1.25,17.16,19.29,.073,role='window')
            e.doorway(1.69,1.17,15.73)
            e.box('shade',L-1.69,.96,14.21,15.79,.091,role='display')
        elif name=='William_03':
            # william209. Low blank white upper story and mauve shop.
            e.box('cream',L/2,L,17.32,19.77,.027)
            e.box('mauve',L/2,L,13.34,17.42,.031)
            e.box('shade',1.80,1.53,13.64,16.10,.049,role='recess')
            e.doorway(1.80,1.03,16.09)
            for s,w in ((.57,.89),(2.78,.67),(5.28,1.81)):
                e.box('blue',s,w,14.55,15.84,.079,role='display')
        elif name=='William_04':
            # Jewel Box is the taller white range between the mauve and black.
            e.box('cream',L/2,L,17.45,23.08,.026)
            e.windows(3,18.23,19.98,1.09)
            e.windows(3,20.76,22.51,1.09)
            e.box('navy',L/2,L,16.95,17.97,.19,role='fascia')
            for s in (.16,L-.16):
                e.box('navy',s,.32,13.90,16.97,.17,role='post')
            e.box('dark',L*.47,2.36,14.07,16.96,.043,role='recess')
            e.doorway(L*.44,1.04,16.94)
            for s in (1.27,L-1.36):
                e.box('blue',s,1.92,15.31,16.92,.159,role='display')
        elif name=='William_05':
            # william213. Dark twin recesses with an island display.
            e.box('cream',L/2,L,18.09,21.35,.026)
            e.windows(4,18.72,20.76,1.05)
            e.box('dark',L/2,L,14.20,18.28,.037,role='recess')
            e.box('dark',L/2,L,17.54,18.30,.22,role='fascia')
            for s in (.31*L,.69*L):
                e.doorway(s,1.18,17.49)
            for s in (.135*L,L/2,.865*L):
                e.box('blue',s,1.57,15.38,17.54,.18,role='display')
        elif name in ('William_06','William_West'):
            # 216 and 218 are green on William only. The plaza gable is brick.
            # Carry the painted finish through the common seam.
            right=name=='William_06'
            e.box('paint',L/2+(.012 if right else -.012),L+.018,
                  14.84,min(e.z,e.Z)-.17,.028 if right else .033)
            shop(e,.20,L-.20,.5,'dark',0,18.48 if name=='William_06' else 18.63,
                 1.01,'ochre')
            e.windows(3 if name=='William_06' else 2,19.18,20.81,.87)
        elif name in ('Caroline_01','Caroline_02'):
            # HFFI 2014 photo looking west. Read right-to-left in increasing v.
            # Treat 914-918 as one frontage. The 3G rear coloring stays intact.
            # caroline917. Shared slate facade. Right-hand shop has a thin
            # canopy lip, left-hand shop a broad off-white sign panel.
            e.box('steel',L/2,L-.01,11.65,20.58,.026)
            e.box('sage',L/2,L-.03,11.69,15.45,.038)
            e.box('dark',L/2,2.78,11.80,15.36,.042,role='recess')
            shop(e,.24,L-.24,.5,'cream',0,15.32,1.6)
            if group=='F':
                e.box('cream',L/2,L-.02,15.54,16.43,.10,role='fascia')
            e.box('steel',L/2,L-.02,20.40,20.67,.20)
            # Project a single 2/3/2 schedule across both surveyed solids.
            for v in ([53.90,55.64,57.90,59.90] if group=='A' else [61.90,64.49,66.23]):
                s=(v-e.y)/e.t[1]
                assert .58<s<L-.58
                e.box('shade',s,1.15 if group=='A' and probe else 1.03,16.83,19.44,.054,role='window')
        elif name in ('Caroline_04','Caroline_05'):
            # caroline909. Blue Shark wraps the 2B seam. The southern half
            # has lighter closed middle bays. 902 starts within Caroline_05.
            split=.55*L if name=='Caroline_05' else L
            e.box('cornflower',split/2,split-.008,11.42,15.03,.024)
            end=split-.22 if name=='Caroline_05' else split-1.49
            shop(e,.22,end,.51,'cream',0,14.90,1.62)
            e.box('cream',split/2,split-.008,14.92,15.65,.15,role='fascia')
            for col in range(4):
                s=(col+.5)*split/4
                e.box('cream' if name=='Caroline_05' else 'shade',
                      s,1.09,15.79,17.51,.064,role='window')
                e.box('shade',s,1.09,18.14,19.90,.064,role='window')
            if name=='Caroline_04':
                e.box('cream',L-.76,1.03,11.61,14.84,.057,role='door')
                continue
            # caroline901. Picker's Supply has a separate stepped entrance,
            # deep central double door and glazing on the north side only.
            e.box('tan',(L+split)/2,L-split,11.50,20.52,.026)
            e.box('plum',(L+split)/2,L-split,15.07,17.26,.082,role='fascia')
            e.box('plum',(L+split)/2,L-split,15.16,15.36,.93,back=.08,drop=.23,role='canopy')
            e.box('blue',split+1.14,1.89,12.11,15.06,.098,role='display')
            e.box('umber',L-3.19,1.99,11.62,14.42,.039,role='recess')
            e.doorway(L-3.19,1.64,14.06)
            e.box('dark',L-.86,1.01,11.92,14.13,.064,role='door')
            for j in range(2):
                e.box('stone',L-.86,1.15,11.49,11.89+j*.15,.63-j*.29,role='stoop')
        elif name=='George_Low':
            # 900 Caroline, city photos p.28-31. George has display glazing.
            # Level parapet in front of the sloped source roof. The return
            # tucks into its back at the corner, clear of coincident faces.
            front=side=='-u'
            e.box('cream',L/2,L,11.49,18.42,.028)
            e.box('cream',L/2,L,18.36,20.14 if front else 20.13,
                  .038,back=-.32,role='parapet')
            e.box('cream',L/2+(.09 if front else 0),L+(.18 if front else 0),
                  19.94 if front else 19.95,20.18 if front else 20.17,
                  .175,back=-.33,role='eave')
            if side=='-u':
                shop(e,.16,L-.16,.50,'dark',0,14.97,1.07)
                e.windows(2,16.03,18.13,1.03)
            else:
                e.box('blue',L*.40,L*.78,12.26,14.89,.13,role='display')
                e.box('dark',L*.40,L*.8,14.97,15.31,.155)
            size=L if side=='-u' else .81*L
            e.box('dark',size/2,size,14.93,15.05,.82,role='canopy')
        elif name=='Caroline_03':
            # caroline911. The south shop's deep green sloping canopy shares
            # an upper wall with the adjacent arched window range.
            e.box('mist',L/2,L,16.81,21.61,.029)
            e.box('cream',L/4,L/2,15.03,15.36,.22,role='fascia')
            shop(e,.23,L/2-1.47,.51,'umber',0,15.04)
            e.box('cream',L/2-.83,1.15,11.59,15.04,.081,role='door')
            e.box('clay',.75*L,L/2,11.54,16.98,.028)
            for s in (.618*L,.883*L):
                e.box('blue',s,1.5,12.66,14.66,.071,role='display')
            e.doorway(.75*L,1.18,14.52)
            e.box('sage',.75*L,L/2,16.84,17.07,1.08,back=.03,drop=1.69,role='canopy')
            for i in range(4):
                s=(i+.5)*L/8
                e.arch('cream',s,1.83,18.85,20.16,.054)
                e.arch('cream',s,1.22,17.10,19.72,.062)
                e.arch('shade',s,1.02,17.21,19.59,.084)
            for i in range(2):
                e.box('shade',(i+2.5)*L/4,2.37,17.27,19.72,.06,role='window')
        else:
            pitch=L/num
            for i in range(num):
                g=shop(e,i*pitch+.23,(i+1)*pitch-.23,fraction,color,cover)
            if bays:
                h=min(e.z,e.Z)
                rows=2 if h-g>8.22 else 1
                lo=max(g+3.53,h-(5.18 if rows==2 else 2.73))
                for r in range(rows):
                    sill=lo+r*(h-.54-lo)/rows
                    e.windows(bays,sill,sill+min(1.71,(h-.54-lo)/rows-.31))

    # April 2026 city sheet p48 and 2018 R31. Two narrow attic
    # windows. Only the rear half of the lower face carries openings.
    front=Edge('William_West',(75,9),(75,17),'+u')
    rear=Edge('William_West',(75,17),(75,23),'+u')
    for gable in (front,rear):
        gable.band('redroof',.145,.20)
        gable.box('stone',gable.L/2,gable.L,15.75,16.91,.026)
    for face,s in [(front,front.L-1.64),(rear,1.68)]:
        face.box('stone',s,1.08,22.14,23.94,.056)
        face.box('shade',s,.9,22.26,23.83,.085,role='window')
    rear.box('stone',1.68,1.08,19.37,21.03,.056)
    rear.box('shade',1.68,.89,19.48,20.92,.085,role='window')
    rear.doorway(1.68,1.16,18.61)
    rear.box('pale',1.68,1.01,16.33,18.54,.079)
    rear.box('pale',4.79,.87,16.47,18.36,.073,role='window')
    # In R31 the chimney cap sits near ridge level, above the rear slope.
    rear.box('umber',3.38,.81,rear.ztop(3.78)-.26,rear.z-.09,-.17,back=-1.03)

    e=Edge('William_04',(47,21),(53,21),'+v')
    e.windows(3,21.76,22.93,.85)

    # 2018 R04. The original cross-building collision proxies stay owned
    # by 3G. Blank off the high pair with the same brick wall swatch.
    face=Edge('Alley_South_Gable',(50,45),(50,53),'+u')
    # Begin at the right jamb, end at the drain. The current terrace here
    # is approximately 14.42 m NAVD88, higher than the old 2B ground.
    face.box('clay',5.39,4.94,13.79,18.69,.158)
    face.box('shade',4.50,.52,14.74,15.65,.195,role='window')
    face.box('stone',5.15,.49,15.44,16.05,.222)
    face.box('umber',5.86,.58,14.75,15.69,.180)
    face.box('tan',6.74,.33,14.90,15.62,.193)
    for p,q in [((42,45),(46,45)),((46,45),(50,45))]:
        Edge('Alley_South_Gable',p,q,'-v').band('umber',.16,.125)

    # george204 and george208 read from Caroline (s=0, at photo right)
    # uphill. The pink range is one continuous 2B shell with a roof break
    # set back behind it. Fire escape is visual only at this stage.
    e=Edge('George_Low',(15,111),(47,111),'+v')
    e.band()
    e.box('blush',e.L/2,e.L,11.67,18.66,.027)
    e.solid('pale',[(.41,18.95),(6.72,18.95),(3.56,20.43)],-1.62,
            back=-2.02,role='gable')
    e.box('stone',.53,.73,18.58,20.63,-.29,back=-1.08,role='chimney')
    for s in (3.45,5.62,7.79,9.96):
        e.box('shade',s,.98,15.93 if s!=7.79 else 15.34,17.81,.073,
              role='window' if s!=7.79 else 'door')
    top=15.34
    a,b,c=.76,6.43,10.50
    base=grade(e.xy(a,.56))
    e.box('dark',(b+c)/2,c-b,top-.18,top,1.04,role='landing')
    for s in (b,8.55,c):
        e.box('dark',s,.082,grade(e.xy(s,.95))-.16,top+.93,1,back=.91,role='post')
    e.box('dark',(b+c)/2,c-b,top+.91,top+.98,1.04,back=.95,role='rail')
    n=18
    for i in range(n):
        s=a+(i+.5)*(b-a)/n
        z=base+(i+1)*(top-base)/n
        e.box('dark',s,(b-a)/n+.02,z-.09,z,1.03,role='tread')
        if i%3==0:
            e.box('dark',s,.047,z-.092,z+.88,1.017,back=.97,role='post')
    for dz,d in ((-.08,1.049),(.91,1.036)):
        e.solid('dark',[(a,base+dz),(b,top+dz),(b,top+dz+.08),(a,base+dz+.08)],
                d,back=d-.09,role='rail')
    for i in range(4):
        s=18.27+i*3.15
        e.box('shade',s,1.05,16.33,18.23,.06,role='window')
        e.box('cream',s,1.31,18.22,18.43,.14,role='lintel')
        foot=grade(e.xy(s,.08))
        e.box('cream',s,1.09,foot-.11 if i==0 else foot+.21,15.84,.064,
              role='door' if i==0 else 'window')
    s=e.L-1.86
    foot=grade(e.xy(s,.08))
    e.arch('cream',s,2.68,foot-.21,18.34,.091)
    e.arch('shade',s,2.29,foot-.14,18.14,.118)
    e.box('cream',s,2.34,16.78,16.97,.181,role='transom')
    e.box('dark',s,1.17,foot-.16,16.77,.151,role='door')
    model['thresholds'].append((e.name,*e.xy(s,.08),foot,16.77-foot))

    # The service court rhythms remain provisional.
    for name,p,q,side,num,z,Z in [
        ('Caroline_02',(47,68),(50,61),'+u',3,15.93,17.64),
        ('Caroline_03',(47,69),(47,84),'+u',4,17.42,18.97),
        ('Caroline_04_Rear',(36,85),(36,92),'+u',2,16.38,17.62),
        ('George_Court',(30,96),(47,96),'-v',0,0,0),
        ('George_Rear',(22,98),(47,98),'-v',6,18.73,20.13),
    ]:
        e=Edge(name,p,q,side)
        e.band('stone',.19,.145)
        e.windows(num,z,Z,.91)
