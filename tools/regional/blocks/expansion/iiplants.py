"""Block II planting in local metres."""

from .planting import planting

group = planting("II")
DATA = group.data
lawns, placements, geometry = group.lawns, group.placements, group.geometry
