"""Block GM planting in local metres."""

from .planting import planting

group = planting("GM")
DATA = group.data
lawns, placements, geometry = group.lawns, group.placements, group.geometry
