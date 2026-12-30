"""Block DC planting in local metres."""

from .planting import planting

group = planting("DC")
DATA = group.data
lawns, placements, geometry = group.lawns, group.placements, group.geometry
