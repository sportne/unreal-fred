"""Block CF planting in local metres."""

from .planting import planting

group = planting("CF")
DATA = group.data
lawns, placements, geometry = group.lawns, group.placements, group.geometry
