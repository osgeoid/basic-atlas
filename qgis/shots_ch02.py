"""Screenshots of Chapter 2: the data in the Browser panel, vector layers, a raster, the setting for paths,
and the message when a project cannot find its data. Run with: python qgis/shoot.py ch02
"""
import os
import shutil
import sys
from pathlib import Path

sys.path.insert(0, os.environ["SHOT_LIB"])
from qgis.core import Qgis, QgsProject, QgsRectangle  # noqa: E402
from qgis.PyQt.QtCore import Qt  # noqa: E402
from qgis.PyQt.QtGui import QColor  # noqa: E402
from qgis.PyQt.QtWidgets import QDockWidget, QTreeView  # noqa: E402
from qgis.utils import iface  # noqa: E402

import shotlib as s  # noqa: E402

SAMPLE = Path(os.environ["SHOT_LIB"]).parent / "sample-data"
HOME = s.WORK / "atlas-sleman"                                   # the reader's folder
DATA = ["sleman_boundaries.gpkg", "sleman_osm.gpkg", "sleman_dem.tif"]
SLEMAN = QgsRectangle(110.13, -7.87, 110.63, -7.50)
notes = []


def folder():
    (HOME / "data").mkdir(parents=True)
    for name in DATA:
        if (SAMPLE / name).exists():                              # the scenario also runs while a file is still being made
            shutil.copy(SAMPLE / name, HOME / "data" / name)
    iface.messageBar().clearWidgets()
    iface.newProject()
    iface.browserModel().addFavoriteDirectory(str(HOME), "atlas-sleman")
    browser = s.window().findChild(QDockWidget, "Browser")
    layers = s.window().findChild(QDockWidget, "Layers")
    s.window().resizeDocks([browser, layers], [520, 200], Qt.Orientation.Vertical)


def tree():
    return s.window().findChild(QDockWidget, "Browser").findChild(QTreeView)


def open_item(*texts):
    """Open one more level of the Browser tree: the item under the last opened one whose name starts with the text."""
    def step():
        view = tree()
        model = view.model()
        index = getattr(open_item, "at", None) or model.index(-1, -1)
        for text in texts:
            for row in range(model.rowCount(index)):
                child = model.index(row, 0, index)
                if str(model.data(child)).startswith(text):
                    index = child
                    break
            else:
                raise LookupError(f"{text}: not under {[str(model.data(model.index(r, 0, index))) for r in range(model.rowCount(index))]}")
        if model.canFetchMore(index):
            model.fetchMore(index)
        view.expand(index)
        view.scrollTo(index)
        open_item.at = index
    step.__name__ = "open_" + "_".join(texts).replace(".", "_").replace("-", "_")
    return step


def browser_picture():
    s.snap("02-browser")


def colour(layer, fill, line, width=0.26):
    symbol = layer.renderer().symbol()
    if layer.geometryType() == Qgis.GeometryType.Polygon:
        symbol.symbolLayer(0).setFillColor(QColor(fill))
        symbol.symbolLayer(0).setStrokeColor(QColor(line))
        symbol.symbolLayer(0).setStrokeWidth(width)
    else:
        symbol.setColor(QColor(line))
        if layer.geometryType() == Qgis.GeometryType.Line:
            symbol.setWidth(width)
        else:
            symbol.setSize(width)
    layer.triggerRepaint()
    iface.layerTreeView().refreshLayerSymbology(layer.id())


