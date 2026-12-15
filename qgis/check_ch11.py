"""Measure what Chapter 11 says about georeferencing the 1944 sheet.

  python-qgis.bat qgis/check_ch11.py [OUT_DIR]

Uses nine grid crossings of `sample-data/jogjakarta_1944.jpg`, their pixel positions found by eye and refined on the
red grid lines. Prints the residuals of each transformation, the effect of one mistyped point, what the Batavia datum
shift does to the position, and where the grid numbers land when read in the wrong CRS. Writes the georeferenced
sheet (polynomial 1, EPSG:9489) to OUT_DIR, default the system temp folder. The numbers are in the ledger.
"""
import math
import sys
import tempfile
from pathlib import Path

import numpy as np
from osgeo import gdal
from qgis.core import (QgsApplication, QgsCoordinateReferenceSystem, QgsCoordinateTransform, QgsPointXY,
                       QgsProject)

ROOT = Path(__file__).resolve().parents[1]
SHEET = ROOT / "sample-data" / "jogjakarta_1944.jpg"
OUT = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(tempfile.mkdtemp())

# The grid printed on the sheet: "N. E. I., Southern Zone Grid", Lambert conical orthomorphic, Bessel spheroid,
# origin 8 S 110 E, false co-ordinates 550,000 m E and 400,000 m N, scale factor 0.9997. Datum shift: Batavia to
# WGS 84 (1), EPSG:8452 (area of use: Bali, Java and western Sumatra onshore; same values as the deprecated EPSG:1123).
GRID = ("+proj=lcc +lat_1=-8 +lat_0=-8 +lon_0=110 +k_0=0.9997 +x_0=550000 +y_0=400000 +ellps=bessel "
        "+towgs84=-377,681,-50,0,0,0,0 +units=m +no_defs")
GRID_NO_SHIFT = GRID.replace(" +towgs84=-377,681,-50,0,0,0,0", "")

# (easting, northing) of the crossing, (pixel x, pixel y) in the scan
GCPS = [((590000, 434000), (1520.6, 618.9)), ((595000, 432000), (2340.8, 943.7)), ((602000, 433000), (3489.0, 786.0)),
        ((585000, 428000), (701.1, 1591.5)), ((592000, 425000), (1851.4, 2083.4)), ((598000, 427000), (2836.0, 1761.8)),
        ((590000, 420000), (1524.2, 2899.8)), ((596000, 421000), (2508.6, 2739.8)), ((601000, 420000), (3330.1, 2906.4))]

app = QgsApplication([], False)
app.initQgis()


def residuals(gcps, terms):
    E = np.array([g[0][0] for g in gcps], float)
    N = np.array([g[0][1] for g in gcps], float)
    x = np.array([g[1][0] for g in gcps])
    y = np.array([g[1][1] for g in gcps])
    one = np.ones_like(x)
    columns = {"poly1": [one, x, y], "poly2": [one, x, y, x * x, x * y, y * y]}
    if terms == "helmert":  # similarity: scale, rotation, shift
        A = np.vstack([np.column_stack([one, 0 * one, x, y]), np.column_stack([0 * one, one, -y, x])])
        coef, *_ = np.linalg.lstsq(A, np.r_[E, N], rcond=None)
        res = np.r_[E, N] - A @ coef
        return np.hypot(res[:len(E)], res[len(E):]), coef
    A = np.column_stack(columns[terms])
    out = []
    for t in (E, N):
        coef, *_ = np.linalg.lstsq(A, t, rcond=None)
        out.append(t - A @ coef)
    return np.hypot(*out), None


def report(name, gcps, terms):
    d, coef = residuals(gcps, terms)
    rms = math.sqrt((d ** 2).mean())
    extra = ""
    if coef is not None:
        extra = f", {math.hypot(coef[2], coef[3]):.3f} m per pixel, rotation {math.degrees(math.atan2(coef[3], coef[2])):.3f} deg"
    print(f"{name}: residuals m {[round(v, 1) for v in d]}; mean {d.mean():.1f}, RMS {rms:.1f}, max {d.max():.1f}{extra}")


