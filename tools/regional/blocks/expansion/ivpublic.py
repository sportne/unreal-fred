"""Public surfaces and furnishings for block IV."""

from .public import GRAVEL
from .street_group import block

site = block("IV")
globals().update(site)


def geometry():
    """Use the darker, rougher stone finish for Summit's gravel work yards."""
    meshes = site["geometry"]()
    yard = "/Game/Blocks04/SM_YD_IV_Service"
    stone = "/Game/MarketSquare/Exteriors_3L1/MI_3L_Patina"
    meshes[yard] = {stone: meshes[yard][GRAVEL]}
    return meshes
