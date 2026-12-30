"""Block HI planting in local metres."""

from .planting import planting

group = planting("HI")
DATA = group.data
lawns, placements, geometry = group.lawns, group.placements, group.geometry
