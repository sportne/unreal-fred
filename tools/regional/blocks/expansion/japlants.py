"""Block JA planting in local metres."""

from .planting import planting

group = planting("JA")
DATA = group.data
lawns, placements, geometry = group.lawns, group.placements, group.geometry
