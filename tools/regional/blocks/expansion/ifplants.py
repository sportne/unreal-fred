"""Block IF planting in local metres."""

from .planting import planting

group = planting("IF")
DATA = group.data
lawns, placements, geometry = group.lawns, group.placements, group.geometry
