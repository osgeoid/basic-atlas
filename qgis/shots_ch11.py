"""Screenshots of Chapter 11: the custom CRS of the sheet's grid, the Georeferencer with nine control points and their
residuals, the coordinate dialog, the transformation settings, one mistyped point, and the georeferenced sheet under
modern roads and railways. Run with: python qgis/shoot.py ch11
"""
import os
import shutil
import sys
import time
from pathlib import Path

sys.path.insert(0, os.environ["SHOT_LIB"])
from qgis.core import (Qgis, QgsApplication, QgsCoordinateReferenceSystem, QgsCoordinateTransform, QgsLineSymbol, QgsPointXY,  # noqa: E402
                       QgsProject, QgsRasterLayer, QgsRectangle, QgsSingleSymbolRenderer)
from qgis.gui import QgsFileWidget, QgsProjectionSelectionWidget  # noqa: E402
from qgis.PyQt import sip  # noqa: E402
from qgis.PyQt.QtCore import Q_ARG, QMetaObject, Qt, QTimer  # noqa: E402
from qgis.PyQt.QtGui import QColor  # noqa: E402
from qgis.PyQt.QtWidgets import QAction, QApplication, QComboBox, QDialogButtonBox, QLabel, QLineEdit, QTableView, QWidget  # noqa: E402
from qgis.utils import iface  # noqa: E402

import shotlib as s  # noqa: E402

SAMPLE = Path(os.environ["SHOT_LIB"]).parent / "sample-data"
HOME = s.WORK / "atlas-sleman"
DATA = HOME / "data"
NAME = "NEI Southern Zone (Batavia)"
GRID = ("+proj=lcc +lat_1=-8 +lat_0=-8 +lon_0=110 +k_0=0.9997 +x_0=550000 +y_0=400000 +ellps=bessel "
        "+towgs84=-377,681,-50,0,0,0,0 +units=m +no_defs")
GCPS = [((590000, 434000), (1520.6, 618.9)), ((595000, 432000), (2340.8, 943.7)), ((602000, 433000), (3489.0, 786.0)),
        ((585000, 428000), (701.1, 1591.5)), ((592000, 425000), (1851.4, 2083.4)), ((598000, 427000), (2836.0, 1761.8)),
        ((590000, 420000), (1524.2, 2899.8)), ((596000, 421000), (2508.6, 2739.8)), ((601000, 420000), (3330.1, 2906.4))]
notes = []


def folder():
    DATA.mkdir(parents=True)
    for name in ("sleman_boundaries.gpkg", "sleman_osm.gpkg", "jogjakarta_1944.jpg"):
        shutil.copy(SAMPLE / name, DATA)
    iface.messageBar().clearWidgets()
    iface.newProject()
    s.kec = iface.addVectorLayer(f"{DATA / 'sleman_boundaries.gpkg'}|layername=kecamatan", "kecamatan", "ogr")
    QgsProject.instance().setCrs(QgsCoordinateReferenceSystem("EPSG:9489"))  # after the first layer, which would set its own
    fill = s.kec.renderer().symbol().symbolLayer(0)
    fill.setFillColor(QColor(0, 0, 0, 0))
    fill.setStrokeColor(QColor("#3d3d3d"))
    fill.setStrokeWidth(0.5)
    s.crs = QgsCoordinateReferenceSystem.fromProj(GRID)
    notes.append(f"user CRS id {QgsApplication.coordinateReferenceSystemRegistry().addUserCrs(s.crs, NAME, Qgis.CrsDefinitionFormat.Proj)}")
    s.crs = QgsCoordinateReferenceSystem("USER:100000")
    notes.append(f"USER:100000 valid {s.crs.isValid()} {s.crs.description()}")


def custom_page():
    def look(d):
        d.resize(1000, 640)
        notes.append("custom page: " + " | ".join(f"{w.objectName()}={w.currentText() if isinstance(w, QComboBox) else w.text()}"
                                                  for w in d.findChildren(QComboBox) + d.findChildren(QLineEdit) if w.isVisible() and w.objectName()))
    act = next(a for a in iface.mainWindow().findChildren(QAction) if a.objectName() == "mActionCustomProjection")
    s.snap_dialog("11-custom-crs", act.trigger, look)


