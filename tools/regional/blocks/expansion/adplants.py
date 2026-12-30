"""Block AD planting in local metres."""

from .planting import planting

group = planting("AD")
DATA = group.data
lawns, placements, geometry = group.lawns, group.placements, group.geometry
