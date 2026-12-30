"""Block AU planting in local metres."""

from .planting import planting

group = planting("AU")
DATA = group.data
lawns, placements, geometry = group.lawns, group.placements, group.geometry
