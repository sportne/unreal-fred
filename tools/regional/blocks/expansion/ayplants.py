"""Block AY planting in local metres."""

from .planting import planting

group = planting("AY")
DATA = group.data
lawns, placements, geometry = group.lawns, group.placements, group.geometry
