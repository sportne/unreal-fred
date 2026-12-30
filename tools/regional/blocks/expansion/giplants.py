"""Block GI planting in local metres."""

from .planting import planting

group = planting("GI")
DATA = group.data
lawns, placements, geometry = group.lawns, group.placements, group.geometry
