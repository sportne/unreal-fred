"""Block HQ planting in local metres."""

from .planting import planting

group = planting("HQ")
DATA = group.data
lawns, placements, geometry = group.lawns, group.placements, group.geometry
