"""Matched R19 completion views before and after in one isolated study."""
import math
import sys
from trial import CITY, OUT, launch
import views


def angles(d):
    # Street-level view aimed at the blinds of 719 Lee. Distances in cm.
    x, y = -43696 + .471*d, 58961 + .882*d
    yaw = math.degrees(math.atan2(58884-y, -43550-x))
    return f'{x:.2f} {y:.2f} 553 2.4 {yaw:.3f} 0'


def cameras():
    return views.SQUARE | views.WALLS | views.PAINT | views.SAMPLES | dict(
        GeorgePanels='2835 11261 392 -41 147 0',
        GeorgeAsphalt='2898 11386 388 -36 89 0',
        SlabClose='-268.33 916.79 328.47 -47 72 0',
        WestJoin='-130220 -62440 688 -26 99 0',
        EastJoin='-116325 -54030 698 -22 132 0',
        TowpathBank='-125410 -59980 679 -19 102 0',
        Lafayette=views.GROUND['Lafayette'],
        CanalLow=views.GROUND['Canal'],
        LaneCloud=views.SQUARE['MS02'],
        GeorgeCloud='2835 11261 392 -41 147 0',
        WestCloud='-130220 -62440 688 -26 99 0',
        Near=angles(-180), Center=angles(0), Far=angles(180))


def arc(tag):
    # Short local camera track. Movement is sampled at 5.5 cm per frame.
    folder = OUT/tag
    folder.mkdir()
    events = ['22:FOV 78','25:Ghost','50:BugItGo '+angles(-220),'52:Fred.Dev noon','53:Fred.Dev clear']
    for index in range(81):
        tick = 240+index
        events.extend([f'{tick}:BugItGo {angles(-220+5.5*index)}',
                       f'{tick}:shot -nosuffix filename={(folder / ("%03d.png"%index)).as_posix()}'])
    events.extend(['325:BugItGo -131438 -63236 695 -24 122 0',
                   f'465:shot -nosuffix filename={(folder/"WestEnd.png").as_posix()}','470:quit'])
    cmd = [*views.views.playtest.CITY_COMMANDS,'t.IdleWhenNotForeground 0','r.MotionBlurQuality 0',
           'r.VSync 0','csvprofile START','csvprofile FRAMES=480']
    flags = [CITY,'-game','-RenderOffscreen','-windowed','-ResX=1280','-ResY=720',
             '-ForceRes','-NoScreenMessages','-NoVSync','-d3d11','-UseFixedTimeStep','-fps=30',
             '-ExitAfterCsvProfiling','-ExecCmds='+','.join(cmd),'-csvExecCmds='+','.join(events)]
    assert sum(map(len,flags))<15500
    log = launch(tag,flags)
    assert 'Default Material will be used in game' not in log
    assert len(list(folder.glob('*.png')))==82


if __name__ == '__main__':
    import argparse
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('label')
    parser.add_argument('series', choices=['views','arc'], nargs='?', default='views')
    options = parser.parse_args()
    if not options.label.isascii() or not options.label.isalnum():
        parser.error('Choose an alphanumeric capture folder name')
    if options.series == 'arc':
        arc(options.label)
    else:
        views.shoot(options.label, cameras())
