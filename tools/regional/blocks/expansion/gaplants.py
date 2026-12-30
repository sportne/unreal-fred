"""Block GA planting in local metres."""

from .planting import planting

group = planting("GA")
DATA = group.data
lawns, placements, geometry = group.lawns, group.placements, group.geometry
