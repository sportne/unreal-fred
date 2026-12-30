"""Block FQ planting in local metres."""

from .planting import planting

group = planting("FQ")
DATA = group.data
lawns, placements, geometry = group.lawns, group.placements, group.geometry
