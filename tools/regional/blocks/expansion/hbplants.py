"""Block HB planting in local metres."""

from .planting import planting

group = planting("HB")
DATA = group.data
lawns, placements, geometry = group.lawns, group.placements, group.geometry
