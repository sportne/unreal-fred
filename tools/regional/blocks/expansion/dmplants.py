"""Block DM planting in local metres."""

from .planting import planting

group = planting("DM")
DATA = group.data
lawns, placements, geometry = group.lawns, group.placements, group.geometry
