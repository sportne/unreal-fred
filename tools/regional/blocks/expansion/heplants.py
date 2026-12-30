"""Block HE planting in local metres."""

from .planting import planting

group = planting("HE")
DATA = group.data
lawns, placements, geometry = group.lawns, group.placements, group.geometry
