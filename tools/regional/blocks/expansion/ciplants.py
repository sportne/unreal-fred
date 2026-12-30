"""Block CI planting in local metres."""

from .planting import planting

group = planting("CI")
DATA = group.data
lawns, placements, geometry = group.lawns, group.placements, group.geometry
