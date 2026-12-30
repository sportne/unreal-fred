"""Block GQ planting in local metres."""

from .planting import planting

group = planting("GQ")
DATA = group.data
lawns, placements, geometry = group.lawns, group.placements, group.geometry
