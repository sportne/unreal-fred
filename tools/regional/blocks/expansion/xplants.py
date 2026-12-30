"""Block X planting in local metres."""

from .planting import planting

group = planting("X")
DATA = group.data
lawns, placements, geometry = group.lawns, group.placements, group.geometry
