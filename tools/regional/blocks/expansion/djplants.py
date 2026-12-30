"""Block DJ planting in local metres."""

from .planting import planting

group = planting("DJ")
DATA = group.data
lawns, placements, geometry = group.lawns, group.placements, group.geometry
