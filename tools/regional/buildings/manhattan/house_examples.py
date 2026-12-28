"""Residential development pairs. Study directories are relative to Saved/regional-rollout/R11.

The first two targets are the hand fits in r11/fit.py. The last three are the
individually directed shape studies, which already use some shared R11 parts.
The targets changed massing too. Use their street details as design references,
not as measured truth or as a score for the automatic shell.

Source keys refer to the per-building entries in the indicated R11 file,
reviewed 26 December 2026. Dates and permitted uses remain with those records.
City views, surveys and listing material are references only.
"""


def examples():
    return [
        {
            "id": "VGIN:2317416",
            "name": "207 Amelia Street",
            "inputs": "next",
            "detailed": "fit",
            "source": "r11/decisions.json",
            "cues": {"wall": "mist", "span": "hood"},
            "notes": "Retain the three bays and fit the bracketed hood below the upper sill. "
            "The hood is a design estimate from the hand study.",
        },
        {
            "id": "VGIN:2317425",
            "name": "1100 Caroline Street",
            "inputs": "next",
            "detailed": "fit",
            "source": "r11/decisions.json",
            "cues": {
                "wall": "burgundy",
                "porch": True,
                "span": "wrap",
                "group": 3,
                "brick_base": True,
                "pediment": "cream",
            },
            "notes": "Keep the return and give the projecting gable grouped lights and a pale "
            "pediment. Continue the brick base around the porch. Only one historic arched "
            "group is documented. Repeating straight heads on two floors is a study choice.",
        },
        {
            "id": "VGIN:2317429",
            "name": "1106 Princess Anne Street",
            "inputs": "eight/assisted",
            "detailed": "shape/pass3",
            "source": "r11/holdout_evidence.json",
            "cues": {"bays": 5, "shutters": True, "porch": False, "wall": "white"},
            "notes": "Fit five shuttered bays under a boxed cornice. Retain the existing door "
            "even if off center. The automatic mass lacks the second floor and end stacks.",
        },
        {
            "id": "VGIN:2317125",
            "name": "704 Princess Anne Street",
            "inputs": "eight/assisted",
            "detailed": "shape/pass3",
            "source": "r11/holdout_evidence.json",
            "cues": {
                "wall": "mist",
                "porch": True,
                "span": "full",
                "group": 2,
                "group_side": "left",
                "attic_pair": True,
            },
            "notes": "Pair the upper left sash and attic lights above a broad porch. The "
            "approximate group size and porch depth come from the earlier shape study.",
        },
        {
            "id": "VGIN:2321736",
            "name": "1702 Charles Street",
            "inputs": "eight/assisted",
            "detailed": "shape/pass3",
            "source": "r11/holdout_evidence.json",
            "cues": {
                "wall": "cream",
                "porch": True,
                "span": "full",
                "shutters": True,
                "piers": True,
            },
            "notes": "Seat square posts on masonry piers outside the shuttered bays. Keep the "
            "fitted grade and roof. The reference hip and three-light dormer remain unresolved.",
        },
    ]
