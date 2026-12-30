"""Block IQ planting in local metres."""

from .planting import planting

group = planting("IQ")
DATA = group.data
lawns, placements, geometry = group.lawns, group.placements, group.geometry
