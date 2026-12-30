"""Block W planting in local metres."""

from .planting import planting

group = planting("W")
DATA = group.data
lawns, placements, geometry = group.lawns, group.placements, group.geometry
