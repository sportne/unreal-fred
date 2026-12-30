"""Block DX planting in local metres."""

from .planting import planting

group = planting("DX")
DATA = group.data
lawns, placements, geometry = group.lawns, group.placements, group.geometry
