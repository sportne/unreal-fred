"""Block EF planting in local metres."""

from .planting import planting

group = planting("EF")
DATA = group.data
lawns, placements, geometry = group.lawns, group.placements, group.geometry
