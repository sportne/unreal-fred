"""Block GF planting in local metres."""

from .planting import planting

group = planting("GF")
DATA = group.data
lawns, placements, geometry = group.lawns, group.placements, group.geometry
