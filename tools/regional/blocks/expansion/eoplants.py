"""Hunter marker plot. Estimated rows with no inscriptions."""

from .bqplants import BurialGround
from .planting import planting

base = planting("EO")
DATA = base.data
group = BurialGround(base.public, DATA, base.exclusions)
lawns, placements, geometry = group.lawns, group.placements, group.geometry
