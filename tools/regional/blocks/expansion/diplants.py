"""Block DI planting in local metres."""

from .planting import planting

group = planting("DI")
DATA = group.data
lawns, placements, geometry = group.lawns, group.placements, group.geometry
