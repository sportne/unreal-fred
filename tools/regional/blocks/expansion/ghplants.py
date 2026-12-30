"""Block GH planting in local metres."""

from .planting import planting

group = planting("GH")
DATA = group.data
lawns, placements, geometry = group.lawns, group.placements, group.geometry
