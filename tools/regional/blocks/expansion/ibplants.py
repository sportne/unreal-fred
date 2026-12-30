"""Block IB planting in local metres."""

from .planting import planting

group = planting("IB")
DATA = group.data
lawns, placements, geometry = group.lawns, group.placements, group.geometry
