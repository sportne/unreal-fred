"""Block DK planting in local metres."""

from .planting import planting

group = planting("DK")
DATA = group.data
lawns, placements, geometry = group.lawns, group.placements, group.geometry
