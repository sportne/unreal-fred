"""Block CR planting in local metres."""

from .planting import planting

group = planting("CR")
DATA = group.data
lawns, placements, geometry = group.lawns, group.placements, group.geometry
