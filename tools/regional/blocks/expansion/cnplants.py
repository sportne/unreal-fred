"""Block CN planting in local metres."""

from .planting import planting

group = planting("CN")
DATA = group.data
lawns, placements, geometry = group.lawns, group.placements, group.geometry
