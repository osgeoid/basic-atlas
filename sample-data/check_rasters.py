"""Measure the three rasters of sample-data against the boundaries of Sleman.

  python sample-data/check_rasters.py

The numbers it prints are the ones in the ledger. Needs Python with rasterio and geopandas (not QGIS).
"""
from pathlib import Path

import geopandas as gpd
import numpy as np
import pyproj
import rasterio
from rasterio.features import geometry_mask

HERE = Path(__file__).resolve().parent
COVER = {10: "Tree cover", 20: "Shrubland", 30: "Grassland", 40: "Cropland", 50: "Built-up", 60: "Bare / sparse vegetation",
         70: "Snow and ice", 80: "Permanent water bodies", 90: "Herbaceous wetland", 95: "Mangroves", 100: "Moss and lichen"}


def inside(src, shapes, all_touched=False):
    """True for the cells whose centre lies in one of the shapes."""
    return ~geometry_mask(shapes, src.shape, src.transform, all_touched=all_touched)


def main() -> None:
    desa = gpd.read_file(HERE / "sleman_boundaries.gpkg", layer="desa")
    sleman = [desa.union_all()]

    with rasterio.open(HERE / "sleman_dem.tif") as src:
        z, m = src.read(1), inside(src, sleman)
        print(f"dem: {src.width} x {src.height} cells of {src.res[0] * 3600:.0f} arc-second, {src.crs}, {src.dtypes[0]}, nodata {src.nodata}")
        print(f"  whole clip: {z.min():.1f} to {z.max():.1f} m; inside Sleman: {z[m].min():.1f} to {z[m].max():.1f} m, mean {z[m].mean():.0f} m")
        geod, (x, y) = pyproj.Geod(ellps="WGS84"), src.xy(src.height // 2, src.width // 2)
        wide, high = geod.inv(x, y, x + src.res[0], y)[2], geod.inv(x, y, x, y + src.res[1])[2]
        print(f"  one cell in the middle of the clip: {wide:.1f} m east to west, {high:.1f} m north to south")
        row, col = np.unravel_index(np.where(m, z, -1).argmax(), z.shape)
        print("  highest cell inside Sleman at", [round(v, 4) for v in src.xy(row, col)])

    with rasterio.open(HERE / "sleman_landcover.tif") as src:
        c, m = src.read(1), inside(src, sleman)
        print(f"landcover: {src.width} x {src.height} cells of {src.res[0] * 3600:.1f} arc-second, {src.crs}, {src.dtypes[0]}, nodata {src.nodata}, colour table: {src.colormap(1) is not None}")
        values, counts = np.unique(c[m], return_counts=True)
        for v, n in sorted(zip(values, counts), key=lambda t: -t[1]):
            print(f"  {v:3d} {COVER.get(int(v), '?'):26s} {n / counts.sum() * 100:5.1f}% of the cells inside Sleman")

    with rasterio.open(HERE / "sleman_population.tif") as src:
        p = src.read(1, masked=True)
        print(f"population: {src.width} x {src.height} cells of {src.res[0] * 3600:.0f} arc-second, {src.crs}, {src.dtypes[0]}, nodata {src.nodata}")
        print(f"  cells without a value in the clip: {p.mask.mean() * 100:.1f}%; largest cell {p.max():.1f} people")
        for label, touched in (("cell centre inside Sleman", False), ("every cell that touches Sleman", True)):
            print(f"  people, {label}: {p[inside(src, sleman, touched)].sum():,.0f}")
        per = {r.WADMKD: float(p[inside(src, [r.geometry])].sum()) for r in desa.itertuples()}
        table = dict(line.split(",")[1::4] for line in (HERE / "sleman_population_2025.csv").read_text(encoding="utf-8").splitlines()[1:])
        print("  per desa, WorldPop against the registry (first five by name):",
              {k: (round(per[k]), int(table.get(k, 0))) for k in sorted(per)[:5]})


if __name__ == "__main__":
    main()
