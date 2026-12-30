"""Block AB planting in local metres."""

from .planting import planting

group = planting("AB")
DATA = group.data
lawns, placements, geometry = group.lawns, group.placements, group.geometry
