"""HV preview within the Carter streaming range."""

from .hvfronts import local_group

group = local_group(2322278, 2322287)
HIDE = ()
BLOCKS = {"HV": group.ids}
sources, placements, geometry = group.sources, group.placements, group.geometry
