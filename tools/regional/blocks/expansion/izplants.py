"""Block IZ planting in local metres."""

from .planting import planting

group = planting("IZ")
DATA = group.data
lawns, placements, geometry = group.lawns, group.placements, group.geometry
