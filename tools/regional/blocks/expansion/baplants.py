"""Block BA planting in local metres."""

from .planting import planting

group = planting("BA")
DATA = group.data
lawns, placements, geometry = group.lawns, group.placements, group.geometry
