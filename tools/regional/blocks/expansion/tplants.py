"""Block T planting in local metres."""

from .planting import planting

group = planting("T")
DATA = group.data
lawns, placements, geometry = group.lawns, group.placements, group.geometry
