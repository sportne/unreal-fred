"""Block GR planting in local metres."""

from .planting import planting

group = planting("GR")
DATA = group.data
lawns, placements, geometry = group.lawns, group.placements, group.geometry
