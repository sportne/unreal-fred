"""Block IN planting in local metres."""

from .planting import planting

group = planting("IN")
DATA = group.data
lawns, placements, geometry = group.lawns, group.placements, group.geometry