def main():
    print(f"sheet {SHEET.name}: {gdal.Open(str(SHEET)).RasterXSize} x {gdal.Open(str(SHEET)).RasterYSize} pixels")
    for name, terms in (("Helmert", "helmert"), ("Polynomial 1", "poly1"), ("Polynomial 2", "poly2")):
        report(name, GCPS, terms)
    x = np.array([g[1][0] for g in GCPS]); y = np.array([g[1][1] for g in GCPS]); one = np.ones_like(x)
    sx = np.linalg.lstsq(np.column_stack([one, x, y]), np.array([g[0][0] for g in GCPS], float), rcond=None)[0][1]
    sy = np.linalg.lstsq(np.column_stack([one, x, y]), np.array([g[0][1] for g in GCPS], float), rcond=None)[0][2]
    print(f"Polynomial 1 scales: {sx:.3f} m per pixel across, {-sy:.3f} m per pixel down ({(-sy / sx - 1) * 100:.2f}% apart)")
    wrong = list(GCPS)
    wrong[1] = ((594000, 432000), wrong[1][1])
    report("Polynomial 1, point 2 typed as 594000", wrong, "poly1")

    from qgis.analysis import QgsGcpTransformerInterface as T
    print("fewest points:", {n: T.create(getattr(T.TransformMethod, n)).minimumGcpCount()
                             for n in ("Linear", "Helmert", "PolynomialOrder1", "PolynomialOrder2", "PolynomialOrder3", "ThinPlateSpline")})
    print("EPSG:4211:", QgsCoordinateReferenceSystem("EPSG:4211").description(), QgsCoordinateReferenceSystem("EPSG:4211").toProj())
    grid = QgsCoordinateReferenceSystem.fromProj(GRID)
    plain = QgsCoordinateReferenceSystem.fromProj(GRID_NO_SHIFT)
    target = QgsCoordinateReferenceSystem("EPSG:9489")
    ctx = QgsProject.instance().transformContext()
    centre = QgsPointXY(593000, 427500)
    a = QgsCoordinateTransform(grid, target, ctx).transform(centre)
    b = QgsCoordinateTransform(plain, target, ctx).transform(centre)
    geo = QgsCoordinateTransform(grid, QgsCoordinateReferenceSystem("EPSG:4326"), ctx).transform(centre)
    print(f"grid CRS valid {grid.isValid()}; centre 593000, 427500 -> {geo.x():.5f}, {geo.y():.5f} (WGS 84); "
          f"EPSG:9489 {a.x():.1f}, {a.y():.1f}; without the datum shift {b.x():.1f}, {b.y():.1f}: {math.hypot(a.x() - b.x(), a.y() - b.y()):.0f} m apart")
    for code, shift in (("EPSG:1813", "-378.873,676.002,-46.255"), ("EPSG:1814", "-377.7,675.1,-52.2")):
        other = QgsCoordinateReferenceSystem.fromProj(GRID.replace("-377,681,-50", shift))
        c = QgsCoordinateTransform(other, target, ctx).transform(centre)
        print(f"   with the shift of {code}: {math.hypot(a.x() - c.x(), a.y() - c.y()):.1f} m from EPSG:8452")
    w = QgsCoordinateTransform(target, QgsCoordinateReferenceSystem("EPSG:4326"), ctx).transform(centre)
    print(f"the same numbers read as EPSG:9489 (SRGI2013 / UTM 49S): {w.x():.3f}, {w.y():.3f}")

    OUT.mkdir(parents=True, exist_ok=True)
    gcps = [gdal.GCP(e, n, 0, px, py) for (e, n), (px, py) in GCPS]
    vrt = gdal.Translate(str(OUT / "sheet_gcps.vrt"), str(SHEET), format="VRT", GCPs=gcps, outputSRS=GRID)
    vrt = None
    gdal.Warp(str(OUT / "jogjakarta_1944_9489.tif"), str(OUT / "sheet_gcps.vrt"), dstSRS="EPSG:9489", polynomialOrder=1,
              resampleAlg="near", creationOptions=["COMPRESS=DEFLATE"], dstAlpha=True)
    ds = gdal.Open(str(OUT / "jogjakarta_1944_9489.tif"))
    gt = ds.GetGeoTransform()
    print(f"warped: {ds.RasterXSize} x {ds.RasterYSize}, pixel {gt[1]:.2f} m, origin {gt[0]:.0f}, {gt[3]:.0f}; written to {OUT}")


main()
app.exitQgis()
