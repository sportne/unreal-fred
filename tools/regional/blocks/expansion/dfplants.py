"""Block DF planting in local metres."""

from .planting import planting

group = planting("DF")
DATA = group.data
lawns, placements, geometry = group.lawns, group.placements, group.geometry
