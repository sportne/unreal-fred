"""Block ID planting in local metres."""

from .planting import planting

group = planting("ID")
DATA = group.data
lawns, placements, geometry = group.lawns, group.placements, group.geometry
