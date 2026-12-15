"""Screenshots of Chapter 1: the first start, the parts of the window, a window with everything hidden,
and the language setting. Run with: python qgis/shoot.py ch01
"""
import os
import sys

sys.path.insert(0, os.environ["SHOT_LIB"])
from qgis.core import QgsApplication, QgsRectangle  # noqa: E402
from qgis.PyQt.QtGui import QAction  # noqa: E402
from qgis.PyQt.QtWidgets import QDockWidget  # noqa: E402
from qgis.utils import iface  # noqa: E402

import shotlib as s  # noqa: E402


def action(name):
    found = s.window().findChild(QAction, name)
    assert found is not None, name
    return found


def first_start():
    s.snap("01-first-start")


def world_map():
    """The map that QGIS adds when you type "world" in the Coordinate box of the status bar."""
    iface.messageBar().clearWidgets()
    path = QgsApplication.pkgDataPath() + "/resources/data/world_map.gpkg|layername=countries"
    layer = iface.addVectorLayer(path, "World Map", "ogr")
    assert layer and layer.isValid()
    s.window().findChild(QDockWidget, "ProcessingToolboxDockWidget").setVisible(True)


def type_world():
    """Check what the chapter tells the reader: typing "world" in the Coordinate box adds the same map."""
    from qgis.core import QgsProject
    from qgis.PyQt.QtWidgets import QComboBox, QLineEdit
    before = len(QgsProject.instance().mapLayers())
    from qgis.PyQt.QtWidgets import QWidget
    holder = s.window().findChild(QWidget, "mCoordsEdit")
    edit = holder if isinstance(holder, QLineEdit) else holder.findChild(QLineEdit)
    edit.setText("world")
    edit.returnPressed.emit()
    layers = QgsProject.instance().mapLayers().values()
    added = [f"{layer.name()}: {layer.featureCount()} features, {layer.crs().authid()}" for layer in layers]
    show = iface.layerTreeView().defaultActions().actionShowFeatureCount().text()
    combos = [c.count() for c in s.window().findChildren(QComboBox)]
    (s.OUT / "ch01-checks.txt").write_text(
        f"layers before typing world: {before}, after: {len(added)}\n" + "\n".join(added)
        + f"\nlayer menu entry: {show}\n", encoding="utf-8")
    for layer in list(layers)[1:]:                       # keep one copy for the picture
        QgsProject.instance().removeMapLayer(layer.id())


def indonesia():
    iface.mapCanvas().setExtent(QgsRectangle(93, -13, 143, 9))
    iface.mapCanvas().refresh()


def the_window():
    s.snap("01-window")


def hide_everything():
    action("mActionToggleMapOnly").trigger()


def hidden():
    s.snap("01-map-only")


def show_again():
    action("mActionToggleMapOnly").trigger()


def language():
    s.snap_dialog("01-options-general", lambda: iface.showOptionsDialog(s.window(), "mOptionsPageGeneral"))


def names():
    """For the author: the names of the actions and panels, to check the menu paths in the chapter."""
    lines = sorted(f"{a.objectName()} | {a.text()} | {a.shortcut().toString()}"
                   for a in s.window().findChildren(QAction) if a.objectName() and a.text())
    (s.OUT / "ch01-actions.txt").write_text("\n".join(lines), encoding="utf-8")

    def tree(menu, depth=0):
        out = []
        for a in menu.actions():
            if a.isSeparator():
                continue
            out.append("  " * depth + a.text().replace("&", "") + (f"   [{a.shortcut().toString()}]" if a.shortcut().toString() else ""))
            if a.menu() and depth < 2:
                out += tree(a.menu(), depth + 1)
        return out
    (s.OUT / "ch01-menus.txt").write_text("\n".join(tree(s.window().menuBar())), encoding="utf-8")


s.run("ch01", [s.light, first_start, world_map, type_world, indonesia, the_window, hide_everything, hidden, show_again,
               language, names])
