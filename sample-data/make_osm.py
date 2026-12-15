"""Cut roads, rivers, railways, place names and public facilities of Sleman out of OpenStreetMap.

  python sample-data/make_osm.py <source> [<result.gpkg>]

<source> is one of:
  - an .osm file of the area only, as written by sample-data/fetch_overpass.py. The sample data was made this
    way: `python sample-data/fetch_overpass.py <empty folder> 2026-12-14T00:00:00Z`, the map as it was at
    that moment;
  - a folder holding java-latest.osm.pbf, the extract "Java" of Geofabrik,
    https://download.geofabrik.de/asia/indonesia/java.html (900 MB, far longer to
    download). sample-data/check_osm.py compares the two results (ledger L21).
Both are (c) OpenStreetMap contributors, Open Database License 1.0; see https://www.openstreetmap.org/copyright.

Result: sample-data/sleman_osm.gpkg unless another file is named, in EPSG:4326, with five layers cut at the
border of Kabupaten Sleman (layer `kabkota` of sleman_boundaries.gpkg):

  roads        lines with highway = motorway to residential (no paths, tracks or service roads)
  waterways    lines with waterway = river, stream, canal, drain or ditch
  railways     lines with railway = rail
  places       points with a place tag (town, suburb, village, hamlet and so on)
  facilities   health and education: amenity = hospital, clinic, doctors, school, kindergarten, college or
               university. OpenStreetMap draws some of them as points and some as outlines of buildings or
               grounds; an outline becomes one point inside it.

The fields are those of OpenStreetMap: osm_id, name and the tag that put the feature in the layer.

Step 1 reads the source three times with ogr2ogr of the QGIS installation (a few minutes); step 2
needs Python with geopandas.
"""
import hashlib
import os
import subprocess
import sys
import tempfile
from pathlib import Path

import geopandas as gpd
import pandas as pd

HERE = Path(__file__).resolve().parent
OUT = HERE / "sleman_osm.gpkg"
OSGEO4W = Path(os.environ.get("OSGEO4W_ROOT", Path(os.environ.get("LOCALAPPDATA", "")) / "Programs" / "OSGeo4W"))
BOX = ["110.19", "-7.86", "110.57", "-7.50"]                    # west, south, east, north: as in make_rasters.py
ROADS = ["motorway", "trunk", "primary", "secondary", "tertiary", "unclassified", "residential"]
ROADS += [f"{kind}_link" for kind in ROADS[:5]]
WATER = ["river", "stream", "canal", "drain", "ditch"]
AMENITY = ["hospital", "clinic", "doctors", "school", "kindergarten", "college", "university"]

# Which tags become fields. GDAL's own list has no `amenity` for points, so this one adds it.
OSMCONF = """
closed_ways_are_polygons=aeroway,amenity,boundary,building,craft,geological,historic,landuse,leisure,military,natural,office,place,shop,sport,tourism
attribute_name_laundering=yes
[points]
osm_id=yes
attributes=name,place,amenity
other_tags=no
[lines]
osm_id=yes
attributes=name,highway,waterway,railway,ref
other_tags=no
[multipolygons]
osm_id=yes
osm_way_id=yes
attributes=name,amenity
other_tags=no
[multilinestrings]
osm_id=yes
attributes=name
other_tags=no
[other_relations]
osm_id=yes
attributes=name
other_tags=no
"""


def quoted(values):
    return ", ".join(f"'{v}'" for v in values)


def main() -> None:
    source = Path(sys.argv[1])
    pbf = source / "java-latest.osm.pbf" if source.is_dir() else source
    out = Path(sys.argv[2]) if len(sys.argv) > 2 else OUT
    work = Path(tempfile.mkdtemp(prefix="osm-"))
    conf = work / "osmconf.ini"
    conf.write_text(OSMCONF, encoding="utf-8")
    box = work / "box.gpkg"
    wanted = {
        "lines": f"highway IN ({quoted(ROADS)}) OR waterway IN ({quoted(WATER)}) OR railway = 'rail'",
        "points": f"place IS NOT NULL OR amenity IN ({quoted(AMENITY)})",
        "multipolygons": f"amenity IN ({quoted(AMENITY)})",
    }
    for layer, where in wanted.items():
        subprocess.run([str(OSGEO4W / "bin" / "ogr2ogr.exe"), "-f", "GPKG", "-update" if box.exists() else "-overwrite",
                        str(box), str(pbf), layer, "-spat", *BOX, "-where", where, "-nln", layer,
                        "--config", "OSM_CONFIG_FILE", str(conf), "--config", "OSM_MAX_TMPFILE_SIZE", "2000"], check=True)
        print("read from the extract:", layer)

    sleman = gpd.read_file(HERE / "sleman_boundaries.gpkg", layer="kabkota").query("WADMKK == 'Sleman'").geometry.iloc[0]
    lines, points, areas = (gpd.read_file(box, layer=name) for name in wanted)

    def cut(frame, columns):
        frame = gpd.clip(frame[columns + ["geometry"]], sleman)
        frame = frame[~frame.geometry.is_empty].explode(index_parts=False)
        kind = "Point" if frame.geom_type.iloc[0] == "Point" else "LineString"
        return frame[frame.geom_type == kind].sort_values("osm_id").reset_index(drop=True)

    inside = areas.assign(osm_id=areas.osm_id.fillna(areas.osm_way_id), geometry=areas.representative_point())
    facilities = pd.concat([points[points.amenity.isin(AMENITY)], inside], ignore_index=True)
    layers = {
        "roads": cut(lines[lines.highway.isin(ROADS)], ["osm_id", "name", "highway", "ref"]),
        "waterways": cut(lines[lines.waterway.isin(WATER)], ["osm_id", "name", "waterway"]),
        "railways": cut(lines[lines.railway == "rail"], ["osm_id", "name", "railway"]),
        "places": cut(points[points.place.notna()], ["osm_id", "name", "place"]),
        "facilities": cut(gpd.GeoDataFrame(facilities, geometry="geometry", crs=points.crs), ["osm_id", "name", "amenity"]),
    }
    if out.exists():
        out.unlink()
    for name, frame in layers.items():
        frame.to_file(out, layer=name, driver="GPKG")
        tag = frame.columns[2]
        print(f"{name}: {len(frame)} features; {tag}: {frame[tag].value_counts().to_dict()}; without a name: {int(frame.name.isna().sum())}")
    km = layers["roads"].to_crs(32749).length.sum() / 1000
    print(f"roads: {km:.0f} km in UTM 49S; waterways: {layers['waterways'].to_crs(32749).length.sum() / 1000:.0f} km")
    print(f"{out.name}: {out.stat().st_size / 1e6:.2f} MB, SHA-1 {hashlib.sha1(out.read_bytes()).hexdigest()}")


if __name__ == "__main__":
    main()
