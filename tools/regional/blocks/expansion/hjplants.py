"""Block HJ planting in local metres."""

from .planting import planting

group = planting("HJ")
DATA = group.data
lawns, placements, geometry = group.lawns, group.placements, group.geometry
