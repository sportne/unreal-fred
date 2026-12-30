"""Block JD planting in local metres."""

from .planting import planting

group = planting("JD")
DATA = group.data
lawns, placements, geometry = group.lawns, group.placements, group.geometry
