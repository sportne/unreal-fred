"""Block GL planting in local metres."""

from .planting import planting

group = planting("GL")
DATA = group.data
lawns, placements, geometry = group.lawns, group.placements, group.geometry
