"""Block BO planting in local metres."""

from .planting import planting

group = planting("BO")
DATA = group.data
lawns, placements, geometry = group.lawns, group.placements, group.geometry
