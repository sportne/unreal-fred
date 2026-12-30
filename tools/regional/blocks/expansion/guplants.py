"""Block GU planting in local metres."""

from .planting import planting

group = planting("GU")
DATA = group.data
lawns, placements, geometry = group.lawns, group.placements, group.geometry
