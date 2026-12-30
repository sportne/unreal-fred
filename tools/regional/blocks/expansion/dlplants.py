"""Block DL planting in local metres."""

from .planting import planting

group = planting("DL")
DATA = group.data
lawns, placements, geometry = group.lawns, group.placements, group.geometry
