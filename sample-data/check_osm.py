"""Compare two results of make_osm.py, for example one made from the Geofabrik extract and one from Overpass.

  python sample-data/check_osm.py <first.gpkg> <second.gpkg>

For each layer it prints the number of features in both, how many OpenStreetMap objects are in only one of them,
and the difference in length (lines) in UTM 49S. The numbers it prints are the ones in the ledger.
"""
import sys

import geopandas as gpd

LAYERS = ["roads", "waterways", "railways", "places", "facilities"]


def main() -> None:
    first, second = sys.argv[1], sys.argv[2]
    print(f"first: {first}\nsecond: {second}")
    for name in LAYERS:
        a, b = gpd.read_file(first, layer=name), gpd.read_file(second, layer=name)
        ids_a, ids_b = set(a.osm_id), set(b.osm_id)
        line = f"{name:10s} {len(a):6d} {len(b):6d} | objects only in first {len(ids_a - ids_b)}, only in second {len(ids_b - ids_a)}"
        if a.geom_type.iloc[0] == "LineString":
            km_a, km_b = (f.to_crs(32749).length.sum() / 1000 for f in (a, b))
            line += f" | {km_a:.1f} km and {km_b:.1f} km"
        print(line)


if __name__ == "__main__":
    main()
