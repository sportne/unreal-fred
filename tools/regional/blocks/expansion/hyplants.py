"""Block HY planting in local metres."""

from .planting import planting

group = planting("HY")
DATA = group.data
lawns, placements, geometry = group.lawns, group.placements, group.geometry
