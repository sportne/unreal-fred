"""Block IT planting in local metres."""

from .planting import planting

group = planting("IT")
DATA = group.data
lawns, placements, geometry = group.lawns, group.placements, group.geometry
