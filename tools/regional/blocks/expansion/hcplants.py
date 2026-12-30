"""Block HC planting in local metres."""

from .planting import planting

group = planting("HC")
DATA = group.data
lawns, placements, geometry = group.lawns, group.placements, group.geometry
