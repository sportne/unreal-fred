"""Block AA planting in local metres."""

from .planting import planting

group = planting("AA")
DATA = group.data
lawns, placements, geometry = group.lawns, group.placements, group.geometry
