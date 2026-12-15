"""Measure what Chapter 13 says about vector analysis with the hospitals of Sleman.

  python-qgis.bat qgis/check_ch13.py

With the population joined to `desa` as in Chapter 7, prints: invalid geometries in the boundaries; hospitals that
share a name; buffers of 2 km in metres and the mistake of buffering in degrees; hospitals counted per desa; the
area within 2 km of a hospital; and the people near a hospital counted three ways, once with double counting. The
numbers are in the ledger.
"""
import sys
from collections import Counter
from pathlib import Path

from qgis.core import (QgsApplication, QgsCoordinateReferenceSystem, QgsField, QgsProject, QgsVectorLayer,
                       QgsVectorLayerJoinInfo)
from qgis.PyQt.QtCore import QMetaType

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "sample-data"
app = QgsApplication([], False)
app.initQgis()
sys.path.append(str(Path(QgsApplication.pkgDataPath()) / "python" / "plugins"))
import processing  # noqa: E402
from processing.core.Processing import Processing  # noqa: E402

Processing.initialize()
UTM = QgsCoordinateReferenceSystem("EPSG:9489")
# The second of each pair of hospitals mapped twice (less than 30 m apart, same or almost the same name)
DUPLICATES = ["591454189", "13797621007", "13800401439", "364888110"]


def run(alg, **params):
    params.setdefault("OUTPUT", "memory:")
    return processing.run(alg, params)


