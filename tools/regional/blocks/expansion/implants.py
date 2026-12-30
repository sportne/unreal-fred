"""Block IM planting in local metres."""

from .planting import planting

group = planting("IM")
DATA = group.data
lawns, placements, geometry = group.lawns, group.placements, group.geometry
