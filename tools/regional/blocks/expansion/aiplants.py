"""Block AI planting in local metres."""

from .planting import planting

group = planting("AI")
DATA = group.data
lawns, placements, geometry = group.lawns, group.placements, group.geometry
