"""Block GZ planting in local metres."""

from .planting import planting

group = planting("GZ")
DATA = group.data
lawns, placements, geometry = group.lawns, group.placements, group.geometry
