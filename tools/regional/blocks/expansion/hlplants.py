"""Block HL planting in local metres."""

from .planting import planting

group = planting("HL")
DATA = group.data
lawns, placements, geometry = group.lawns, group.placements, group.geometry
