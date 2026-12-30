"""Block HX planting in local metres."""

from .planting import planting

group = planting("HX")
DATA = group.data
lawns, placements, geometry = group.lawns, group.placements, group.geometry
