"""Block DH planting in local metres."""

from .planting import planting

group = planting("DH")
DATA = group.data
lawns, placements, geometry = group.lawns, group.placements, group.geometry
