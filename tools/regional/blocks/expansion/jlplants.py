"""Block JL planting in local metres."""

from .planting import planting

group = planting("JL")
DATA = group.data
lawns, placements, geometry = group.lawns, group.placements, group.geometry
