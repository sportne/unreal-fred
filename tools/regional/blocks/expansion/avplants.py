"""Block AV planting in local metres."""

from .planting import planting

group = planting("AV")
DATA = group.data
lawns, placements, geometry = group.lawns, group.placements, group.geometry
