"""Screenshots of Chapter 3: what a layer tells about itself (Information page), where to write down its source
and licence (Metadata page), and what QGIS does with a GeoJSON file that mixes points and polygons, as
overpass turbo exports. Run with: python qgis/shoot.py ch03
"""
import json
import os
import shutil
import sys
from pathlib import Path

sys.path.insert(0, os.environ["SHOT_LIB"])
from qgis.core import Qgis, QgsProviderRegistry  # noqa: E402
from qgis.PyQt.QtWidgets import QLabel, QTabWidget  # noqa: E402
from qgis.utils import iface  # noqa: E402

import shotlib as s  # noqa: E402

SAMPLE = Path(os.environ["SHOT_LIB"]).parent / "sample-data"
HOME = s.WORK / "atlas-sleman"
notes = []
layer = None


def folder():
    global layer
    (HOME / "data").mkdir(parents=True)
    shutil.copy(SAMPLE / "sleman_boundaries.gpkg", HOME / "data")
    iface.messageBar().clearWidgets()
    iface.newProject()
    layer = iface.addVectorLayer(f"{HOME / 'data' / 'sleman_boundaries.gpkg'}|layername=desa", "desa", "ogr")


def information():
    def look(dialog):
        dialog.resize(1000, 760)
        notes.append("properties dialog: " + dialog.windowTitle())
    s.snap_dialog("03-information", lambda: iface.showLayerProperties(layer, "mOptsPage_Information"), look)


def metadata():
    def look(dialog):
        dialog.resize(1000, 760)
        tabs = [t for t in dialog.findChildren(QTabWidget) if t.isVisible() and "Access" in [t.tabText(i) for i in range(t.count())]]
        if tabs:
            tab = tabs[0]
            notes.append("metadata tabs: " + " | ".join(tab.tabText(i) for i in range(tab.count())))
            tab.setCurrentIndex([tab.tabText(i) for i in range(tab.count())].index("Access"))
            notes.append("access page labels: " + " | ".join(sorted({w.text() for w in tab.currentWidget().findChildren(QLabel) if w.text() and w.isVisible()})))
        else:
            notes.append("metadata tabs: not found")
    s.snap_dialog("03-metadata", lambda: iface.showLayerProperties(layer, "mOptsPage_Metadata"), look)


def mixed_geojson():
    """A file like the export of overpass turbo: one point and one polygon in the same GeoJSON."""
    path = s.WORK / "export.geojson"
    path.write_text(json.dumps({"type": "FeatureCollection", "features": [
        {"type": "Feature", "properties": {"amenity": "school"}, "geometry": {"type": "Point", "coordinates": [110.40, -7.76]}},
        {"type": "Feature", "properties": {"amenity": "school"}, "geometry": {"type": "Polygon", "coordinates": [
            [[110.41, -7.77], [110.412, -7.77], [110.412, -7.772], [110.41, -7.772], [110.41, -7.77]]]}}]}), encoding="utf-8")
    found = QgsProviderRegistry.instance().querySublayers(str(path), Qgis.SublayerQueryFlag.ResolveGeometryType | Qgis.SublayerQueryFlag.CountFeatures)
    notes.append(f"mixed GeoJSON: {len(found)} sublayers: " + " | ".join(f"{d.name()} {d.wkbType().name} {d.featureCount()}" for d in found))


def browser_view():
    from qgis.PyQt.QtWidgets import QDockWidget, QTreeView
    return s.window().findChild(QDockWidget, "Browser").findChild(QTreeView)


def browser_open(*path):
    """One step per level: the Browser fills a folder in the background."""
    def step():
        view = browser_view()
        model, index = view.model(), view.model().index(-1, -1)
        for text in path:
            index = next(model.index(r, 0, index) for r in range(model.rowCount(index))
                         if str(model.data(model.index(r, 0, index))).startswith(text))
        if model.canFetchMore(index):
            model.fetchMore(index)
        view.expand(index)
        if path[-1] == "export.geojson":
            notes.append("Browser children of export.geojson: " + " | ".join(
                str(model.data(model.index(r, 0, index))) for r in range(model.rowCount(index))))
    step.__name__ = "open_" + path[-1].replace(".", "_")
    return step


def favourite():
    iface.browserModel().addFavoriteDirectory(str(s.WORK), "work")


def browser_picture():
    from qgis.PyQt.QtWidgets import QDockWidget
    s.snap("03-browser-geojson", s.window().findChild(QDockWidget, "Browser"))


def add_geojson():
    """Layer > Add Layer > Add Vector Layer, with the file filled in and Add pressed; picture what QGIS asks."""
    from qgis.gui import QgsFileWidget
    from qgis.PyQt.QtWidgets import QApplication, QDialogButtonBox, QTreeView

    def add():
        iface.openDataSourceManagerPage("ogr")
        manager = next(w for w in QApplication.topLevelWidgets() if w.metaObject().className() == "QgsDataSourceManagerDialog")
        from qgis.PyQt.QtWidgets import QListWidget
        pages = manager.findChildren(QListWidget)[0]
        names = [pages.item(r).text() for r in range(pages.count())]
        notes.append("manager pages: " + " | ".join(names))
        pages.setCurrentRow(names.index("Vector"))
        QApplication.processEvents()
        page = [w for w in manager.findChildren(QgsFileWidget) if w.isVisible()]
        notes.append(f"visible file widgets: {len(page)}")
        notes.append("data source manager: " + manager.windowTitle())
        page[0].setFilePath(str(s.WORK / "export.geojson"))
        QApplication.processEvents()
        box = [b for b in manager.findChildren(QDialogButtonBox) if b.isVisible()][0]
        add_button = next(b for b in box.buttons() if b.text().replace("&", "") == "Add")
        add_button.click()

    def look(dialog):
        rows = []
        for view in dialog.findChildren(QTreeView):
            m = view.model()
            rows += [" / ".join(str(m.data(m.index(r, c))) for c in range(m.columnCount())) for r in range(m.rowCount())]
        notes.append(f"add: dialog '{dialog.windowTitle()}' rows: " + " | ".join(rows))
        notes.append("add: buttons " + ", ".join(b.text() for b in dialog.findChildren(QDialogButtonBox)[0].buttons()))
    s.snap_dialog("03-add-geojson", add, look)


def after_drop():
    notes.append("layers after the drop: " + ", ".join(l.name() for l in iface.mapCanvas().layers()))


def write_notes():
    (s.OUT / "ch03-checks.txt").write_text("\n".join(notes) + "\n", encoding="utf-8")


s.run("ch03", [s.light, folder, information, metadata, mixed_geojson, favourite, browser_open("Favorites"), browser_open("Favorites", "work"),
               browser_open("Favorites", "work", "export.geojson"), browser_picture, add_geojson, after_drop, write_notes])
