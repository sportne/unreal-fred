"""Block IU planting in local metres."""

from .planting import planting

group = planting("IU")
DATA = group.data
lawns, placements, geometry = group.lawns, group.placements, group.geometry
