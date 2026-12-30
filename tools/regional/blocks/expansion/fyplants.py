"""Block FY planting in local metres."""

from .planting import planting

group = planting("FY")
DATA = group.data
lawns, placements, geometry = group.lawns, group.placements, group.geometry
