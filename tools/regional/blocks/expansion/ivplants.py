"""Block IV planting in local metres."""

from .planting import planting

group = planting("IV")
DATA = group.data
lawns, placements, geometry = group.lawns, group.placements, group.geometry
