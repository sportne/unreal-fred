"""Block HD planting in local metres."""

from .planting import planting

group = planting("HD")
DATA = group.data
lawns, placements, geometry = group.lawns, group.placements, group.geometry
