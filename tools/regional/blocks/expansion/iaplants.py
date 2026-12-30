"""Block IA planting in local metres."""

from .planting import planting

group = planting("IA")
DATA = group.data
lawns, placements, geometry = group.lawns, group.placements, group.geometry
