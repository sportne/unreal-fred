"""Block JK planting in local metres."""

from .planting import planting

group = planting("JK")
DATA = group.data
lawns, placements, geometry = group.lawns, group.placements, group.geometry
