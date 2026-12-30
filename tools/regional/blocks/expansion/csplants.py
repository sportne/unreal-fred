"""Block CS planting in local metres."""

from .planting import planting

group = planting("CS")
DATA = group.data
lawns, placements, geometry = group.lawns, group.placements, group.geometry
