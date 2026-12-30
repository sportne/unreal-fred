"""Block IK planting in local metres."""

from .planting import planting

group = planting("IK")
DATA = group.data
lawns, placements, geometry = group.lawns, group.placements, group.geometry
