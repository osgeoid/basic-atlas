"""Measure what Chapter 5 says about the coordinate systems used in Indonesia.

  python-qgis.bat qgis/check_ch05.py

Prints, as QGIS 4.4 (PROJ) knows them: the names, units and areas of use of the EPSG codes of the chapter; how
far one corner of Sleman moves between DGN95, SRGI2013 and WGS 84; the UTM zones that cover Indonesia; the
parameters of TM-3 zone 49.1; and the area of a desa by the expressions of the field calculator. The numbers are
in the ledger.
"""
from pathlib import Path

from qgis.core import (QgsApplication, QgsCoordinateReferenceSystem, QgsCoordinateTransform, QgsDistanceArea, QgsExpression,
                       QgsExpressionContext, QgsExpressionContextUtils, QgsPointXY, QgsProject, QgsVectorLayer)

ROOT = Path(__file__).resolve().parents[1]
app = QgsApplication([], False)
app.initQgis()
CTX = QgsProject.instance().transformContext()
CODES = ["EPSG:4326", "EPSG:9470", "EPSG:9489", "EPSG:11279", "EPSG:4755", "EPSG:23879", "EPSG:23839", "EPSG:23835",
         "EPSG:32749", "EPSG:32748", "EPSG:4211"]


def crs(code):
    return QgsCoordinateReferenceSystem(code)


def main():
    for code in CODES:
        c = crs(code)
        if not c.isValid():
            print(f"{code}: not known to this QGIS")
            continue
        b = c.bounds()
        print(f"{code}: {c.description()} | {'geographic' if c.isGeographic() else 'projected'} | {c.mapUnits().name} | "
              f"{b.xMinimum():.1f} to {b.xMaximum():.1f} E, {b.yMinimum():.1f} to {b.yMaximum():.1f} N")
    print("TM-3 zone 49.1:", crs("EPSG:23835").toProj())

    corner = QgsPointXY(110.3075, -7.7897)                     # first corner of the first desa (Chapter 4)
    d = QgsDistanceArea()
    d.setSourceCrs(crs("EPSG:4326"), CTX)
    d.setEllipsoid("EPSG:7030")
    for source, target in (("EPSG:4755", "EPSG:9470"), ("EPSG:4326", "EPSG:9470"), ("EPSG:4211", "EPSG:9470")):
        t = QgsCoordinateTransform(crs(source), crs(target), CTX)
        moved = t.transform(corner)
        print(f"{source} -> {target}: the same numbers mean a place {d.measureLine(corner, moved):.2f} m apart; "
              f"operation: {t.coordinateOperation() or 'default'}")
    for a, b in (("EPSG:32749", "EPSG:9489"), ("EPSG:32749", "EPSG:23879"), ("EPSG:32749", "EPSG:32748")):
        pa = QgsCoordinateTransform(crs("EPSG:4326"), crs(a), CTX).transform(corner)
        pb = QgsCoordinateTransform(crs("EPSG:4326"), crs(b), CTX).transform(corner)
        print(f"corner in {a}: {pa.x():.1f}, {pa.y():.1f} | in {b}: {pb.x():.1f}, {pb.y():.1f}")

    world = QgsVectorLayer(str(Path(QgsApplication.pkgDataPath()) / "resources" / "data" / "world_map.gpkg") + "|layername=countries", "w", "ogr")
    indonesia = next(f for f in world.getFeatures() if f["NAME"] == "Indonesia").geometry().boundingBox()
    zones = range(int((indonesia.xMinimum() + 180) // 6) + 1, int((indonesia.xMaximum() + 180) // 6) + 2)
    print(f"Indonesia on the world map: {indonesia.xMinimum():.2f} to {indonesia.xMaximum():.2f} E, "
          f"{indonesia.yMinimum():.2f} to {indonesia.yMaximum():.2f} N; UTM zones {zones.start} to {zones.stop - 1}")

    desa = QgsVectorLayer(f"{ROOT / 'sample-data' / 'sleman_boundaries.gpkg'}|layername=desa", "desa", "ogr")
    project = QgsProject.instance()
    project.setCrs(crs("EPSG:9489"))
    project.setEllipsoid("EPSG:7030")
    project.addMapLayer(desa)
    context = QgsExpressionContext(QgsExpressionContextUtils.globalProjectLayerScopes(desa))
    expressions = ["area($geometry)", "$area", "area(transform($geometry, 'EPSG:4326', 'EPSG:9489'))",
                   "area(transform($geometry, 'EPSG:4326', 'EPSG:32748'))", "\"LUASWH\"", "\"SHAPE_Area\""]
    first = next(desa.getFeatures())
    print("first desa:", first["WADMKD"])
    sums = {e: 0.0 for e in expressions}
    for f in desa.getFeatures():
        context.setFeature(f)
        for e in expressions:
            value = QgsExpression(e).evaluate(context)
            sums[e] += value
            if f.id() == first.id():
                print(f"  {e}: {value}")
    for e, total in sums.items():
        print(f"sum of {e}: {total:,.6f}")


main()
app.exitQgis()
