"""Block BD planting in local metres."""

from .planting import planting

group = planting("BD")
DATA = group.data
lawns, placements, geometry = group.lawns, group.placements, group.geometry
