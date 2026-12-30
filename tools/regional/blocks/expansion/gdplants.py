"""Block GD planting in local metres."""

from .planting import planting

group = planting("GD")
DATA = group.data
lawns, placements, geometry = group.lawns, group.placements, group.geometry
