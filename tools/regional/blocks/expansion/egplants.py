"""Block EG planting in local metres."""

from .planting import planting

group = planting("EG")
DATA = group.data
lawns, placements, geometry = group.lawns, group.placements, group.geometry
