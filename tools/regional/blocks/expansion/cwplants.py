"""Block CW planting in local metres."""

from .planting import planting

group = planting("CW")
DATA = group.data
lawns, placements, geometry = group.lawns, group.placements, group.geometry
