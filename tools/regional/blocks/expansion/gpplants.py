"""Block GP planting in local metres."""

from .planting import planting

group = planting("GP")
DATA = group.data
lawns, placements, geometry = group.lawns, group.placements, group.geometry
