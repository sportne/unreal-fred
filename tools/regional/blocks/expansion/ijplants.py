"""Block IJ planting in local metres."""

from .planting import planting

group = planting("IJ")
DATA = group.data
lawns, placements, geometry = group.lawns, group.placements, group.geometry
