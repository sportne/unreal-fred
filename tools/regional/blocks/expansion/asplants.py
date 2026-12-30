"""Block AS planting in local metres."""

from .planting import planting

group = planting("AS")
DATA = group.data
lawns, placements, geometry = group.lawns, group.placements, group.geometry
