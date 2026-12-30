"""Block BT planting in local metres."""

from .planting import planting

group = planting("BT")
DATA = group.data
lawns, placements, geometry = group.lawns, group.placements, group.geometry
