"""Block FU planting in local metres."""

from .planting import planting

group = planting("FU")
DATA = group.data
lawns, placements, geometry = group.lawns, group.placements, group.geometry
