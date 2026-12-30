"""Block CG planting in local metres."""

from .planting import planting

group = planting("CG")
DATA = group.data
lawns, placements, geometry = group.lawns, group.placements, group.geometry
