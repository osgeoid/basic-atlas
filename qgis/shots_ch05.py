"""Screenshots of Chapter 5: the SRGI2013 systems in the CRS window, and the field calculator measuring the area of a
desa in square degrees and in square metres. Run with: python qgis/shoot.py ch05
"""
import os
import shutil
import sys
from pathlib import Path

sys.path.insert(0, os.environ["SHOT_LIB"])
from qgis.core import QgsCoordinateReferenceSystem, QgsProject  # noqa: E402
from qgis.gui import QgsExpressionBuilderWidget  # noqa: E402
from qgis.PyQt.QtWidgets import QApplication, QComboBox, QLabel, QLineEdit  # noqa: E402
from qgis.utils import iface  # noqa: E402

import shotlib as s  # noqa: E402

SAMPLE = Path(os.environ["SHOT_LIB"]).parent / "sample-data"
HOME = s.WORK / "atlas-sleman"
notes = []


def folder():
    (HOME / "data").mkdir(parents=True)
    shutil.copy(SAMPLE / "sleman_boundaries.gpkg", HOME / "data")
    iface.messageBar().clearWidgets()
    iface.newProject()
    s.desa = iface.addVectorLayer(f"{HOME / 'data' / 'sleman_boundaries.gpkg'}|layername=desa", "desa", "ogr")
    QgsProject.instance().setCrs(QgsCoordinateReferenceSystem("EPSG:32749"))     # where Chapter 4 left the project
    notes.append(f"project ellipsoid: {QgsProject.instance().ellipsoid()}")


def crs_dialog():
    def look(dialog):
        dialog.resize(900, 700)
        search = dialog.findChild(QLineEdit, "leSearch")
        notes.append(f"filter box found: {search is not None}")
        if search:
            search.setText("SRGI2013")
            QApplication.processEvents()
    s.snap_dialog("05-srgi2013", lambda: iface.showProjectPropertiesDialog("mProjOptsCRS"), look)


def calculator(name, expression):
    def step():
        iface.setActiveLayer(s.desa)

        def look(dialog):
            dialog.resize(900, 640)
            import time
            from qgis.gui import QgsCodeEditorExpression
            from qgis.PyQt import sip
            from qgis.PyQt.QtWidgets import QWidget
            editor = next(w for w in dialog.findChildren(QWidget) if w.metaObject().className() == "QgsCodeEditorExpression")
            sip.cast(editor, QgsCodeEditorExpression).setText(expression)
            for _ in range(10):
                QApplication.processEvents()
                time.sleep(0.1)
            out = [w for w in dialog.findChildren(QLineEdit) if w.isVisible() and w.objectName() in ("mOutputFieldNameLineEdit",)]
            if out:
                out[0].setText("area_test")
            previews = [f"{w.objectName()}={w.text()}" for w in dialog.findChildren(QLabel) if w.isVisible() and ("review" in w.objectName().lower() or "review" in w.text())]
            previews.append("type: " + next((c.currentText() for c in dialog.findChildren(QComboBox) if c.isVisible() and "Integer" in " ".join(c.itemText(i) for i in range(c.count()))), "?"))
            notes.append(f"field calculator, {expression}: title '{dialog.windowTitle()}'; " + " | ".join(previews))
        s.snap_dialog(name, lambda: iface.actionOpenFieldCalculator().trigger(), look)
    step.__name__ = "calc_" + name.replace("-", "_")
    return step


def write_notes():
    (s.OUT / "ch05-checks.txt").write_text("\n".join(notes) + "\n", encoding="utf-8")


s.run("ch05", [s.light, folder, crs_dialog, calculator("05-area-degrees", "area($geometry)"),
               calculator("05-area-metres", "$area"), write_notes])
