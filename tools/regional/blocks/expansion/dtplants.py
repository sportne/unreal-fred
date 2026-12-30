"""Block DT planting in local metres."""

from .planting import planting

group = planting("DT")
DATA = group.data
lawns, placements, geometry = group.lawns, group.placements, group.geometry
