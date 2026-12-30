"""Block EV planting in local metres."""

from .planting import planting

group = planting("EV")
DATA = group.data
lawns, placements, geometry = group.lawns, group.placements, group.geometry
