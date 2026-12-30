"""Block EY planting in local metres."""

from .planting import planting

group = planting("EY")
DATA = group.data
lawns, placements, geometry = group.lawns, group.placements, group.geometry
