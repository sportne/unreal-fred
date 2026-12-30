"""Block EX planting in local metres."""

from .planting import planting

group = planting("EX")
DATA = group.data
lawns, placements, geometry = group.lawns, group.placements, group.geometry
