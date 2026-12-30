"""Block IH planting in local metres."""

from .planting import planting

group = planting("IH")
DATA = group.data
lawns, placements, geometry = group.lawns, group.placements, group.geometry
