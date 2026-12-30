"""Block BZ planting in local metres."""

from .planting import planting

group = planting("BZ")
DATA = group.data
lawns, placements, geometry = group.lawns, group.placements, group.geometry