def main():
    project = QgsProject.instance()
    pop = QgsVectorLayer((DATA / "sleman_population_2025.csv").as_uri() + "?delimiter=,&detectTypes=yes&geomType=none", "population_2025", "delimitedtext")
    desa = QgsVectorLayer(f"{DATA / 'sleman_boundaries.gpkg'}|layername=desa", "desa", "ogr")
    kec = QgsVectorLayer(f"{DATA / 'sleman_boundaries.gpkg'}|layername=kecamatan", "kecamatan", "ogr")
    project.addMapLayers([pop, desa, kec])
    info = QgsVectorLayerJoinInfo()
    info.setJoinLayer(pop)
    info.setJoinFieldName("kode_wil")
    info.setTargetFieldName("KDEPUM")
    info.setPrefix("pop_")
    info.setJoinFieldNamesSubset(["jml"])
    info.setUsingMemoryCache(True)
    desa.addJoin(info)
    total = sum(f["pop_jml"] for f in desa.getFeatures())

    for layer in (desa, kec):
        for method, label in ((1, "QGIS"), (2, "GEOS")):
            r = run("qgis:checkvalidity", INPUT_LAYER=layer, METHOD=method, VALID_OUTPUT="memory:", INVALID_OUTPUT="memory:", ERROR_OUTPUT="memory:")
            print(f"validity {layer.name()} ({label}): {r['VALID_COUNT']} valid, {r['INVALID_COUNT']} invalid, {r['ERROR_COUNT']} errors")

    from qgis.core import QgsApplication as A
    for name in ("qgis:checkvalidity", "native:fixgeometries", "native:reprojectlayer", "native:buffer", "native:dissolve", "native:clip",
                 "native:countpointsinpolygon", "native:joinattributesbylocation", "native:multiparttosingleparts", "native:centroids",
                 "native:extractbylocation", "native:intersection"):
        a = A.processingRegistry().algorithmById(name)
        print(f"tool {name}: '{a.displayName()}' in group '{a.group()}'")
    alg = A.processingRegistry().algorithmById("qgis:checkvalidity")
    method = next(d for d in alg.parameterDefinitions() if d.name() == "METHOD")
    print(f"Check validity, METHOD: options {method.options()}, default {method.defaultValue()}")
    r = run("qgis:checkvalidity", INPUT_LAYER=desa, VALID_OUTPUT="memory:", INVALID_OUTPUT="memory:", ERROR_OUTPUT="memory:")
    print(f"validity desa with the default method: {r['VALID_COUNT']} valid, {r['INVALID_COUNT']} invalid")
    for layer in (desa, kec):
        utm = run("native:reprojectlayer", INPUT=layer, TARGET_CRS=UTM)["OUTPUT"]
        r = run("qgis:checkvalidity", INPUT_LAYER=utm, METHOD=1, VALID_OUTPUT="memory:", INVALID_OUTPUT="memory:", ERROR_OUTPUT="memory:")
        print(f"validity {layer.name()} in EPSG:9489 (QGIS): {r['VALID_COUNT']} valid, {r['INVALID_COUNT']} invalid, {r['ERROR_COUNT']} errors")
    fixed = run("native:fixgeometries", INPUT=desa)["OUTPUT"]
    before = {f["KDEPUM"]: f.geometry() for f in desa.getFeatures()}
    changed = sum(1 for f in fixed.getFeatures() if not f.geometry().equals(before[f["KDEPUM"]]))
    print(f"Fix geometries on desa: {fixed.featureCount()} features, {changed} changed")

    facilities = QgsVectorLayer(f"{DATA / 'sleman_osm.gpkg'}|layername=facilities", "facilities", "ogr")
    hospitals = run("native:extractbyattribute", INPUT=facilities, FIELD="amenity", OPERATOR=0, VALUE="hospital")["OUTPUT"]
    names = Counter(f["name"] for f in hospitals.getFeatures())
    print(f"hospitals: {hospitals.featureCount()}; without a name {names.get(None, 0) + names.get('', 0)}; "
          f"names used twice or more: {[(n, c) for n, c in names.items() if n and c > 1]}")
    all_utm = run("native:reprojectlayer", INPUT=hospitals, TARGET_CRS=UTM)["OUTPUT"]
    near = run("native:buffer", INPUT=all_utm, DISTANCE=50, SEGMENTS=5, DISSOLVE=True)["OUTPUT"]
    parts = run("native:multiparttosingleparts", INPUT=near)["OUTPUT"]
    many = run("native:countpointsinpolygon", POLYGONS=parts, POINTS=all_utm, FIELD="n")["OUTPUT"]
    print(f"50 m buffers, dissolved, singleparts: {parts.featureCount()} groups; groups with 2 or more points: "
          f"{sum(1 for f in many.getFeatures() if f['n'] > 1)}")
    for f in all_utm.getFeatures():
        if f["osm_id"] in DUPLICATES:
            print(f"   removed as a duplicate: {f['osm_id']} {f['name']}")
    h_utm = run("native:extractbyexpression", INPUT=all_utm,
                EXPRESSION=f"\"osm_id\" NOT IN ({', '.join(repr(d) for d in DUPLICATES)})")["OUTPUT"]
    print(f"hospitals after removing duplicates: {h_utm.featureCount()}")
    from processing.core.ProcessingConfig import ProcessingConfig
    print(f"Processing setting FILTER_INVALID_GEOMETRIES default: {ProcessingConfig.settings['FILTER_INVALID_GEOMETRIES'].default} "
          f"options {ProcessingConfig.settings['FILTER_INVALID_GEOMETRIES'].options}")
    desa_utm = run("native:reprojectlayer", INPUT=desa, TARGET_CRS=UTM)["OUTPUT"]
    close = []
    pts = [(f["name"], f.geometry()) for f in h_utm.getFeatures()]
    for i, (n1, g1) in enumerate(pts):
        for n2, g2 in pts[i + 1:]:
            if g1.distance(g2) < 100:
                close.append((n1, n2, round(g1.distance(g2))))
    print(f"pairs of hospitals less than 100 m apart: {close}")

    wrong = run("native:buffer", INPUT=hospitals, DISTANCE=2000, SEGMENTS=5, DISSOLVE=False)["OUTPUT"]
    print(f"buffer 2000 on EPSG:4326 hospitals: extent {wrong.extent().toString(1)} (degrees)")
    small = run("native:buffer", INPUT=hospitals, DISTANCE=2, SEGMENTS=5, DISSOLVE=False)["OUTPUT"]
    print(f"buffer 2 on EPSG:4326 hospitals: extent {small.extent().toString(2)} (degrees)")

    buffers = run("native:buffer", INPUT=h_utm, DISTANCE=2000, SEGMENTS=5, DISSOLVE=False)["OUTPUT"]
    one = next(buffers.getFeatures()).geometry()
    print(f"buffers 2000 m on EPSG:9489: {buffers.featureCount()}, area of one {one.area() / 1e6:.4f} km2 (pi*4 = 12.5664)")
    print(f"sum of the areas of the buffers: {sum(f.geometry().area() for f in buffers.getFeatures()) / 1e6:.1f} km2")
    merged = run("native:dissolve", INPUT=buffers)["OUTPUT"]
    sleman = run("native:dissolve", INPUT=desa_utm)["OUTPUT"]
    sleman_area = next(sleman.getFeatures()).geometry().area() / 1e6
    clipped = run("native:clip", INPUT=merged, OVERLAY=sleman)["OUTPUT"]
    area = sum(f.geometry().area() for f in clipped.getFeatures()) / 1e6
    print(f"dissolved buffers: {next(merged.getFeatures()).geometry().area() / 1e6:.1f} km2, "
          f"{next(merged.getFeatures()).geometry().constGet().numGeometries() if next(merged.getFeatures()).geometry().isMultipart() else 1} parts; "
          f"clipped to Sleman {area:.1f} km2 of {sleman_area:.1f} km2 ({area / sleman_area * 100:.1f}%)")

    counted = run("native:countpointsinpolygon", POLYGONS=desa_utm, POINTS=h_utm, FIELD="hospitals")["OUTPUT"]
    counts = Counter(f["hospitals"] for f in counted.getFeatures())
    top = sorted(((f["hospitals"], f["WADMKD"], f["WADMKC"]) for f in counted.getFeatures()), reverse=True)[:4]
    print(f"count points in polygon: desa by number of hospitals {sorted(counts.items())}; sum {sum(k * v for k, v in counts.items())}; top {top}")

    joined = run("native:joinattributesbylocation", INPUT=desa_utm, JOIN=buffers, PREDICATE=[0], METHOD=0,
                 DISCARD_NONMATCHING=True, JOIN_FIELDS=["name"])["OUTPUT"]
    rows = list(joined.getFeatures())
    print(f"join desa x {buffers.featureCount()} buffers, one-to-many, intersects: {len(rows)} rows, {len({f['KDEPUM'] for f in rows})} desa; "
          f"sum of pop_jml over rows {sum(f['pop_jml'] for f in rows):,} (Sleman {total:,})")
    near = run("native:joinattributesbylocation", INPUT=desa_utm, JOIN=merged, PREDICATE=[0], METHOD=1,
               DISCARD_NONMATCHING=True)["OUTPUT"]
    print(f"desa that intersect the dissolved area: {near.featureCount()}, {sum(f['pop_jml'] for f in near.getFeatures()):,} people")
    cents = run("native:centroids", INPUT=desa_utm)["OUTPUT"]
    inside = run("native:extractbylocation", INPUT=cents, PREDICATE=[6], INTERSECT=merged)["OUTPUT"]
    print(f"desa whose centroid is within 2 km: {inside.featureCount()}, {sum(f['pop_jml'] for f in inside.getFeatures()):,} people "
          f"({sum(f['pop_jml'] for f in inside.getFeatures()) / total * 100:.1f}%)")
    pieces = run("native:intersection", INPUT=desa_utm, OVERLAY=merged, OVERLAY_FIELDS=["fid"])["OUTPUT"]
    full = {f["KDEPUM"]: f.geometry().area() for f in desa_utm.getFeatures()}
    share = sum(f["pop_jml"] * f.geometry().area() / full[f["KDEPUM"]] for f in pieces.getFeatures())
    print(f"people by area share (evenly spread in each desa): {share:,.0f} ({share / total * 100:.1f}%)")


main()
app.exitQgis()
