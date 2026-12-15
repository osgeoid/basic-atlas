"""Screenshots of Chapter 9: desa by boundary status (categorized), density in five classes by three methods, the
Symbology page of a graduated layer, and the map of counts. Run with: python qgis/shoot.py ch09
"""
import os
import shutil
import sys
from pathlib import Path

sys.path.insert(0, os.environ["SHOT_LIB"])
from qgis.core import (QgsApplication, QgsCategorizedSymbolRenderer, QgsField, QgsGraduatedSymbolRenderer,  # noqa: E402
                       QgsRendererCategory, QgsRectangle, QgsStyle, QgsSymbol, QgsVectorLayer, QgsVectorLayerJoinInfo)
from qgis.PyQt.QtCore import QMetaType  # noqa: E402
from qgis.PyQt.QtGui import QColor  # noqa: E402
from qgis.PyQt.QtWidgets import QLabel  # noqa: E402
from qgis.utils import iface  # noqa: E402

import shotlib as s  # noqa: E402

SAMPLE = Path(os.environ["SHOT_LIB"]).parent / "sample-data"
HOME = s.WORK / "atlas-sleman"
DATA = HOME / "data"
SLEMAN = QgsRectangle(110.20, -7.84, 110.56, -7.53)
RAMP = "OrRd"
notes = []


def folder():
    import processing
    DATA.mkdir(parents=True)
    for name in ("sleman_boundaries.gpkg", "sleman_population_2025.csv"):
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
    info.setJoinFieldNamesSubset(["l", "p", "jml"])
    info.setUsingMemoryCache(True)
    s.desa.addJoin(info)
    s.desa.addExpressionField('"pop_jml" / "LUASWH"', QgsField("kepadatan", QMetaType.Type.Double))
    kec = iface.addVectorLayer(f"{DATA / 'sleman_boundaries.gpkg'}|layername=kecamatan", "kecamatan", "ogr")
    fill = kec.renderer().symbol().symbolLayer(0)
    fill.setFillColor(QColor(0, 0, 0, 0))
    fill.setStrokeColor(QColor("#3d3d3d"))
    fill.setStrokeWidth(0.5)
    iface.setActiveLayer(s.desa)


def zoom():
    iface.mapCanvas().setExtent(SLEMAN)
    iface.mapCanvas().refresh()


def outline(symbol):
    symbol.symbolLayer(0).setStrokeColor(QColor("#ffffff"))
    symbol.symbolLayer(0).setStrokeWidth(0.15)
    return symbol


def categorized():
    colours = {"Hasil Kesepakatan": "#d9d4c7", "Batas Indikatif": "#e08a2c", "Batas Definitif": "#2a5d9f"}
    categories = []
    for value, colour in colours.items():
        symbol = outline(QgsSymbol.defaultSymbol(s.desa.geometryType()))
        symbol.setColor(QColor(colour))
        categories.append(QgsRendererCategory(value, symbol, value))
    s.desa.setRenderer(QgsCategorizedSymbolRenderer("Status", categories))
    s.desa.triggerRepaint()


def graduated(field, method, n=5):
    def step():
        renderer = QgsGraduatedSymbolRenderer(field)
        renderer.setSourceSymbol(outline(QgsSymbol.defaultSymbol(s.desa.geometryType())))
        renderer.setSourceColorRamp(QgsStyle.defaultStyle().colorRamp(RAMP))
        renderer.setClassificationMethod(QgsApplication.classificationMethodRegistry().method(method))
        renderer.updateClasses(s.desa, n)
        renderer.updateColorRamp(QgsStyle.defaultStyle().colorRamp(RAMP))
        s.desa.setRenderer(renderer)
        s.desa.triggerRepaint()
        notes.append(f"{field} {method}: " + " | ".join(r.label() for r in renderer.ranges()))
    step.__name__ = f"graduated_{field}_{method}"
    return step


def canvas(name):
    def step():
        iface.mapCanvas().refresh()
        s.snap(name, iface.mapCanvas())
    step.__name__ = "canvas_" + name.replace("-", "_")
    return step


def symbology():
    def look(dialog):
        dialog.resize(1000, 700)
        notes.append("symbology labels: " + " | ".join(sorted({w.text() for w in dialog.findChildren(QLabel) if w.isVisible() and w.text() and len(w.text()) < 40})))
    s.snap_dialog("09-symbology", lambda: iface.showLayerProperties(s.desa, "mOptsPage_Style"), look)


def write_notes():
    (s.OUT / "ch09-checks.txt").write_text("\n".join(notes) + "\n", encoding="utf-8")


s.run("ch09", [s.light, folder, zoom, categorized, canvas("09-status"),
               graduated("kepadatan", "EqualInterval"), canvas("09-equal"),
               graduated("kepadatan", "Quantile"), canvas("09-quantile"),
               graduated("kepadatan", "Jenks"), canvas("09-jenks"), symbology,
               graduated("pop_jml", "Quantile"), canvas("09-counts"),
               graduated("kepadatan", "Quantile"), write_notes])
