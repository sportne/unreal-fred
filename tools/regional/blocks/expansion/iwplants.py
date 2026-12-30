"""Block IW planting in local metres."""

from .planting import planting

group = planting("IW")
DATA = group.data
lawns, placements, geometry = group.lawns, group.placements, group.geometry
