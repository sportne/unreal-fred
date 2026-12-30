"""Block GN planting in local metres."""

from .planting import planting

group = planting("GN")
DATA = group.data
lawns, placements, geometry = group.lawns, group.placements, group.geometry
