"""Block CM planting in local metres."""

from .planting import planting

group = planting("CM")
DATA = group.data
lawns, placements, geometry = group.lawns, group.placements, group.geometry
