"""Screenshots of Chapter 10: kecamatan labels over the density map, the Labels page, roads drawn by rules at two
scales, the rule-based Symbology page, the Browser with XYZ Tiles, and two basemaps (OpenStreetMap tiles and the
Rupabumi map service of BIG). Needs the internet. Run with: python qgis/shoot.py ch10
"""
import os
import shutil
import sys
from pathlib import Path

sys.path.insert(0, os.environ["SHOT_LIB"])
from qgis.core import (QgsApplication, QgsField, QgsGraduatedSymbolRenderer, QgsLineSymbol, QgsPalLayerSettings,  # noqa: E402
                       QgsProject, QgsRasterLayer, QgsRectangle, QgsRuleBasedRenderer, QgsStyle, QgsSymbol,
                       QgsTextBufferSettings, QgsTextFormat, QgsVectorLayer, QgsVectorLayerJoinInfo,
                       QgsVectorLayerSimpleLabeling)
from qgis.PyQt.QtCore import QMetaType  # noqa: E402
from qgis.PyQt.QtGui import QColor, QFont  # noqa: E402
from qgis.PyQt.QtWidgets import QDockWidget, QLabel, QTreeView  # noqa: E402
from qgis.utils import iface  # noqa: E402

import shotlib as s  # noqa: E402

SAMPLE = Path(os.environ["SHOT_LIB"]).parent / "sample-data"
HOME = s.WORK / "atlas-sleman"
DATA = HOME / "data"
SLEMAN = QgsRectangle(110.20, -7.84, 110.56, -7.53)
CLOSE = QgsRectangle(110.375, -7.775, 110.415, -7.748)
RBI = "https://geoservices.big.go.id/rbi/rest/services/BASEMAP/Rupabumi_Indonesia/MapServer"
notes = []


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
    s.desa = iface.addVectorLayer(f"{DATA / 'sleman_boundaries.gpkg'}|layername=desa", "desa", "ogr")
    info = QgsVectorLayerJoinInfo()
    info.setJoinLayer(s.pop)
    info.setJoinFieldName("kode_wil")
    info.setTargetFieldName("KDEPUM")
    info.setPrefix("pop_")
    info.setJoinFieldNamesSubset(["jml"])
    info.setUsingMemoryCache(True)
    s.desa.addJoin(info)
    s.desa.addExpressionField('"pop_jml" / "LUASWH"', QgsField("kepadatan", QMetaType.Type.Double))
    renderer = QgsGraduatedSymbolRenderer("kepadatan")
    symbol = QgsSymbol.defaultSymbol(s.desa.geometryType())
    symbol.symbolLayer(0).setStrokeColor(QColor("#ffffff"))
    symbol.symbolLayer(0).setStrokeWidth(0.15)
    renderer.setSourceSymbol(symbol)
    renderer.setClassificationMethod(QgsApplication.classificationMethodRegistry().method("Jenks"))
    renderer.updateClasses(s.desa, 5)
    renderer.updateColorRamp(QgsStyle.defaultStyle().colorRamp("OrRd"))
    s.desa.setRenderer(renderer)
    s.roads = iface.addVectorLayer(f"{DATA / 'sleman_osm.gpkg'}|layername=roads", "roads", "ogr")
    s.roads.setRenderer(rules())
    s.kec = iface.addVectorLayer(f"{DATA / 'sleman_boundaries.gpkg'}|layername=kecamatan", "kecamatan", "ogr")
    fill = s.kec.renderer().symbol().symbolLayer(0)
    fill.setFillColor(QColor(0, 0, 0, 0))
    fill.setStrokeColor(QColor("#3d3d3d"))
    fill.setStrokeWidth(0.5)
    QgsProject.instance().layerTreeRoot().findLayer(s.roads.id()).setItemVisibilityChecked(False)
    iface.setActiveLayer(s.kec)


def rules():
    root = QgsRuleBasedRenderer.Rule(None)
    spec = [("Main roads", "\"highway\" IN ('trunk', 'trunk_link', 'primary', 'primary_link')", "#b2182b", 0.9, 0),
            ("Secondary and tertiary", "\"highway\" IN ('secondary', 'secondary_link', 'tertiary', 'tertiary_link')", "#e08a2c", 0.6, 0),
            ("Small roads", "\"highway\" IN ('residential', 'unclassified')", "#8c8c8c", 0.25, 25000)]
    for label, expression, colour, width, zoomed_out in spec:
        symbol = QgsLineSymbol.createSimple({"line_color": colour, "line_width": str(width)})
        root.appendChild(QgsRuleBasedRenderer.Rule(symbol, 0, zoomed_out, expression, label))
    return QgsRuleBasedRenderer(root)


