"""Cut the three rasters of the tutorial to the area of Kabupaten Sleman.

  python sample-data/make_rasters.py <folder with the downloaded files>

The downloads (2026-12-14, no account needed), under the names this script expects:

  copdem_S08_E110.tif       Copernicus DEM GLO-30, tile S08 E110, 46 MB
      https://copernicus-dem-30m.s3.amazonaws.com/Copernicus_DSM_COG_10_S08_00_E110_00_DEM/Copernicus_DSM_COG_10_S08_00_E110_00_DEM.tif
  worldcover_S09E108.tif    ESA WorldCover 2021 v200, tile S09E108, 47 MB
      https://esa-worldcover.s3.eu-central-1.amazonaws.com/v200/2021/map/ESA_WorldCover_10m_2021_v200_S09E108_Map.tif
  worldpop_idn_2025.tif     WorldPop, Indonesia 2025, R2025A v1, 100 m, constrained, 161 MB
      https://data.worldpop.org/GIS/Population/Global_2015_2030/R2025A/2025/IDN/v1/100m/constrained/idn_pop_2025_CN_100m_R2025A_v1.tif

Each file is cut to the same box around Sleman and saved with lossless compression. Nothing else changes:
the cells keep their size, their place and their values, and the files stay in degrees (EPSG:4326), as
their sources are. The box is a little larger than Sleman, so the top of Merapi on the northern border
is inside.

Uses gdal_translate of the QGIS installation (OSGeo4W); plain Python is enough to run it.
"""
import hashlib
import os
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
OSGEO4W = Path(os.environ.get("OSGEO4W_ROOT", Path(os.environ.get("LOCALAPPDATA", "")) / "Programs" / "OSGeo4W"))
WEST, NORTH, EAST, SOUTH = 110.19, -7.50, 110.57, -7.86          # Sleman is 110.2159 to 110.5467 E, 7.8367 to 7.5412 S
FILES = [                                                          # download, result, predictor (2 whole numbers, 3 decimals)
    ("copdem_S08_E110.tif", "sleman_dem.tif", 3),
    ("worldcover_S09E108.tif", "sleman_landcover.tif", 2),
    ("worldpop_idn_2025.tif", "sleman_population.tif", 3),
]


def main() -> None:
    folder = Path(sys.argv[1])
    for source, result, predictor in FILES:
        out = HERE / result
        subprocess.run([str(OSGEO4W / "bin" / "gdal_translate.exe"), "-q", "-projwin", str(WEST), str(NORTH), str(EAST), str(SOUTH),
                        "-co", "COMPRESS=DEFLATE", "-co", f"PREDICTOR={predictor}", "-co", "TILED=YES", "-co", "ZLEVEL=9",
                        str(folder / source), str(out)], check=True)
        aux = out.with_name(out.name + ".aux.xml")
        if aux.exists():
            aux.unlink()
        print(f"{result}: {out.stat().st_size / 1e6:.2f} MB, SHA-1 {hashlib.sha1(out.read_bytes()).hexdigest()}")


if __name__ == "__main__":
    main()
