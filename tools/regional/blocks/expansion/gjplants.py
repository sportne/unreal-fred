"""Block GJ planting in local metres."""

from .planting import planting

group = planting("GJ")
DATA = group.data
lawns, placements, geometry = group.lawns, group.placements, group.geometry
