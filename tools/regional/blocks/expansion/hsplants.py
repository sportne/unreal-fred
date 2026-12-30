"""Block HS planting in local metres."""

from .planting import planting

group = planting("HS")
DATA = group.data
lawns, placements, geometry = group.lawns, group.placements, group.geometry
