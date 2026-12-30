"""Block IX planting in local metres."""

from .planting import planting

group = planting("IX")
DATA = group.data
lawns, placements, geometry = group.lawns, group.placements, group.geometry
