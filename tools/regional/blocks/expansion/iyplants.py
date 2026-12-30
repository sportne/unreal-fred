"""Block IY planting in local metres."""

from .planting import planting

group = planting("IY")
DATA = group.data
lawns, placements, geometry = group.lawns, group.placements, group.geometry
