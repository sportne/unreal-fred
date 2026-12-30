"""Block AW planting in local metres."""

from .planting import planting

group = planting("AW")
DATA = group.data
lawns, placements, geometry = group.lawns, group.placements, group.geometry
