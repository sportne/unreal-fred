"""Block BG planting in local metres."""

from .planting import planting

group = planting("BG")
DATA = group.data
lawns, placements, geometry = group.lawns, group.placements, group.geometry
