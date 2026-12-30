"""Block HP planting in local metres."""

from .planting import planting

group = planting("HP")
DATA = group.data
lawns, placements, geometry = group.lawns, group.placements, group.geometry
