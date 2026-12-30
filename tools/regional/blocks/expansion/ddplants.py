"""Block DD planting in local metres."""

from .planting import planting

group = planting("DD")
DATA = group.data
lawns, placements, geometry = group.lawns, group.placements, group.geometry
