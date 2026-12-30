"""Block FL planting in local metres."""

from .planting import planting

group = planting("FL")
DATA = group.data
lawns, placements, geometry = group.lawns, group.placements, group.geometry
