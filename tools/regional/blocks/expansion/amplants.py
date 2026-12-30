"""Block AM planting in local metres."""

from .planting import planting

group = planting("AM")
DATA = group.data
lawns, placements, geometry = group.lawns, group.placements, group.geometry
