"""Measure what Chapter 4 says about coordinate reference systems.

  python-qgis.bat qgis/check_ch04.py

Prints: the extent of Sleman in degrees, minutes and seconds; the length of one degree at Sleman; the areas of
Greenland and Indonesia on the ellipsoid and as drawn in three map projections; and what a buffer of 500 does to
the desa while they are in degrees, and after they are reprojected to UTM zone 49S. The numbers are in the ledger.
"""
from pathlib import Path

from qgis.core import (QgsApplication, QgsCoordinateReferenceSystem, QgsCoordinateTransform, QgsDistanceArea, QgsProject,
                       QgsUnitTypes, QgsVectorLayer)

ROOT = Path(__file__).resolve().parents[1]
app = QgsApplication([], False)
app.initQgis()
import sys  # noqa: E402

sys.path.append(str(Path(QgsApplication.pkgDataPath()) / "python" / "plugins"))
import processing  # noqa: E402
from processing.core.Processing import Processing  # noqa: E402

Processing.initialize()
CTX = QgsProject.instance().transformContext()
WGS84 = QgsCoordinateReferenceSystem("EPSG:4326")


def dms(value, positive, negative):
    sign = positive if value >= 0 else negative
    value = abs(value)
    d = int(value)
    m = int((value - d) * 60)
    s = (value - d - m / 60) * 3600
    return f"{d}°{m:02d}'{s:04.1f}\" {sign}"


def main():
    desa = QgsVectorLayer(f"{ROOT / 'sample-data' / 'sleman_boundaries.gpkg'}|layername=desa", "desa", "ogr")
    e = desa.extent()
    print("extent of Sleman:", dms(e.yMaximum(), "N", "S"), "to", dms(e.yMinimum(), "N", "S"), "|",
          dms(e.xMinimum(), "E", "W"), "to", dms(e.xMaximum(), "E", "W"))
    for label, text in (("BPS north", -(7 + 34 / 60)), ("BPS south", -(7 + 47 / 60)), ("BPS west", 110 + 13 / 60), ("BPS east", 110 + 33 / 60)):
        print(f"  {label}: {text:.4f}")

    d = QgsDistanceArea()
    d.setSourceCrs(WGS84, CTX)
    d.setEllipsoid("EPSG:7030")
    lat = (e.yMinimum() + e.yMaximum()) / 2
    from qgis.core import QgsPointXY
    lon = (e.xMinimum() + e.xMaximum()) / 2
    print(f"one degree at {lat:.2f}: east-west {d.measureLine(QgsPointXY(lon, lat), QgsPointXY(lon + 1, lat)) / 1000:.1f} km, "
          f"north-south {d.measureLine(QgsPointXY(lon, lat - 0.5), QgsPointXY(lon, lat + 0.5)) / 1000:.1f} km")
    print("north to south of Sleman:", f"{d.measureLine(QgsPointXY(lon, e.yMinimum()), QgsPointXY(lon, e.yMaximum())) / 1000:.1f} km;",
          "west to east:", f"{d.measureLine(QgsPointXY(e.xMinimum(), lat), QgsPointXY(e.xMaximum(), lat)) / 1000:.1f} km")

    # Greenland and Indonesia on the world map of QGIS (Chapter 1)
    world_file = Path(QgsApplication.pkgDataPath()) / "resources" / "data" / "world_map.gpkg"
    world = QgsVectorLayer(f"{world_file}|layername=countries", "world", "ogr")
    if not world.isValid():
        world = QgsVectorLayer(str(world_file), "world", "ogr")
    names = [f.name() for f in world.fields()]
    name_field = next(n for n in ("NAME", "name", "ADMIN", "NAME_EN") if n in names)
    print("world map:", world.featureCount(), "features; name field", name_field, "; crs", world.crs().authid())
    for target in ("Greenland", "Indonesia"):
        feature = next(f for f in world.getFeatures() if f[name_field] == target)
        geometry = feature.geometry()
        line = f"{target}: ellipsoid {d.measureArea(geometry) / 1e6:,.0f} km2"
        for code in ("EPSG:3857", "EPSG:8857"):
            g = type(geometry)(geometry)
            g.transform(QgsCoordinateTransform(world.crs(), QgsCoordinateReferenceSystem(code), CTX))
            line += f"; drawn in {code}: {g.area() / 1e6:,.0f} km2"
        line += f"; in square degrees: {geometry.area():.1f}"
        print(line)

    # The mistake: a buffer of 500 on a layer in degrees
    out = processing.run("native:buffer", {"INPUT": desa, "DISTANCE": 500, "SEGMENTS": 5, "DISSOLVE": True, "OUTPUT": "memory:"})["OUTPUT"]
    b = out.extent()
    print(f"buffer 500 on desa in EPSG:4326: extent {b.xMinimum():.1f} to {b.xMaximum():.1f} E, {b.yMinimum():.1f} to {b.yMaximum():.1f} N")
    print("  distance unit of the layer:", QgsUnitTypes.toString(desa.crs().mapUnits()))
    utm = processing.run("native:reprojectlayer", {"INPUT": desa, "TARGET_CRS": "EPSG:32749", "OUTPUT": "memory:"})["OUTPUT"]
    out = processing.run("native:buffer", {"INPUT": utm, "DISTANCE": 500, "SEGMENTS": 5, "DISSOLVE": True, "OUTPUT": "memory:"})["OUTPUT"]
    whole = next(utm.getFeatures()).geometry()
    for f in utm.getFeatures():
        whole = whole.combine(f.geometry())
    grown = next(out.getFeatures()).geometry().area() / 1e6
    print(f"buffer 500 on desa in EPSG:32749: {grown:.1f} km2 against {whole.area() / 1e6:.1f} km2 of Sleman; unit {QgsUnitTypes.toString(utm.crs().mapUnits())}")
    print("  first desa corner in EPSG:4326:", desa.getFeature(1).geometry().vertexAt(0).asWkt(4),
          "| in EPSG:32749:", utm.getFeature(1).geometry().vertexAt(0).asWkt(1))

    # The zone itself
    zone = QgsCoordinateReferenceSystem("EPSG:32749")
    t = QgsCoordinateTransform(WGS84, zone, CTX)
    for lon, lat in ((111, 0), (111, -7.69), (108, -7.69), (114, -7.69)):
        q = t.transform(QgsPointXY(lon, lat))
        print(f"EPSG:32749 at {lon} E, {lat} N: easting {q.x():,.0f}, northing {q.y():,.0f}")
    b = zone.bounds()
    print(f"EPSG:32749 area of use: {b.xMinimum()} to {b.xMaximum()} E, {b.yMinimum()} to {b.yMaximum()} N; {zone.description()}")

    from qgis.core import QgsRasterLayer
    osm = QgsRasterLayer("type=xyz&url=https://tile.openstreetmap.org/{z}/{x}/{y}.png&zmax=19&zmin=0", "osm", "wms")
    print("OpenStreetMap XYZ layer:", osm.crs().authid())


main()
app.exitQgis()
