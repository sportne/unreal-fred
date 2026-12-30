"""Block CH planting in local metres."""

from .planting import planting

group = planting("CH")
DATA = group.data
lawns, placements, geometry = group.lawns, group.placements, group.geometry
