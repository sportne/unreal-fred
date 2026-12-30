"""Block DE planting in local metres."""

from .planting import planting

group = planting("DE")
DATA = group.data
lawns, placements, geometry = group.lawns, group.placements, group.geometry
