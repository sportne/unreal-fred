"""Block EP planting in local metres."""

from .planting import planting

group = planting("EP")
DATA = group.data
lawns, placements, geometry = group.lawns, group.placements, group.geometry
