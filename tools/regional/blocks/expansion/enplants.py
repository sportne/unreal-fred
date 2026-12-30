"""Block EN planting in local metres."""

from .planting import planting

group = planting("EN")
DATA = group.data
lawns, placements, geometry = group.lawns, group.placements, group.geometry
