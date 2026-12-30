"""Block DA planting in local metres."""

from .planting import planting

group = planting("DA")
DATA = group.data
lawns, placements, geometry = group.lawns, group.placements, group.geometry
