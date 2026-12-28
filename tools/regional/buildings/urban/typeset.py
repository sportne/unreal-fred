"""Optional art step. Reuse the Phase 3L sign shop, including the pinned OFL sources.

Requires Oswald and Alegreya, plus the Python dependencies of tools/phase3l/signs.py.
Only the finished lines of lettering enter the regular build.
"""

import argparse
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[2] / "phase3l"))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "fonts", type=Path, help="Directory containing oswald/ and alegreya/"
    )
    args = parser.parse_args()
    import signs

    signs.TYPE = args.fonts
    result = {}
    for page in json.loads((HERE / "buildings.json").read_bytes()).values():
        for row in page.get("lettering", {}).values():
            text, style, weight, space = row["line"]
            result["|".join(map(str, row["line"]))] = signs.draw(
                text, style, weight, space
            )

    (HERE / "lettering.json").write_text(
        json.dumps(result, separators=(",", ":")) + "\n", encoding="utf-8"
    )


if __name__ == "__main__":
    main()
