"""Block AZ planting in local metres."""

from .planting import planting

group = planting("AZ")
DATA = group.data
lawns, placements, geometry = group.lawns, group.placements, group.geometry
