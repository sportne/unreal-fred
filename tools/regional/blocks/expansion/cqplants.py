"""Block CQ planting in local metres."""

from .planting import planting

group = planting("CQ")
DATA = group.data
lawns, placements, geometry = group.lawns, group.placements, group.geometry
