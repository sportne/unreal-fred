"""Block HR planting in local metres."""

from .planting import planting

group = planting("HR")
DATA = group.data
lawns, placements, geometry = group.lawns, group.placements, group.geometry
