"""Block BW planting in local metres."""

from .planting import planting

group = planting("BW")
DATA = group.data
lawns, placements, geometry = group.lawns, group.placements, group.geometry
