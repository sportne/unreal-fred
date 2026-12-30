"""Block DG planting in local metres."""

from .planting import planting

group = planting("DG")
DATA = group.data
lawns, placements, geometry = group.lawns, group.placements, group.geometry
