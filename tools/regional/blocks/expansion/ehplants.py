"""Block EH planting in local metres."""

from .planting import planting

group = planting("EH")
DATA = group.data
lawns, placements, geometry = group.lawns, group.placements, group.geometry
