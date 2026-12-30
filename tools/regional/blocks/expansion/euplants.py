"""Block EU planting in local metres."""

from .planting import planting

group = planting("EU")
DATA = group.data
lawns, placements, geometry = group.lawns, group.placements, group.geometry
