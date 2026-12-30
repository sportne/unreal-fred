"""Block GW planting in local metres."""

from .planting import planting

group = planting("GW")
DATA = group.data
lawns, placements, geometry = group.lawns, group.placements, group.geometry
