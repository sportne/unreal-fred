"""Block FR planting in local metres."""

from .planting import planting

group = planting("FR")
DATA = group.data
lawns, placements, geometry = group.lawns, group.placements, group.geometry
