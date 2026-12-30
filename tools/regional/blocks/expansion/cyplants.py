"""Block CY planting in local metres."""

from .planting import planting

group = planting("CY")
DATA = group.data
lawns, placements, geometry = group.lawns, group.placements, group.geometry
