"""Cache the VGIN CC0 building footprints used by the Phase 2B context meshes."""
from concurrent.futures import ThreadPoolExecutor
import json
from pathlib import Path
from urllib.parse import urlencode
from urllib.request import urlopen

CACHE = Path(__file__).resolve().parents[2] / "Saved/research/review"
URL = ("https://vginmaps.vdem.virginia.gov/arcgis/rest/services/"
       "VA_Base_Layers/VA_Building_Footprints/FeatureServer/0/query?")


def read(key, **params):
    path = CACHE / f"roofs_{key}.json"
    if path.exists():
        return json.loads(path.read_bytes())
    url = URL + urlencode(dict(where="FIPS='51630'", **params))
    for attempt in range(3):
        try:
            with urlopen(url, timeout=50) as response:
                data = json.load(response)
            if "error" in data:
                raise ValueError(data["error"])
            path.write_text(json.dumps(data), encoding="utf-8")
            return data
        except (OSError, ValueError):
            if attempt == 2:
                raise


def page(offset):
    return read(offset, f="geojson", outSR=4326, geometryPrecision=7,
                resultOffset=offset, resultRecordCount=1000, orderByFields="OBJECTID",
                outFields="OBJECTID,BLDGHEIGHT,NUMSTORIES")["features"]


def main():
    CACHE.mkdir(parents=True, exist_ok=True)
    count = read("count", f="json", returnCountOnly="true")["count"]
    with ThreadPoolExecutor(max_workers=4) as pool:
        ids = [item["properties"]["OBJECTID"]
               for batch in pool.map(page, range(0, count, 1000)) for item in batch]
    assert len(ids) == len(set(ids)) == count
    print(count, "VGIN footprints")


if __name__ == "__main__":
    main()
