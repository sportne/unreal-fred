"""Curved planting between the memorial and its perimeter walk."""

from . import ahpublic
from .planting import Garden
from .plants import HERE, charles, kit

DATA = kit.load(HERE / "ahplants.json")


class Memorial(Garden):
    def lawns(self):
        spec = self.data["lawns"]["AHMemorial"]
        yield (
            "AHMemorial",
            self.public.green(),
            self.data["groups"]["AHMemorial"],
            [charles.drift(*item) for item in spec.get("drifts", [])],
        )


group = Memorial(ahpublic, DATA)
lawns, placements, geometry = group.lawns, group.placements, group.geometry
