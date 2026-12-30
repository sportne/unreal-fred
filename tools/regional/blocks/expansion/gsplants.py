"""Block GS planting in local metres."""

from .planting import planting

group = planting("GS")
DATA = group.data
lawns, placements, geometry = group.lawns, group.placements, group.geometry
