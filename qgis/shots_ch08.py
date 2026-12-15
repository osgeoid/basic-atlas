"""Screenshots of Chapter 8: the crowded desa selected by expression, the Statistics panel, the Select by location
tool, the desa without a hospital, and the table of Statistics by categories.
Run with: python qgis/shoot.py ch08
"""
import os
import shutil
import sys
from pathlib import Path

sys.path.insert(0, os.environ["SHOT_LIB"])
from qgis.core import (Qgis, QgsField, QgsProcessingFeatureSourceDefinition, QgsProject, QgsRectangle,  # noqa: E402
                       QgsVectorLayer, QgsVectorLayerJoinInfo)
from qgis.PyQt.QtCore import QMetaType, Qt  # noqa: E402
from qgis.PyQt.QtGui import QColor  # noqa: E402
from qgis.PyQt.QtWidgets import QApplication, QDockWidget, QLabel, QWidget  # noqa: E402
from qgis.utils import iface  # noqa: E402

import shotlib as s  # noqa: E402

SAMPLE = Path(os.environ["SHOT_LIB"]).parent / "sample-data"
HOME = s.WORK / "atlas-sleman"
DATA = HOME / "data"
SLEMAN = QgsRectangle(110.20, -7.84, 110.56, -7.53)
notes = []
s.tables = []


def colour(layer, fill, line, width=0.26):
    symbol = layer.renderer().symbol()
    if layer.geometryType() == Qgis.GeometryType.Polygon:
        symbol.symbolLayer(0).setFillColor(QColor(fill))
        symbol.symbolLayer(0).setStrokeColor(QColor(line))
        symbol.symbolLayer(0).setStrokeWidth(width)
    else:
        symbol.setColor(QColor(line))
        symbol.setSize(width)
    layer.triggerRepaint()
    iface.layerTreeView().refreshLayerSymbology(layer.id())


def folder():
    import processing
    DATA.mkdir(parents=True)
    for name in ("sleman_boundaries.gpkg", "sleman_osm.gpkg", "sleman_population_2025.csv"):
        shutil.copy(SAMPLE / name, DATA)
    iface.messageBar().clearWidgets()
    iface.newProject()
    mapping = [{"expression": f'"{n}"', "name": n, "type": t, "length": length, "precision": 0}
               for n, t, length in (("kode_wil", 10, 13), ("kal_kel", 10, 40), ("kec_kapn", 10, 40), ("l", 2, 0), ("p", 2, 0), ("jml", 2, 0))]
    csv = QgsVectorLayer(str(DATA / "sleman_population_2025.csv"), "csv", "ogr")
    processing.run("native:refactorfields", {"INPUT": csv, "FIELDS_MAPPING": mapping, "OUTPUT": str(DATA / "population_2025.gpkg")})
    s.pop = iface.addVectorLayer(str(DATA / "population_2025.gpkg"), "population_2025", "ogr")
    colour(iface.addVectorLayer(f"{DATA / 'sleman_boundaries.gpkg'}|layername=kecamatan", "kecamatan", "ogr"), "#e3ead2", "#6f8f4e", 0.5)
    s.desa = iface.addVectorLayer(f"{DATA / 'sleman_boundaries.gpkg'}|layername=desa", "desa", "ogr")
    colour(s.desa, "#fbe9c6", "#c08a2d", 0.2)
    info = QgsVectorLayerJoinInfo()
    info.setJoinLayer(s.pop)
    info.setJoinFieldName("kode_wil")
    info.setTargetFieldName("KDEPUM")
    info.setPrefix("pop_")
    info.setJoinFieldNamesSubset(["l", "p", "jml"])
    info.setUsingMemoryCache(True)
    s.desa.addJoin(info)
    s.desa.addExpressionField('"pop_jml" / "LUASWH"', QgsField("kepadatan", QMetaType.Type.Double))
    s.fac = iface.addVectorLayer(f"{DATA / 'sleman_osm.gpkg'}|layername=facilities", "facilities", "ogr")
    colour(s.fac, None, "#2a5d9f", 1.2)
    s.fac.setSubsetString("\"amenity\" = 'hospital'")      # in the picture only hospitals, so the dots can be read
    iface.setActiveLayer(s.desa)


def zoom():
    iface.mapCanvas().setExtent(SLEMAN)
    iface.mapCanvas().refresh()


def crowded():
    s.desa.selectByExpression('"kepadatan" > 3000')
    notes.append(f"selected by expression: {s.desa.selectedFeatureCount()}")
    iface.mapCanvas().refresh()


def canvas(name):
    def step():
        s.snap(name, iface.mapCanvas())
    step.__name__ = "canvas_" + name.replace("-", "_")
    return step


