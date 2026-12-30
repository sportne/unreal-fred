"""Block JF planting in local metres."""

from .planting import planting

group = planting("JF")
DATA = group.data
lawns, placements, geometry = group.lawns, group.placements, group.geometry
