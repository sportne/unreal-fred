"""Block ES planting in local metres."""

from .planting import planting

group = planting("ES")
DATA = group.data
lawns, placements, geometry = group.lawns, group.placements, group.geometry
