"""Block AK planting in local metres."""

from .planting import planting

group = planting("AK")
DATA = group.data
lawns, placements, geometry = group.lawns, group.placements, group.geometry
