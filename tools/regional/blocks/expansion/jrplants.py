"""Block JR planting in local metres."""

from .planting import planting

group = planting("JR")
DATA = group.data
lawns, placements, geometry = group.lawns, group.placements, group.geometry
