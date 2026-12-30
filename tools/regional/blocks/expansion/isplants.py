"""Block IS planting in local metres."""

from .planting import planting

group = planting("IS")
DATA = group.data
lawns, placements, geometry = group.lawns, group.placements, group.geometry
