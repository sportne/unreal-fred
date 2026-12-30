"""Block CL planting in local metres."""

from .planting import planting

group = planting("CL")
DATA = group.data
lawns, placements, geometry = group.lawns, group.placements, group.geometry
