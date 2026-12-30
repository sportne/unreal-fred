"""Block S planting in local metres."""

from .planting import planting

group = planting("S")
DATA = group.data
lawns, placements, geometry = group.lawns, group.placements, group.geometry
