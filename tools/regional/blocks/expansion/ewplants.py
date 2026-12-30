"""Block EW planting in local metres."""

from .planting import planting

group = planting("EW")
DATA = group.data
lawns, placements, geometry = group.lawns, group.placements, group.geometry
