"""Block HN planting in local metres."""

from .planting import planting

group = planting("HN")
DATA = group.data
lawns, placements, geometry = group.lawns, group.placements, group.geometry
