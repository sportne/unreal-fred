"""Block FG planting in local metres."""

from .planting import planting

group = planting("FG")
DATA = group.data
lawns, placements, geometry = group.lawns, group.placements, group.geometry
