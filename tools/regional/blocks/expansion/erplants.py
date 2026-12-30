"""Block ER planting in local metres."""

from .planting import planting

group = planting("ER")
DATA = group.data
lawns, placements, geometry = group.lawns, group.placements, group.geometry