def labels():
    settings = QgsPalLayerSettings()
    settings.fieldName = "WADMKC"
    text = QgsTextFormat()
    font = QFont()
    font.setBold(True)
    text.setFont(font)
    text.setSize(9)
    text.setColor(QColor("#1f1f1f"))
    buffer = QgsTextBufferSettings()
    buffer.setEnabled(True)
    buffer.setSize(1)
    buffer.setColor(QColor("#ffffff"))
    text.setBuffer(buffer)
    settings.setFormat(text)
    s.kec.setLabeling(QgsVectorLayerSimpleLabeling(settings))
    s.kec.setLabelsEnabled(True)
    s.kec.triggerRepaint()


def extent(rect):
    def step():
        iface.mapCanvas().setExtent(rect)
        iface.mapCanvas().refresh()
    step.__name__ = f"extent_{int(rect.width() * 1000)}"
    return step


def canvas(name):
    def step():
        iface.mapCanvas().refresh()
        s.snap(name, iface.mapCanvas())
        notes.append(f"{name}: scale 1:{iface.mapCanvas().scale():,.0f}")
    step.__name__ = "canvas_" + name.replace("-", "_")
    return step


def page(name, layer_attr, page_name):
    def step():
        def look(dialog):
            dialog.resize(1000, 700)
            notes.append(f"{name} labels: " + " | ".join(sorted({w.text() for w in dialog.findChildren(QLabel) if w.isVisible() and w.text() and len(w.text()) < 40})))
        s.snap_dialog(name, lambda: iface.showLayerProperties(getattr(s, layer_attr), page_name), look)
    step.__name__ = "page_" + name.replace("-", "_")
    return step


def roads_on():
    QgsProject.instance().layerTreeRoot().findLayer(s.roads.id()).setItemVisibilityChecked(True)
    QgsProject.instance().layerTreeRoot().findLayer(s.desa.id()).setItemVisibilityChecked(False)
    s.kec.setLabelsEnabled(False)


def browser_xyz():
    dock = s.window().findChild(QDockWidget, "Browser")
    view = next(v for v in dock.findChildren(QTreeView) if v.isVisible())
    model = view.model()
    rows = [model.index(r, 0) for r in range(model.rowCount())]
    names = [i.data() for i in rows]
    notes.append("browser roots: " + " | ".join(str(n) for n in names))
    xyz = next((i for i in rows if str(i.data()).startswith("XYZ")), None)
    if xyz is not None:
        view.expand(xyz)
        s.xyz_index = xyz


def browser_xyz_picture():
    dock = s.window().findChild(QDockWidget, "Browser")
    view = next(v for v in dock.findChildren(QTreeView) if v.isVisible())
    model = view.model()
    if getattr(s, "xyz_index", None) is not None:
        idx = s.xyz_index
        notes.append("XYZ Tiles children: " + " | ".join(str(model.index(r, 0, idx).data()) for r in range(model.rowCount(idx))))
        view.scrollTo(idx)
    s.snap("10-browser-xyz", dock)


def osm_basemap():
    QgsProject.instance().layerTreeRoot().findLayer(s.roads.id()).setItemVisibilityChecked(False)
    s.osm = QgsRasterLayer("type=xyz&url=https://tile.openstreetmap.org/{z}/{x}/{y}.png&zmax=19&zmin=0", "OpenStreetMap", "wms")
    QgsProject.instance().addMapLayer(s.osm, False)
    QgsProject.instance().layerTreeRoot().addLayer(s.osm)
    s.kec.setLabelsEnabled(True)
    notes.append(f"OpenStreetMap layer: valid {s.osm.isValid()}, {s.osm.crs().authid()}")


def rbi_basemap():
    QgsProject.instance().layerTreeRoot().findLayer(s.osm.id()).setItemVisibilityChecked(False)
    s.rbi = QgsRasterLayer(f"crs='EPSG:3857' format='PNG32' layer='' url='{RBI}'", "Rupabumi Indonesia", "arcgismapserver")
    QgsProject.instance().addMapLayer(s.rbi, False)
    QgsProject.instance().layerTreeRoot().addLayer(s.rbi)
    notes.append(f"Rupabumi layer: valid {s.rbi.isValid()}, {s.rbi.crs().authid()}")


def wait():
    """Tiles arrive over the network; give them time before the picture."""
    import time
    from qgis.PyQt.QtWidgets import QApplication
    for _ in range(40):
        QApplication.processEvents()
        time.sleep(0.25)


def write_notes():
    (s.OUT / "ch10-checks.txt").write_text("\n".join(notes) + "\n", encoding="utf-8")


s.run("ch10", [s.light, folder, extent(SLEMAN), labels, canvas("10-labels"), page("10-label-page", "kec", "mOptsPage_Labels"),
               roads_on, extent(SLEMAN), canvas("10-roads-far"), extent(CLOSE), canvas("10-roads-near"),
               page("10-rules-page", "roads", "mOptsPage_Style"), browser_xyz, browser_xyz_picture,
               osm_basemap, extent(CLOSE), wait, wait, canvas("10-osm"), rbi_basemap, wait, wait, canvas("10-rbi"), write_notes])
