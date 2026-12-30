"""Block GX planting in local metres."""

from .planting import planting

group = planting("GX")
DATA = group.data
lawns, placements, geometry = group.lawns, group.placements, group.geometry
