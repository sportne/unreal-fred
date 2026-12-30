"""HV preview within the Chatham streaming range."""

from .hvfronts import local_group

group = local_group(2317827, 2324641)
HIDE = ()
BLOCKS = {"HV": group.ids}
sources, placements, geometry = group.sources, group.placements, group.geometry