def vector():
    """The layers in the order the chapter adds them; fixed colours, because QGIS picks them at random."""
    add = lambda file, name: iface.addVectorLayer(f"{HOME / 'data' / file}|layername={name}", name, "ogr")  # noqa: E731
    colour(add("sleman_boundaries.gpkg", "kabkota"), "#f1eee6", "#8c8577", 0.4)
    colour(add("sleman_boundaries.gpkg", "kecamatan"), "#e3ead2", "#6f8f4e", 0.5)
    colour(add("sleman_boundaries.gpkg", "desa"), "#fbe9c6", "#c08a2d", 0.2)
    if (HOME / "data" / "sleman_osm.gpkg").exists():
        colour(add("sleman_osm.gpkg", "roads"), None, "#9a4a3c", 0.2)
        colour(add("sleman_osm.gpkg", "facilities"), None, "#2a5d9f", 0.9)
    browser = s.window().findChild(QDockWidget, "Browser")
    layers = s.window().findChild(QDockWidget, "Layers")
    s.window().resizeDocks([browser, layers], [330, 390], Qt.Orientation.Vertical)
    iface.mapCanvas().setExtent(SLEMAN)
    iface.mapCanvas().refresh()
    notes.append("layers: " + ", ".join(f"{layer.name()} {layer.featureCount()} {layer.geometryType().name}"
                                        for layer in QgsProject.instance().mapLayers().values()))


def zoom_sleman():
    """Adding layers can reset the view, so the zoom is a step of its own."""
    iface.mapCanvas().setExtent(SLEMAN)
    iface.mapCanvas().refresh()


def vector_picture():
    s.snap("02-vector")


def raster():
    iface.setActiveLayer(QgsProject.instance().mapLayersByName("desa")[0])    # as the reader has it after section 3
    layer = iface.addRasterLayer(str(HOME / "data" / "sleman_dem.tif"), "sleman_dem")
    root = QgsProject.instance().layerTreeRoot()
    notes.append("order after adding the raster while desa was highlighted: " + ", ".join(n.name() for n in root.findLayers()))
    node = root.findLayer(layer.id())
    root.insertChildNode(-1, node.clone())                       # to the bottom of the list
    root.removeChildNode(node)
    for name in ("kabkota", "kecamatan", "roads", "facilities"):
        if not QgsProject.instance().mapLayersByName(name):
            continue
        root.findLayer(QgsProject.instance().mapLayersByName(name)[0].id()).setItemVisibilityChecked(False)
    desa = QgsProject.instance().mapLayersByName("desa")[0]
    colour(desa, "#00000000", "#c08a2d", 0.2)
    bottom = QgsProject.instance().mapLayersByName("sleman_dem")[0]
    renderer = bottom.renderer()
    notes.append(f"dem: renderer {renderer.type()}, {bottom.width()} x {bottom.height()}, legend " +
                 " | ".join(label for label, _ in renderer.legendSymbologyItems()))
    iface.mapCanvas().setExtent(SLEMAN)
    iface.mapCanvas().refresh()


def raster_picture():
    s.snap("02-raster")


def cells():
    """Zoom in until single cells of the heights show, on the hills of Prambanan in the south-east."""
    iface.mapCanvas().setExtent(QgsRectangle(110.5149, -7.7985, 110.5249, -7.7915))
    iface.mapCanvas().refresh()


def cells_picture():
    s.snap("02-cells")


def save():
    QgsProject.instance().write(str(HOME / "atlas.qgz"))
    notes.append(f"saved atlas.qgz; paths stored as {QgsProject.instance().filePathStorage()}")
    alone = s.WORK / "desktop"
    alone.mkdir()
    shutil.copy(HOME / "atlas.qgz", alone / "atlas.qgz")


def paths_dialog():
    s.snap_dialog("02-project-properties", lambda: iface.showProjectPropertiesDialog())


def lost_data():
    """Open the copy of the project file that has no data folder next to it."""
    def describe(dialog):
        from qgis.PyQt.QtWidgets import QPushButton
        notes.append(f"dialog: {dialog.windowTitle()} | buttons: {[b.text() for b in dialog.findChildren(QPushButton)]}")
    s.snap_dialog("02-unavailable", lambda: iface.addProject(str(s.WORK / "desktop" / "atlas.qgz")), describe)


def write_notes():
    (s.OUT / "ch02-checks.txt").write_text("\n".join(notes) + "\n", encoding="utf-8")


s.run("ch02", [s.light, folder, open_item("Favorites"), open_item("atlas-sleman"), open_item("data"),
               open_item("sleman_boundaries.gpkg"), browser_picture, vector, zoom_sleman, vector_picture, raster, zoom_sleman, raster_picture,
               cells, cells_picture, save, paths_dialog, lost_data, write_notes])
