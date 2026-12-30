"""Block BR planting in local metres."""

from .planting import planting

group = planting("BR")
DATA = group.data
lawns, placements, geometry = group.lawns, group.placements, group.geometry
