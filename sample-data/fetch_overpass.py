"""Fetch the OpenStreetMap features of make_osm.py for the area of Sleman only, through the Overpass API.

  python sample-data/fetch_overpass.py <empty folder> [<date>]

Writes <folder>/sleman.osm and prints its size and the time of the data. Then:

  python sample-data/make_osm.py <folder>/sleman.osm <result.gpkg>

This is the light way for a slow connection: the extract of Geofabrik holds all of Java (900 MB, compressed),
this holds only the features the atlas uses, inside the same box as the rasters. On 2026-12-14 the answer was
133 MB of uncompressed XML and took 59 seconds. The difference: Overpass returns the map
as it is at the moment of the request, so two runs on different days give slightly different files, while a
dated Geofabrik extract can be downloaded again as it was. Give a <date> such as 2026-12-14T00:00:00Z and
Overpass returns the map as it was at that moment instead, so the result can be made again.

Overpass is a free service run by volunteers: one request, no loops; see https://dev.overpass-api.de/overpass-doc/en/
Data (c) OpenStreetMap contributors, Open Database License 1.0.
"""
import sys
import time
import urllib.parse
import urllib.request
from pathlib import Path

URL = "https://overpass-api.de/api/interpreter"
SOUTH, WEST, NORTH, EAST = -7.86, 110.19, -7.50, 110.57          # the box of make_rasters.py and make_osm.py
ROADS = "motorway|trunk|primary|secondary|tertiary|unclassified|residential|motorway_link|trunk_link|primary_link|secondary_link|tertiary_link"
WATER = "river|stream|canal|drain|ditch"
AMENITY = "hospital|clinic|doctors|school|kindergarten|college|university"
QUERY = f"""[out:xml][timeout:300][bbox:{SOUTH},{WEST},{NORTH},{EAST}]{{date}};
(
  way["highway"~"^({ROADS})$"];
  way["waterway"~"^({WATER})$"];
  way["railway"="rail"];
  node["place"];
  node["amenity"~"^({AMENITY})$"];
  way["amenity"~"^({AMENITY})$"];
  relation["amenity"~"^({AMENITY})$"]["type"="multipolygon"];
);
(._;>;);
out meta;
"""


def main() -> None:
    out = Path(sys.argv[1]) / "sleman.osm"
    date = f'[date:"{sys.argv[2]}"]' if len(sys.argv) > 2 else ""
    request = urllib.request.Request(URL, data=urllib.parse.urlencode({"data": QUERY.replace("{date}", date)}).encode(),
                                     headers={"User-Agent": "basic-atlas-tutorial/0.1"})
    start = time.time()
    with urllib.request.urlopen(request, timeout=600) as response, open(out, "wb") as f:
        while chunk := response.read(1 << 20):
            f.write(chunk)
    head = out.read_text(encoding="utf-8", errors="replace")[:600]
    stamp = head[head.find("osm_base="):].split('"')[1] if "osm_base=" in head else "unknown"
    print(f"{out.name}: {out.stat().st_size / 1e6:.2f} MB in {time.time() - start:.0f} s; data as of {stamp}")


if __name__ == "__main__":
    main()
