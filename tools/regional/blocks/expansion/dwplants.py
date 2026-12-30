"""Block DW planting in local metres."""

from .planting import planting

group = planting("DW")
DATA = group.data
lawns, placements, geometry = group.lawns, group.placements, group.geometry
