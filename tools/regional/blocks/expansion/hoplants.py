"""Block HO planting in local metres."""

from .planting import planting

group = planting("HO")
DATA = group.data
lawns, placements, geometry = group.lawns, group.placements, group.geometry
