"""Measure what Chapter 14 says about the three rasters of Sleman.

  python-qgis.bat qgis/check_ch14.py [OUT_DIR]

Prints: the DEM reprojected to metres and clipped to Sleman; slope computed in degrees and in metres; hillshade and
contours; the land above 1000 m; mean height and WorldPop people per desa against the registry; and two mistakes of
resampling: land cover classes made up by bilinear resampling, and people multiplied by smaller cells. The numbers
are in the ledger.
"""
import sys
import tempfile
from pathlib import Path

import numpy as np
from osgeo import gdal
from qgis.core import QgsApplication, QgsCoordinateReferenceSystem, QgsProject, QgsVectorLayer, QgsVectorLayerJoinInfo

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "sample-data"
OUT = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(tempfile.mkdtemp())
OUT.mkdir(parents=True, exist_ok=True)
app = QgsApplication([], False)
app.initQgis()
sys.path.append(str(Path(QgsApplication.pkgDataPath()) / "python" / "plugins"))
import processing  # noqa: E402
from processing.core.Processing import Processing  # noqa: E402

Processing.initialize()
UTM = QgsCoordinateReferenceSystem("EPSG:9489")
WORLDCOVER = {10: "tree cover", 20: "shrubland", 30: "grassland", 40: "cropland", 50: "built-up", 60: "bare / sparse vegetation",
              70: "snow and ice", 80: "permanent water bodies", 90: "herbaceous wetland", 95: "mangroves", 100: "moss and lichen"}


def run(alg, **params):
    return processing.run(alg, params)


def read(path):
    ds = gdal.Open(str(path))
    band = ds.GetRasterBand(1)
    a = band.ReadAsArray().astype(float)
    nodata = band.GetNoDataValue()
    mask = np.ones(a.shape, bool) if nodata is None else a != nodata
    return a, mask, ds.GetGeoTransform()


def population_by_height():
    """WorldPop against height, inside Sleman and in the rest of the box: where the people near the summit are."""
    from osgeo import ogr
    pop_ds = gdal.Open(str(DATA / "sleman_population.tif"))
    dem_ds = gdal.Open(str(DATA / "sleman_dem.tif"))
    p = pop_ds.GetRasterBand(1).ReadAsArray().astype(float)
    nodata = pop_ds.GetRasterBand(1).GetNoDataValue()
    gt = pop_ds.GetGeoTransform()
    warped = gdal.Warp("", dem_ds, format="MEM", outputBounds=(gt[0], gt[3] + gt[5] * p.shape[0], gt[0] + gt[1] * p.shape[1], gt[3]),
                       width=p.shape[1], height=p.shape[0], resampleAlg="average")   # mean height of each population cell
    dem = warped.GetRasterBand(1).ReadAsArray()
    src = ogr.Open(str(DATA / "sleman_boundaries.gpkg"))
    kab = src.GetLayerByName("kabkota")
    mem = gdal.GetDriverByName("MEM").Create("", p.shape[1], p.shape[0], 1, gdal.GDT_Byte)
    mem.SetGeoTransform(gt)
    mem.SetProjection(pop_ds.GetProjection())
    kab.SetAttributeFilter("WADMKK = 'Sleman'")
    gdal.RasterizeLayer(mem, [1], kab, burn_values=[1])                          # cell centres inside Sleman
    inside = mem.GetRasterBand(1).ReadAsArray() == 1
    valid = p != nodata
    print(f"population raster: {valid.mean() * 100:.1f}% of cells hold a value; of those, {((p > 0) & (p < 1) & valid).sum() / valid.sum() * 100:.1f}% less than 1 person")
    for lo, hi in ((0, 500), (500, 1000), (1000, 1500), (1500, 4000)):
        for name, where in (("inside Sleman", inside), ("rest of the box", ~inside)):
            band = where & (dem >= lo) & (dem < hi)
            m = band & valid
            print(f"   heights {lo} to {hi} m, {name}: {band.sum():,} cells, {(band & ~valid).sum():,} without value, "
                  f"{p[m].sum():,.0f} people, {p[m].mean():.2f} per cell, max {p[m].max():.1f}")
    high = valid & (dem >= 1500)
    k = np.argmax(np.where(high, p, -1))
    y, x = divmod(k, p.shape[1])
    lon, lat = gt[0] + (x + .5) * gt[1], gt[3] + (y + .5) * gt[5]
    kab.SetAttributeFilter(None)
    point = ogr.CreateGeometryFromWkt(f"POINT ({lon} {lat})")
    where = [f.GetField("WADMKK") for f in kab if f.GetGeometryRef().Contains(point)]
    print(f"   most people in a cell at 1500 m or higher: {p[y, x]:.1f} at {lon:.4f} E, {lat:.4f} (mean height {dem[y, x]:.0f} m), in {where}")


