"""Block AG planting in local metres."""

from .planting import planting

group = planting("AG")
DATA = group.data
lawns, placements, geometry = group.lawns, group.placements, group.geometry
