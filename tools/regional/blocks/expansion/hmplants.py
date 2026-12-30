"""Block HM planting in local metres."""

from .planting import planting

group = planting("HM")
DATA = group.data
lawns, placements, geometry = group.lawns, group.placements, group.geometry
