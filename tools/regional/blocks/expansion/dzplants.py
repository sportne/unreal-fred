"""Block DZ planting in local metres."""

from .planting import planting

group = planting("DZ")
DATA = group.data
lawns, placements, geometry = group.lawns, group.placements, group.geometry
