"""Block CT planting in local metres."""

from .planting import planting

group = planting("CT")
DATA = group.data
lawns, placements, geometry = group.lawns, group.placements, group.geometry
