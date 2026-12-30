"""Block EQ planting in local metres."""

from .planting import planting

group = planting("EQ")
DATA = group.data
lawns, placements, geometry = group.lawns, group.placements, group.geometry
