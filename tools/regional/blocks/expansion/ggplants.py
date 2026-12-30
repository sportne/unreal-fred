"""Block GG planting in local metres."""

from .planting import planting

group = planting("GG")
DATA = group.data
lawns, placements, geometry = group.lawns, group.placements, group.geometry