def georef():
    next(a for a in iface.mainWindow().findChildren(QAction) if a.objectName() == "mActionShowGeoreferencer").trigger()
    s.geo = next(w for w in QApplication.topLevelWidgets() if w.metaObject().className() == "QgsGeoreferencerMainWindow")
    s.geo.resize(1300, 900)
    QMetaObject.invokeMethod(s.geo, "openLayer", Q_ARG("Qgis::LayerType", Qgis.LayerType.Raster), Q_ARG(str, str(DATA / "jogjakarta_1944.jpg")))


def add(points):
    for (e, n), (x, y) in points:
        QMetaObject.invokeMethod(s.geo, "addPoint", Q_ARG("QgsPointXY", QgsPointXY(x, -y)), Q_ARG("QgsPointXY", QgsPointXY(e, n)),
                                 Q_ARG("QgsCoordinateReferenceSystem", s.crs))


def by_class(parent, name, cls):
    return [sip.cast(w, cls) for w in parent.findChildren(QWidget) if w.metaObject().className() == name]


def coord_dialog():
    """Open the dialog a click on the sheet opens (it does not block)."""
    QTimer.singleShot(0, lambda: QMetaObject.invokeMethod(s.geo, "showCoordDialog", Q_ARG("QgsPointXY", QgsPointXY(1520.6, -618.9))))


def coord_picture():
    """The grid numbers of the crossing typed in, the CRS of the grid chosen."""
    d = QApplication.activeModalWidget() or next(w for w in QApplication.topLevelWidgets()
                                                  if w.isVisible() and w.metaObject().className() == "QgsMapCoordsDialog")
    notes.append(f"coordinate dialog title '{d.windowTitle()}'")
    notes.append(f"coordinate dialog {d.metaObject().className()} modal {d.isModal()}: " + " | ".join(
        f"{w.metaObject().className()} {w.objectName()}" for w in d.findChildren(QLineEdit) if w.isVisible()))
    for name, value in (("leXCoord", "590000"), ("leYCoord", "434000")):
        edit = d.findChild(QLineEdit, name)
        if edit is not None:
            edit.setText(value)
    for w in by_class(d, "QgsProjectionSelectionWidget", QgsProjectionSelectionWidget):
        w.setCrs(s.crs)
    QApplication.processEvents()
    s.snap("11-coordinates", d)
    d.reject() if hasattr(d, "reject") else d.close()


def transform_settings(accept):
    def look(d):
        d.findChild(QComboBox, "cmbTransformType").setCurrentText("Polynomial 1")
        for w in by_class(d, "QgsProjectionSelectionWidget", QgsProjectionSelectionWidget):
            w.setCrs(s.crs)
        files = by_class(d, "QgsFileWidget", QgsFileWidget)
        notes.append("file widgets: " + " | ".join(f"{f.objectName()}={f.filePath()}" for f in files))
        out = next(f for f in files if f.filePath().endswith(".tif"))
        out.setFilePath(str(DATA / "jogjakarta_1944_georef.tif"))
        QApplication.processEvents()
        if accept:  # click OK: calling accept() from Python skips the dialog's own accept, which stores the settings
            d.findChild(QDialogButtonBox).button(QDialogButtonBox.StandardButton.Ok).click()
    if accept:  # not snap_dialog: it rejects the dialog after the picture, which would undo the OK
        def step():
            def later(tries=0):
                d = QApplication.activeModalWidget()
                if d is None and tries < 20:
                    return QTimer.singleShot(500, lambda: later(tries + 1))
                look(d)
            QTimer.singleShot(s.WAIT, later)
            QMetaObject.invokeMethod(s.geo, "showTransformSettingsDialog")
        step.__name__ = "transform_settings_apply"
        return step
    step = lambda: s.snap_dialog("11-transform" if not accept else "11-transform-applied",  # noqa: E731
                                 lambda: QMetaObject.invokeMethod(s.geo, "showTransformSettingsDialog"), look)
    step.__name__ = "transform_settings_" + ("apply" if accept else "picture")
    return step


