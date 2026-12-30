"""Block CE planting in local metres."""

from .planting import planting

group = planting("CE")
DATA = group.data
lawns, placements, geometry = group.lawns, group.placements, group.geometry
