"""Measure what Chapter 12 says about drawing on the 1944 sheet and about form defaults.

  python-qgis.bat qgis/check_ch12.py

Uses the same vertices and points as `qgis/shots_ch12.py` (read off the georeferenced sheet of Chapter 11, in
EPSG:9489). Prints how far the first vertex of the Decauville line lies from the railway it is snapped to, the
length of the line as `$length` gives it, the desa each point falls in by the default expression of the form, and how
many categories free-typed values make. The numbers are in the ledger.
"""
from pathlib import Path

from qgis.core import (QgsApplication, QgsCoordinateReferenceSystem, QgsCoordinateTransform, QgsDistanceArea,
                       QgsExpression, QgsExpressionContext, QgsExpressionContextUtils, QgsFeature, QgsField,
                       QgsGeometry, QgsPointXY, QgsProject, QgsVectorLayer)
from qgis.PyQt.QtCore import QMetaType

ROOT = Path(__file__).resolve().parents[1]
SAMPLE = ROOT / "sample-data"

# Read by eye off the georeferenced sheet near Maguwoharjo (EPSG:9489)
DECAUVILLE = [(437303.6, 9139357.1), (437292.9, 9139171.4), (437275.0, 9138885.7), (437253.6, 9138600.0), (437228.6, 9138314.3)]
PLACES = [("Kembang", (437500.0, 9139725.0)), ("Nanggoelan", (437464.0, 9140154.0)), ("Tandjoengtirto", (439428.6, 9140564.3))]
DESA_DEFAULT = "array_first(overlay_within('desa', \"WADMKD\"))"

app = QgsApplication([], False)
app.initQgis()


def main():
    project = QgsProject.instance()
    project.setCrs(QgsCoordinateReferenceSystem("EPSG:9489"))
    project.setEllipsoid("EPSG:7030")
    desa = QgsVectorLayer(f"{SAMPLE / 'sleman_boundaries.gpkg'}|layername=desa", "desa", "ogr")
    rail = QgsVectorLayer(f"{SAMPLE / 'sleman_osm.gpkg'}|layername=railways", "railways", "ogr")
    project.addMapLayers([desa, rail])

    to_map = QgsCoordinateTransform(rail.crs(), project.crs(), project)
    start = QgsGeometry.fromPointXY(QgsPointXY(*DECAUVILLE[0]))
    best = None
    for f in rail.getFeatures():
        g = QgsGeometry(f.geometry())
        g.transform(to_map)
        d = g.distance(start)
        if best is None or d < best[0]:
            best = (d, g.nearestPoint(start).asPoint())
    print(f"first vertex to the railway: {best[0]:.1f} m; snapped to {best[1].x():.1f}, {best[1].y():.1f}")

    line = QgsGeometry.fromPolylineXY([best[1]] + [QgsPointXY(*p) for p in DECAUVILLE[1:]])
    da = QgsDistanceArea()
    da.setSourceCrs(project.crs(), project.transformContext())
    da.setEllipsoid(project.ellipsoid())
    feature = QgsFeature()
    feature.setGeometry(line)
    context = QgsExpressionContext(QgsExpressionContextUtils.globalProjectLayerScopes(None))
    context.setFeature(feature)
    expression = QgsExpression("round($length)")
    expression.setGeomCalculator(da)
    expression.setDistanceUnits(project.distanceUnits())
    print(f"Decauville line: {len(DECAUVILLE)} vertices; round($length) = {expression.evaluate(context)}; "
          f"planar length {line.length():.1f} m")

    points = QgsVectorLayer("Point?crs=EPSG:9489", "places_1941", "memory")
    points.dataProvider().addAttributes([QgsField("name_map", QMetaType.Type.QString)])
    points.updateFields()
    for name, (x, y) in PLACES:
        f = QgsFeature(points.fields())
        f["name_map"] = name
        f.setGeometry(QgsGeometry.fromPointXY(QgsPointXY(x, y)))
        context = QgsExpressionContext(QgsExpressionContextUtils.globalProjectLayerScopes(points))
        context.setFeature(f)
        print(f"   {name}: desa by default expression = {QgsExpression(DESA_DEFAULT).evaluate(context)}")

    kinds = QgsVectorLayer("Point?crs=EPSG:9489&field=kind:string", "typed", "memory")
    for value in ("kampung", "Kampung", "kampung ", "plantation", "kampung"):
        f = QgsFeature(kinds.fields())
        f["kind"] = value
        kinds.dataProvider().addFeature(f)
    print(f"free-typed kinds: 5 rows, unique values {sorted(repr(v) for v in kinds.uniqueValues(0))}")


main()
app.exitQgis()