def statistics():
    iface.setActiveLayer(s.desa)
    action = next((a for a in iface.mainWindow().findChildren(type(iface.actionOpenFieldCalculator())) if a.text().replace("&", "") == "Show Statistical Summary"), None)
    notes.append(f"Show Statistical Summary action found: {action is not None}")
    if action and not action.isChecked():
        action.trigger()
    dock = next(w for w in iface.mainWindow().findChildren(QDockWidget) if w.metaObject().className() == "QgsStatisticalSummaryDockWidget")
    dock.show()
    s.stats = dock
    from qgis.gui import QgsFieldExpressionWidget
    from qgis.PyQt import sip
    from qgis.gui import QgsMapLayerComboBox
    combo = sip.cast(next(w for w in dock.findChildren(QWidget) if w.metaObject().className() == "QgsMapLayerComboBox"), QgsMapLayerComboBox)
    combo.setLayer(s.desa)
    dock.setFloating(True)
    dock.resize(380, 470)
    field = next(w for w in dock.findChildren(QWidget) if w.metaObject().className() == "QgsFieldExpressionWidget")
    sip.cast(field, QgsFieldExpressionWidget).setField("kepadatan")
    notes.append(f"statistics dock title: '{dock.windowTitle()}'")


def statistics_picture():
    dock = s.stats
    from qgis.PyQt.QtWidgets import QAbstractButton, QTableWidget
    for _ in range(10):
        QApplication.processEvents()
    tables = [t for t in dock.findChildren(QTableWidget) if t.isVisible()]
    rows = []
    for t in tables:
        rows += [f"{t.item(r, 0).text()}={t.item(r, 1).text()}" for r in range(t.rowCount()) if t.item(r, 0) and t.item(r, 1)]
    boxes = [f"{b.text()}={b.isChecked()}" for b in dock.findChildren(QAbstractButton) if b.isVisible() and b.text()]
    notes.append("statistics: " + " | ".join(rows) + " || " + " | ".join(boxes))
    s.snap("08-statistics", dock)


def location_open():
    import processing
    s.desa.removeSelection()
    s.fac.selectAll()
    s.loc = processing.createAlgorithmDialog("native:selectbylocation", {
        "INPUT": s.desa, "PREDICATE": [1],
        "INTERSECT": QgsProcessingFeatureSourceDefinition(s.fac.id(), selectedFeaturesOnly=True), "METHOD": 0})
    s.loc.show()
    s.loc.resize(980, 600)
    notes.append(f"select by location dialog: '{s.loc.windowTitle()}'; labels " + " | ".join(sorted({w.text() for w in s.loc.findChildren(QLabel) if w.isVisible() and w.text() and len(w.text()) < 60})))


def location_picture():
    s.loc.grab().save(str(s.OUT / "08-select-location.png"))
    s.loc.close()


def location_run():
    import processing
    processing.run("native:selectbylocation", {
        "INPUT": s.desa, "PREDICATE": [1],
        "INTERSECT": QgsProcessingFeatureSourceDefinition(s.fac.id(), selectedFeaturesOnly=True), "METHOD": 0})
    with_h = s.desa.selectedFeatureCount()
    s.desa.invertSelection()
    s.fac.removeSelection()
    notes.append(f"desa with a hospital {with_h}; after invert {s.desa.selectedFeatureCount()}")
    iface.mapCanvas().refresh()


def by_kecamatan():
    import processing
    s.desa.removeSelection()
    out = processing.run("qgis:statisticsbycategories", {"INPUT": s.desa, "VALUES_FIELD_NAME": "pop_jml",
                                                          "CATEGORIES_FIELD_NAME": ["WADMKC"], "OUTPUT": "memory:"})["OUTPUT"]
    out.setName("Statistics by category")
    QgsProject.instance().addMapLayer(out)
    s.out = out
    config = out.attributeTableConfig()
    keep = ["WADMKC", "count", "sum", "mean", "min", "max"]
    columns = config.columns()
    for c in columns:
        c.hidden = c.name not in keep
    columns.sort(key=lambda c: keep.index(c.name) if c.name in keep else 99)
    config.setColumns(columns)
    out.setAttributeTableConfig(config)
    dialog = iface.showAttributeTable(out)
    s.tables = [dialog]
    from qgis.gui import QgsDualView
    from qgis.PyQt import sip
    view = sip.cast(next(w for w in dialog.findChildren(QWidget) if w.metaObject().className() == "QgsDualView"), QgsDualView)
    view.setSortExpression('"sum"', Qt.SortOrder.DescendingOrder)


def by_kecamatan_picture():
    for _ in range(5):
        QApplication.processEvents()
    s.tables[0].grab().save(str(s.OUT / "08-by-kecamatan.png"))
    s.tables[0].close()


def write_notes():
    (s.OUT / "ch08-checks.txt").write_text("\n".join(notes) + "\n", encoding="utf-8")


s.run("ch08", [s.light, folder, zoom, crowded, canvas("08-crowded"), statistics, statistics_picture,
               location_open, location_picture, location_run, canvas("08-no-hospital"),
               by_kecamatan, by_kecamatan_picture, write_notes])
