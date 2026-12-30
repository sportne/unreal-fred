"""Block CZ planting in local metres."""

from .planting import planting

group = planting("CZ")
DATA = group.data
lawns, placements, geometry = group.lawns, group.placements, group.geometry
