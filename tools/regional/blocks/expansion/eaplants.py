"""Block EA planting in local metres."""

from .planting import planting

group = planting("EA")
DATA = group.data
lawns, placements, geometry = group.lawns, group.placements, group.geometry
