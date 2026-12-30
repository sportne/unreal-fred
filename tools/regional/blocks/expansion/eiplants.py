"""Block EI planting in local metres."""

from .planting import planting

group = planting("EI")
DATA = group.data
lawns, placements, geometry = group.lawns, group.placements, group.geometry
