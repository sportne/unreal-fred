"""Block CP planting in local metres."""

from .planting import planting

group = planting("CP")
DATA = group.data
lawns, placements, geometry = group.lawns, group.placements, group.geometry
