"""R20A matched lighting views in L_RegionalStream. Use FOV 78 at 16:9.

Poses frozen from r15/views.py (MS01–06) and r19/views.py (WALLS).
Each row gives the capture ID, title, BugItGo pose, clock and weather.
"""

_CAROLINE = "-268.33 916.79 328.47 0 64.032 0"
_ALLEY = "1225.37 4015.98 283.75 6 153.59 0"
_LEE703 = "-39819 65901 752 3.2 17.9 0"

VIEWS = [
    ("MS01", "Caroline storefronts", _CAROLINE, "noon", "clear"),
    ("MS02", "Market alley", _ALLEY, "noon", "clear"),
    ("MS03", "Old Town Hall across the square", "-2710.11 5983.72 514.27 6 154.772 0", "noon", "clear"),
    ("MS04", "Shaded entrance beside the stairs", "-5867.44 5617 754.81 2 157.703 0", "noon", "clear"),
    ("MS05", "Stair landing and brick courtyard", "-7200.14 5947.94 966 -6 -4.161 0", "noon", "clear"),
    ("MS06", "Visitor Center crossing", "-8049.84 4695.74 811.68 -4 -26.565 0", "noon", "clear"),
    ("LaneCloud", "Market alley under cloud", _ALLEY, "noon", "overcast"),
    ("LaneDusk", "Market alley at dusk", _ALLEY, "dusk", "clear"),
    ("LaneNight", "Market alley at night", _ALLEY, "night", "clear"),
    ("CarolineNight", "Caroline storefronts at night", _CAROLINE, "night", "clear"),
    ("Lee711", "Lee Street porch row", "-42507 63512 743 6.71 -35.68 0", "noon", "clear"),
    ("Lee719", "Sunlit siding at 719 Lee", "-43893 58898 544 3.2 8.2 0", "noon", "clear"),
    ("Buff", "Buff porch ceiling and doorway", "-40441 65127 723 3.2 9.2 0", "noon", "clear"),
    ("Lee703", "Shaded entry at 703 Lee", _LEE703, "noon", "clear"),
    ("Lee703Dusk", "703 Lee at dusk", _LEE703, "dusk", "clear"),
]