def main():
    desa = QgsVectorLayer(f"{DATA / 'sleman_boundaries.gpkg'}|layername=desa", "desa", "ogr")
    QgsProject.instance().addMapLayer(desa)
    kab = QgsVectorLayer(f"{DATA / 'sleman_boundaries.gpkg'}|layername=kabkota", "kabkota", "ogr")
    sleman = str(OUT / "sleman.gpkg")
    run("native:extractbyattribute", INPUT=kab, FIELD="WADMKK", OPERATOR=0, VALUE="Sleman", OUTPUT=sleman)
    sleman_utm = sleman  # the mask stays in EPSG:4326, as the reader selects it in kabkota; the clip reprojects it

    for name in ("warpreproject", "cliprasterbymasklayer", "contour"):
        a = QgsApplication.processingRegistry().algorithmById(f"gdal:{name}")
        print(f"tool gdal:{name}: '{a.displayName()}' in '{a.group()}'")
    for name in ("native:slope", "native:hillshade", "native:zonalstatisticsfb", "native:rastercalc", "qgis:rastercalculator"):
        a = QgsApplication.processingRegistry().algorithmById(name)
        print(f"tool {name}: " + (f"'{a.displayName()}' in '{a.group()}'" if a else "not found"))
    warp = QgsApplication.processingRegistry().algorithmById("gdal:warpreproject")
    resampling = next(d for d in warp.parameterDefinitions() if d.name() == "RESAMPLING")
    print(f"Warp resampling options: {resampling.options()}, default {resampling.defaultValue()}")

    dem_utm = OUT / "dem_utm.tif"
    run("gdal:warpreproject", INPUT=str(DATA / "sleman_dem.tif"), TARGET_CRS=UTM, RESAMPLING=1, TARGET_RESOLUTION=30, NODATA=-9999, OUTPUT=str(dem_utm))
    dem = OUT / "dem_sleman.tif"
    run("gdal:cliprasterbymasklayer", INPUT=str(dem_utm), MASK=sleman_utm, CROP_TO_CUTLINE=True, NODATA=-9999, OUTPUT=str(dem))
    a, m, gt = read(dem)
    print(f"DEM in EPSG:9489, 30 m, clipped: {a.shape[1]} x {a.shape[0]} cells, heights {a[m].min():.1f} to {a[m].max():.1f}, mean {a[m].mean():.1f}, "
          f"{m.sum():,} cells = {m.sum() * 900 / 1e6:.1f} km2")
    print(f"   cells at 1000 m or higher: {(a[m] >= 1000).sum():,} = {(a[m] >= 1000).sum() * 900 / 1e6:.1f} km2 ({(a[m] >= 1000).mean() * 100:.1f}%)")

    calc = OUT / "above_1000.tif"
    layer_name = "dem_sleman@1"
    from qgis.core import QgsRasterLayer
    rl = QgsRasterLayer(str(dem), "dem_sleman")
    QgsProject.instance().addMapLayer(rl)
    run("qgis:rastercalculator", EXPRESSION=f'"{layer_name}" >= 1000', LAYERS=[rl], OUTPUT=str(calc))
    c, cm, _ = read(calc)
    print(f"raster calculator \"{layer_name}\" >= 1000: values {sorted(set(np.unique(c[cm]).tolist()))[:5]}, cells with 1: {(c[cm] == 1).sum():,}")

    slope_geo = OUT / "slope_4326.tif"
    run("native:slope", INPUT=str(DATA / "sleman_dem.tif"), Z_FACTOR=1, OUTPUT=str(slope_geo))
    s, sm, _ = read(slope_geo)
    print(f"slope on the DEM in EPSG:4326: mean {s[sm].mean():.1f} deg, median {np.median(s[sm]):.1f}, max {s[sm].max():.1f}")
    slope = OUT / "slope.tif"
    run("native:slope", INPUT=str(dem), Z_FACTOR=1, OUTPUT=str(slope))
    s, sm, _ = read(slope)
    sm &= m
    print(f"slope on the DEM in EPSG:9489: mean {s[sm].mean():.1f} deg, median {np.median(s[sm]):.1f}, max {s[sm].max():.1f}; "
          f"cells steeper than 15 deg {(s[sm] > 15).mean() * 100:.1f}%")
    # where are the steep cells: by height band
    for lo, hi in ((0, 500), (500, 1000), (1000, 3000)):
        band = sm & (a >= lo) & (a < hi)
        print(f"   heights {lo} to {hi} m: mean slope {s[band].mean():.1f} deg over {band.sum() * 900 / 1e6:.1f} km2")
    kec = QgsVectorLayer(f"{DATA / 'sleman_boundaries.gpkg'}|layername=kecamatan", "kecamatan", "ogr")
    kec_utm = run("native:reprojectlayer", INPUT=kec, TARGET_CRS=UTM, OUTPUT="memory:")["OUTPUT"]
    zs = run("native:zonalstatisticsfb", INPUT=kec_utm, INPUT_RASTER=str(slope), RASTER_BAND=1, COLUMN_PREFIX="s_", STATISTICS=[2], OUTPUT="memory:")["OUTPUT"]
    ranked = sorted(((f["s_mean"], f["WADMKC"]) for f in zs.getFeatures()), reverse=True)
    print(f"mean slope per kecamatan, steepest: {[(r[1], round(r[0], 1)) for r in ranked[:4]]}; flattest {[(r[1], round(r[0], 1)) for r in ranked[-2:]]}")
    shade = OUT / "hillshade.tif"
    run("native:hillshade", INPUT=str(dem), Z_FACTOR=1, AZIMUTH=315, V_ANGLE=45, OUTPUT=str(shade))
    h, hm, _ = read(shade)
    print(f"hillshade: values {h[hm].min():.0f} to {h[hm].max():.0f}")
    contours = OUT / "contours.gpkg"
    run("gdal:contour", INPUT=str(dem), BAND=1, INTERVAL=100, FIELD_NAME="ELEV", OUTPUT=str(contours))
    cl = QgsVectorLayer(str(contours), "contours", "ogr")
    levels = sorted({f["ELEV"] for f in cl.getFeatures()})
    print(f"contours every 100 m: {cl.featureCount()} lines, levels {levels[0]:.0f} to {levels[-1]:.0f}")

    pop = QgsVectorLayer((DATA / "sleman_population_2025.csv").as_uri() + "?delimiter=,&detectTypes=yes&geomType=none", "population_2025", "delimitedtext")
    QgsProject.instance().addMapLayer(pop)
    info = QgsVectorLayerJoinInfo()
    info.setJoinLayer(pop)
    info.setJoinFieldName("kode_wil")
    info.setTargetFieldName("KDEPUM")
    info.setPrefix("pop_")
    info.setJoinFieldNamesSubset(["jml"])
    info.setUsingMemoryCache(True)
    desa.addJoin(info)
    desa_utm = run("native:reprojectlayer", INPUT=desa, TARGET_CRS=UTM, OUTPUT="memory:")["OUTPUT"]
    zh = run("native:zonalstatisticsfb", INPUT=desa_utm, INPUT_RASTER=str(dem), RASTER_BAND=1, COLUMN_PREFIX="h_", STATISTICS=[2, 5, 6], OUTPUT="memory:")["OUTPUT"]
    rows = sorted(((f["h_mean"], f["WADMKD"], f["WADMKC"], f["h_max"]) for f in zh.getFeatures()), reverse=True)
    print(f"zonal mean height, highest desa: {[(round(r[0]), r[1], r[2], round(r[3])) for r in rows[:3]]}; lowest {[(round(r[0]), r[1], r[2]) for r in rows[-2:]]}")
    zp = run("native:zonalstatisticsfb", INPUT=desa, INPUT_RASTER=str(DATA / "sleman_population.tif"), RASTER_BAND=1, COLUMN_PREFIX="wp_",
             STATISTICS=[1], OUTPUT="memory:")["OUTPUT"]
    pairs = [(f["wp_sum"], f["pop_jml"], f["WADMKD"], f["WADMKC"]) for f in zp.getFeatures()]
    wp = np.array([p[0] for p in pairs]); reg = np.array([p[1] for p in pairs], float)
    ratio = wp / reg
    print(f"WorldPop per desa (zonal sum in EPSG:4326): total {wp.sum():,.0f}; registry {reg.sum():,.0f}; correlation {np.corrcoef(wp, reg)[0, 1]:.3f}; "
          f"ratio WorldPop/registry from {ratio.min():.2f} to {ratio.max():.2f}, median {np.median(ratio):.2f}")
    order = np.argsort(ratio)
    print(f"   lowest ratio {[(pairs[i][2], pairs[i][3], round(pairs[i][0]), int(pairs[i][1])) for i in order[:2]]}; "
          f"highest {[(pairs[i][2], pairs[i][3], round(pairs[i][0]), int(pairs[i][1])) for i in order[-2:]]}")

    population_by_height()
    src, srcm, gt0 = read(DATA / "sleman_population.tif")
    print(f"population raster: {src.shape[1]} x {src.shape[0]} cells, sum of the whole clip {src[srcm].sum():,.0f}")
    for res, method, label in ((100, 0, "100 m nearest"), (30, 0, "30 m nearest"), (30, 1, "30 m bilinear")):
        out = OUT / f"pop_{res}_{method}.tif"
        run("gdal:warpreproject", INPUT=str(DATA / "sleman_population.tif"), TARGET_CRS=UTM, RESAMPLING=method, TARGET_RESOLUTION=res, OUTPUT=str(out))
        p, pm, _ = read(out)
        print(f"population reprojected to EPSG:9489, {label}: sum of the clip {p[pm].sum():,.0f} ({p[pm].sum() / src[srcm].sum():.2f} times)")

    lc, lcm, _ = read(DATA / "sleman_landcover.tif")
    print(f"land cover values in the clip: {sorted(int(v) for v in np.unique(lc[lcm]))}")
    for method, label in ((0, "nearest"), (1, "bilinear")):
        out = OUT / f"lc_{method}.tif"
        run("gdal:warpreproject", INPUT=str(DATA / "sleman_landcover.tif"), TARGET_CRS=UTM, RESAMPLING=method, TARGET_RESOLUTION=10, OUTPUT=str(out))
        v, vm, _ = read(out)
        values = np.unique(v[vm & (v > 0)], return_counts=True)
        foreign = {int(k): int(n) for k, n in zip(*values) if int(k) not in WORLDCOVER}
        made = {WORLDCOVER[int(k)]: int(n) for k, n in zip(*values) if int(k) in WORLDCOVER and int(k) not in set(int(x) for x in np.unique(lc[lcm]))}
        total = int((vm & (v > 0)).sum())
        print(f"land cover to EPSG:9489, 10 m, {label}: {len(values[0])} values; cells with codes outside the legend {sum(foreign.values()):,} "
              f"of {total:,} ({sum(foreign.values()) / total * 100:.1f}%), e.g. {dict(list(foreign.items())[:6])}; legend classes absent before: {made}")


main()
app.exitQgis()