def table_note(label):
    try:
        table_rows(label)
    except Exception as e:  # noqa: BLE001
        notes.append(f"{label}: table not read, {type(e).__name__} {e}")


def table_rows(label):
    view = next(v for v in s.geo.findChildren(QTableView) if v.isVisible())
    model = view.model()
    heads = [model.headerData(c, Qt.Orientation.Horizontal) for c in range(model.columnCount())]
    rows = [[model.index(r, c).data() for c in range(model.columnCount())] for r in range(model.rowCount())]
    notes.append(f"{label}: {heads}")
    notes.extend(f"   {r}" for r in rows)
    notes.append(f"   status: {[w.text() for w in s.geo.statusBar().findChildren(QLabel) if w.text()]}")


def nine():
    add(GCPS)
    QMetaObject.invokeMethod(s.geo, "updateGeorefTransform")


def picture_nine():
    QMetaObject.invokeMethod(s.geo, "updateGeorefTransform")
    table_note("nine points, polynomial 1")
    s.snap("11-georeferencer", s.geo)


def mistake():
    QMetaObject.invokeMethod(s.geo, "deleteDataPoint", Q_ARG(int, 1))
    add([((594000, 432000), GCPS[1][1])])
    QMetaObject.invokeMethod(s.geo, "updateGeorefTransform")


def picture_mistake():
    table_note("point typed as 594000")
    s.snap("11-mistake", s.geo)
    view = next(v for v in s.geo.findChildren(QTableView) if v.isVisible())
    view.scrollToBottom()
    QApplication.processEvents()
    s.snap("11-mistake-table", view)


def repair():
    QMetaObject.invokeMethod(s.geo, "deleteDataPoint", Q_ARG(int, 8))
    add([GCPS[1]])
    QMetaObject.invokeMethod(s.geo, "updateGeorefTransform")
    table_note("repaired")


def start():
    act = next(a for a in s.geo.findChildren(QAction) if a.objectName() == "mActionStartGeoref")
    QTimer.singleShot(0, act.trigger)


def answer():
    """Start Georeferencing may ask a question first: note it, keep a picture, and answer it."""
    modal = QApplication.activeModalWidget()
    if modal is None:
        notes.append("no question after Start Georeferencing")
        return
    notes.append(f"question: {modal.metaObject().className()} '{modal.windowTitle()}' {[w.text() for w in modal.findChildren(QLabel) if w.text()]}")
    s.snap("11-question", modal)
    from qgis.PyQt.QtWidgets import QMessageBox
    box = sip.cast(modal, QMessageBox) if modal.metaObject().className() == "QMessageBox" else None
    if box is not None:
        notes.append("buttons: " + " | ".join(b.text() for b in box.buttons()))
        yes = next((b for b in box.buttons() if b.text().replace("&", "") in ("Yes", "OK")), None)
        (yes or box.buttons()[0]).click()
    else:
        modal.findChild(QDialogButtonBox).button(QDialogButtonBox.StandardButton.Ok).click()


def wait():
    for _ in range(60):
        QApplication.processEvents()
        if not QgsApplication.taskManager().countActiveTasks():
            break
        time.sleep(0.5)


