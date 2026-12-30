"""Block HA planting in local metres."""

from .planting import planting

group = planting("HA")
DATA = group.data
lawns, placements, geometry = group.lawns, group.placements, group.geometry
