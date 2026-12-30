"""Block FJ planting in local metres."""

from .planting import planting

group = planting("FJ")
DATA = group.data
lawns, placements, geometry = group.lawns, group.placements, group.geometry