def result():
    s.geo.hide()
    layers = [l for l in QgsProject.instance().mapLayers().values() if isinstance(l, QgsRasterLayer)]
    notes.append("rasters in project: " + " | ".join(f"{l.name()} {l.crs().authid()} {l.crs().description()} {l.width()}x{l.height()}" for l in layers))
    out = DATA / "jogjakarta_1944_georef.tif"
    notes.append(f"output exists {out.exists()}")
    if not layers and out.exists():
        layers = [iface.addRasterLayer(str(out), "jogjakarta_1944_georef")]
    s.sheet = layers[0]
    rail = iface.addVectorLayer(f"{DATA / 'sleman_osm.gpkg'}|layername=railways", "railways", "ogr")
    roads = iface.addVectorLayer(f"{DATA / 'sleman_osm.gpkg'}|layername=roads", "main roads", "ogr")
    roads.setSubsetString("\"highway\" IN ('trunk', 'primary', 'secondary')")
    for layer, colour, width in ((rail, "#000000", 0.6), (roads, "#e0119d", 0.5)):
        layer.setRenderer(QgsSingleSymbolRenderer(QgsLineSymbol.createSimple({"line_color": colour, "line_width": str(width)})))
    root = QgsProject.instance().layerTreeRoot()
    node = root.findLayer(s.sheet.id())
    clone = node.clone()
    root.insertChildNode(len(root.children()), clone)
    node.parent().removeChildNode(node)
    QgsProject.instance().setCrs(QgsCoordinateReferenceSystem("EPSG:9489"))
    to_map = QgsCoordinateTransform(s.sheet.crs(), QgsProject.instance().crs(), QgsProject.instance())
    iface.mapCanvas().setExtent(to_map.transformBoundingBox(s.sheet.extent()))
    notes.append(f"project CRS {QgsProject.instance().crs().authid()}")
    iface.mapCanvas().refresh()


def extent(rect, label):
    def step():
        iface.mapCanvas().setExtent(rect)
        iface.mapCanvas().refresh()
    step.__name__ = "extent_" + label
    return step


def canvas(name):
    def step():
        iface.mapCanvas().refresh()
        s.snap(name, iface.mapCanvas())
        notes.append(f"{name}: scale 1:{iface.mapCanvas().scale():,.0f}, extent {iface.mapCanvas().extent().toString(0)}")
    step.__name__ = "canvas_" + name.replace("-", "_")
    return step


def menus():
    """Which menu holds each action the chapter names, and the title of the coordinate dialog."""
    from qgis.PyQt.QtWidgets import QMenu
    def where(window, name):
        act = next(a for a in window.findChildren(QAction) if a.objectName() == name)
        return f"{act.text()} in " + " | ".join(m.title() for m in act.associatedObjects() if isinstance(m, QMenu))
    for window, name in ((iface.mainWindow(), "mActionShowGeoreferencer"), (iface.mainWindow(), "mActionCustomProjection"),
                         (s.geo, "mActionOpenRaster"), (s.geo, "mActionTransformSettings"), (s.geo, "mActionStartGeoref"),
                         (s.geo, "mActionAddPoint"), (s.geo, "mActionSaveGCPpoints"), (s.geo, "mActionGeorefConfig")):
        notes.append("menu: " + where(window, name))


def write_notes():
    (s.OUT / "ch11-checks.txt").write_text("\n".join(str(n) for n in notes) + "\n", encoding="utf-8")


def traced(steps):
    """Write each step's name before it runs, so a hang shows where it happened."""
    out = []
    for f in steps:
        def g(f=f):
            with open(s.OUT / "ch11-progress.txt", "a", encoding="utf-8") as fh:
                fh.write(f.__name__ + "\n")
            write_notes()
            modal = QApplication.activeModalWidget()
            if modal is not None and f.__name__ not in ("light",):
                with open(s.OUT / "ch11-progress.txt", "a", encoding="utf-8") as fh:
                    fh.write(f"   modal open: {modal.metaObject().className()} {modal.windowTitle()} {[w.text() for w in modal.findChildren(QLabel)]}\n")
            f()
        g.__name__ = f.__name__
        out.append(g)
    return out


s.run("ch11", traced([s.light, folder, custom_page, georef, coord_dialog, coord_picture, nine, transform_settings(False), transform_settings(True),
               picture_nine, mistake, picture_mistake, repair, start, answer, answer, wait, wait, result, canvas("11-result"),
               extent(QgsRectangle(436300, 9139200, 438700, 9140800), "near"), canvas("11-result-near"), menus, write_notes]))
