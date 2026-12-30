"""Block BK planting in local metres."""

from .planting import planting

group = planting("BK")
DATA = group.data
lawns, placements, geometry = group.lawns, group.placements, group.geometry
