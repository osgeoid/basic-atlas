"""Cut the administrative boundaries of Kabupaten Sleman out of the national files of BIG.

  python sample-data/make_boundaries.py <folder with the three downloaded .gdb.zip files>

Source: Badan Informasi Geospasial (BIG), "Batas Wilayah", edition June 2026, scale 1:10,000. The viewer
https://geoservices.big.go.id/portal/apps/webappviewer/index.html?id=49bda2cefd3f4b92aa726300bcdb40f7
links to three files, downloaded on 2026-12-14 without a login:

  kabkota.gdb.zip      https://s.id/d26D0   BATASWILAYAH_KABKOTA_20260601.gdb.zip      365 MB   541 kabupaten and kota
  kecamatan.gdb.zip    https://s.id/Fe6tI   BATASWILAYAH_KECAMATAN_20260601.gdb.zip    273 MB   7,432 kecamatan
  desa.gdb.zip         https://s.id/SkhyN   BATASWILAYAH_DESA_20260601.gdb.zip         443 MB   84,503 desa and kelurahan

Save them under the short names on the left. They are too large for the repository; this script keeps only
what the tutorial needs, in one GeoPackage, sample-data/sleman_boundaries.gpkg:

  desa         the 86 kalurahan of Sleman
  kecamatan    the 17 kapanewon of Sleman
  kabkota      Sleman and the kabupaten and kota around it, for locator maps

What changes on the way, and nothing else:
- the shapes lose their third coordinate (it is 0 at every corner of the 86 desa), and the coordinate reference
  system becomes plain EPSG:4326; the source declares EPSG:4326 together with a height system (EPSG:3855);
- all fields are kept with their names and values, also the empty ones (the BPS codes) and the two that the
  geodatabase computes itself in degrees (SHAPE_Length, SHAPE_Area): the chapters use them as examples.

Needs Python with geopandas and pyogrio (not QGIS).
"""
import hashlib
import sys
from pathlib import Path

import geopandas as gpd
import pyogrio
from shapely import force_2d

OUT = Path(__file__).resolve().parent / "sleman_boundaries.gpkg"
AROUND = 0.12                 # degrees around Sleman (about 13 km): which neighbours go into `kabkota`
LAYERS = [                     # name in the GeoPackage, file, layer in the file
    ("desa", "desa", "BATAS_DESAKEL_AR"),
    ("kecamatan", "kecamatan", "BATAS_KECAMATAN_AR"),
    ("kabkota", "kabkota", "BATAS_KABKOTA_AR"),
]


def read(folder, file, layer, **how):
    frame = pyogrio.read_dataframe(f"/vsizip/{folder}/{file}.gdb.zip", layer=layer, **how)
    frame["geometry"] = force_2d(frame.geometry.values)
    return frame.set_crs(4326, allow_override=True)


def main() -> None:
    folder = Path(sys.argv[1]).resolve().as_posix()
    if OUT.exists():
        OUT.unlink()
    sleman = read(folder, "kabkota", "BATAS_KABKOTA_AR", where="WADMKK = 'Sleman'")
    assert len(sleman) == 1, len(sleman)
    west, south, east, north = sleman.total_bounds
    box = (west - AROUND, south - AROUND, east + AROUND, north + AROUND)
    for name, file, layer in LAYERS:
        if name == "kabkota":
            frame = read(folder, file, layer, bbox=box)
            frame = frame[frame.intersects(sleman.geometry.iloc[0].buffer(AROUND))]
        else:
            frame = read(folder, file, layer, where="WADMKK = 'Sleman'")
        frame = frame.sort_values([c for c in ("KDEPUM", "KDCPUM", "KDPKAB") if frame[c].notna().any()][:1])
        frame.reset_index(drop=True).to_file(OUT, layer=name, driver="GPKG")
        print(f"{name}: {len(frame)} features, {len(frame.columns) - 1} fields")
    print(f"{OUT.name}: {OUT.stat().st_size / 1e6:.2f} MB, SHA-1 {hashlib.sha1(OUT.read_bytes()).hexdigest()}")


if __name__ == "__main__":
    main()
