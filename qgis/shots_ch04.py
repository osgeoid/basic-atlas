"""Screenshots of Chapter 4: one world in three projections, Sleman in degrees and in metres, the window to choose
the project CRS, and the Buffer tool warning about degrees. Run with: python qgis/shoot.py ch04
"""
import os
import shutil
import sys
from pathlib import Path

sys.path.insert(0, os.environ["SHOT_LIB"])
from qgis.core import Qgis, QgsApplication, QgsCoordinateReferenceSystem, QgsPointXY, QgsProject, QgsRectangle  # noqa: E402
from qgis.PyQt.QtGui import QColor  # noqa: E402
from qgis.PyQt.QtWidgets import QComboBox, QLabel, QLineEdit  # noqa: E402
from qgis.utils import iface  # noqa: E402

import shotlib as s  # noqa: E402

SAMPLE = Path(os.environ["SHOT_LIB"]).parent / "sample-data"
HOME = s.WORK / "atlas-sleman"
notes = []


def canvas():
    return iface.mapCanvas()


def set_crs(code):
    QgsProject.instance().setCrs(QgsCoordinateReferenceSystem(code))


def world():
    iface.messageBar().clearWidgets()
    iface.newProject()
    path = Path(QgsApplication.pkgDataPath()) / "resources" / "data" / "world_map.gpkg"
    layer = iface.addVectorLayer(f"{path}|layername=countries", "World Map", "ogr")
    symbol = layer.renderer().symbol()
    symbol.symbolLayer(0).setFillColor(QColor("#e9e4d8"))
    symbol.symbolLayer(0).setStrokeColor(QColor("#8c8577"))
    layer.setSubsetString("\"NAME\" <> 'Antarctica'")      # Antarctica fills half of a Mercator map; it is not the point here
    for name, colour in (("Greenland", "#c0612d"), ("Indonesia", "#2a5d9f")):
        pass
    from qgis.core import QgsRuleBasedRenderer, QgsSymbol
    root = QgsRuleBasedRenderer.Rule(None)
    for label, expression, colour in (("Greenland", "\"NAME\" = 'Greenland'", "#c0612d"), ("Indonesia", "\"NAME\" = 'Indonesia'", "#2a5d9f"),
                                      ("other", "ELSE", "#e9e4d8")):
        sym = QgsSymbol.defaultSymbol(layer.geometryType())
        sym.symbolLayer(0).setFillColor(QColor(colour))
        sym.symbolLayer(0).setStrokeColor(QColor("#8c8577"))
        sym.symbolLayer(0).setStrokeWidth(0.1)
        root.appendChild(QgsRuleBasedRenderer.Rule(sym, 0, 0, expression, label))
    layer.setRenderer(QgsRuleBasedRenderer(root))
    iface.layerTreeView().refreshLayerSymbology(layer.id())


def projection(code):
    def step():
        set_crs(code)
        canvas().zoomToFullExtent()
        canvas().refresh()
        notes.append(f"world in {code}: {QgsProject.instance().crs().description()}")
    step.__name__ = "crs_" + code.replace(":", "_")
    return step


def picture(name):
    def step():
        s.snap(name, canvas())
    step.__name__ = "picture_" + name.replace("-", "_")
    return step


def sleman():
    (HOME / "data").mkdir(parents=True)
    shutil.copy(SAMPLE / "sleman_boundaries.gpkg", HOME / "data")
    iface.newProject()
    layer = iface.addVectorLayer(f"{HOME / 'data' / 'sleman_boundaries.gpkg'}|layername=desa", "desa", "ogr")
    sym = layer.renderer().symbol()
    sym.symbolLayer(0).setFillColor(QColor("#fbe9c6"))
    sym.symbolLayer(0).setStrokeColor(QColor("#c08a2d"))
    iface.layerTreeView().refreshLayerSymbology(layer.id())
    s.desa = layer


def show_point(x, y):
    """Fill the Coordinate box of the status bar as if the mouse were on this point (in project coordinates)."""
    def step():
        canvas().xyCoordinates.emit(QgsPointXY(x, y))
        from qgis.PyQt.QtWidgets import QWidget
        box = s.window().findChild(QWidget, "mCoordsEdit").findChild(QLineEdit)
        notes.append(f"status bar in {QgsProject.instance().crs().authid()}: {box.text()}")
    step.__name__ = f"point_{abs(int(x))}"
    return step


def degrees():
    set_crs("EPSG:4326")
    canvas().setExtent(QgsRectangle(110.13, -7.87, 110.63, -7.50))
    canvas().refresh()


def metres():
    set_crs("EPSG:32749")
    canvas().zoomToFullExtent()
    canvas().refresh()


def window_picture(name):
    def step():
        s.snap(name)
    step.__name__ = "window_" + name.replace("-", "_")
    return step


def crs_dialog():
    def look(dialog):
        dialog.resize(900, 700)
        for edit in dialog.findChildren(QLineEdit):
            if edit.isVisible() and "Filter" in (edit.placeholderText() or ""):
                edit.setText("32749")
                notes.append(f"crs filter box: '{edit.placeholderText()}'")
                break
    s.snap_dialog("04-project-crs", lambda: iface.showProjectPropertiesDialog("mProjOptsCRS"), look)


def buffer_open():
    """Open the Buffer tool without blocking (createAlgorithmDialog), so the next step can picture and close it."""
    import processing
    s.buffer = processing.createAlgorithmDialog("native:buffer", {"INPUT": s.desa})
    s.buffer.show()
    s.buffer.resize(900, 640)


def buffer_picture():
    dialog = s.buffer
    try:
        texts = sorted({w.text() for w in dialog.findChildren(QLabel) if w.isVisible() and w.text() and len(w.text()) < 200})
        notes.append("buffer dialog labels: " + " | ".join(texts))
        tips = sorted({w.toolTip() for w in dialog.findChildren(QLabel) if w.isVisible() and "degrees" in (w.toolTip() or "")})
        notes.append("buffer dialog tooltips with degrees: " + " | ".join(tips))
        for c in [c for c in dialog.findChildren(QComboBox) if c.isVisible()]:
            items = [c.itemText(i) for i in range(c.count())]
            if any("eter" in t or "egree" in t for t in items):
                notes.append("units box: " + " | ".join(items) + f" (shown: {c.currentText()})")
        dialog.grab().save(str(s.OUT / "04-buffer.png"))
    finally:
        dialog.close()


def write_notes():
    (s.OUT / "ch04-checks.txt").write_text("\n".join(notes) + "\n", encoding="utf-8")


s.run("ch04", [s.light, world,
               projection("EPSG:4326"), picture("04-world-4326"),
               projection("EPSG:3857"), picture("04-world-3857"),
               projection("EPSG:8857"), picture("04-world-8857"),
               sleman, degrees, show_point(110.3780, -7.7605), window_picture("04-sleman-degrees"),
               metres, show_point(431800, 9141800), window_picture("04-sleman-metres"),
               crs_dialog, degrees, buffer_open, buffer_picture, write_notes])
