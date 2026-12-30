"""Block FF planting in local metres."""

from .planting import planting

group = planting("FF")
DATA = group.data
lawns, placements, geometry = group.lawns, group.placements, group.geometry
