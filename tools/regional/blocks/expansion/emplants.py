"""Block EM planting in local metres."""

from .planting import planting

group = planting("EM")
DATA = group.data
lawns, placements, geometry = group.lawns, group.placements, group.geometry
