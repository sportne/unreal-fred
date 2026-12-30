"""Block IC planting in local metres."""

from .planting import planting

group = planting("IC")
DATA = group.data
lawns, placements, geometry = group.lawns, group.placements, group.geometry
