"""Block CV planting in local metres."""

from .planting import planting

group = planting("CV")
DATA = group.data
lawns, placements, geometry = group.lawns, group.placements, group.geometry
