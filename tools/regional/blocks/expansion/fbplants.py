"""Block FB planting in local metres."""

from .planting import planting

group = planting("FB")
DATA = group.data
lawns, placements, geometry = group.lawns, group.placements, group.geometry
