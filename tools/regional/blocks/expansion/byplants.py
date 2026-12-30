"""Block BY planting in local metres."""

from .planting import planting

group = planting("BY")
DATA = group.data
lawns, placements, geometry = group.lawns, group.placements, group.geometry
