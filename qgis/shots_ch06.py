"""Screenshots of Chapter 6: the attribute table of `desa` (whole, sorted, filtered), the Fields page, the population
table read as text and sorted wrongly, the Refactor fields tool, and the table after the fix.
Run with: python qgis/shoot.py ch06
"""
import os
import shutil
import sys
from pathlib import Path

sys.path.insert(0, os.environ["SHOT_LIB"])
from qgis.core import QgsApplication, QgsExpression, QgsFeatureRequest, QgsProject, QgsVectorLayer  # noqa: E402
from qgis.gui import QgsDualView  # noqa: E402
from qgis.PyQt import sip  # noqa: E402
from qgis.PyQt.QtCore import Qt  # noqa: E402
from qgis.PyQt.QtWidgets import QApplication, QLabel, QToolButton, QWidget  # noqa: E402
from qgis.utils import iface  # noqa: E402

import shotlib as s  # noqa: E402

SAMPLE = Path(os.environ["SHOT_LIB"]).parent / "sample-data"
HOME = s.WORK / "atlas-sleman"
notes = []
s.tables = []


def folder():
    (HOME / "data").mkdir(parents=True)
    shutil.copy(SAMPLE / "sleman_boundaries.gpkg", HOME / "data")
    shutil.copy(SAMPLE / "sleman_population_2025.csv", HOME / "data")
    iface.messageBar().clearWidgets()
    iface.newProject()
    s.desa = iface.addVectorLayer(f"{HOME / 'data' / 'sleman_boundaries.gpkg'}|layername=desa", "desa", "ogr")


def dual(dialog):
    view = next(w for w in dialog.findChildren(QWidget) if w.metaObject().className() == "QgsDualView")
    return sip.cast(view, QgsDualView)


def first_rows(dialog, field, n=4):
    view = dual(dialog)
    model = view.tableView().model()
    column = next(c for c in range(model.columnCount()) if model.headerData(c, Qt.Orientation.Horizontal) == field)
    name = next(c for c in range(model.columnCount()) if model.headerData(c, Qt.Orientation.Horizontal) in ("WADMKD", "kal_kel"))
    return model.rowCount(), [f"{model.index(r, name).data()} {model.index(r, column).data()}" for r in range(min(n, model.rowCount()))]


def open_table(attr, size=(1100, 520)):
    def step():
        for d in s.tables:
            d.close()
        s.tables = [iface.showAttributeTable(getattr(s, attr))]
        s.tables[0].resize(*size)
    return step


def picture(name, sort=None, descending=False, filter_text=None):
    def step():
        dialog = s.tables[0]
        if sort:
            dual(dialog).setSortExpression(f'"{sort}"', Qt.SortOrder.DescendingOrder if descending else Qt.SortOrder.AscendingOrder)
        if filter_text:
            from qgis.gui import QgsAttributeTableFilterModel
            ids = [f.id() for f in s.desa.getFeatures(QgsFeatureRequest(QgsExpression(filter_text)))]
            view = dual(dialog)
            view.setFilteredFeatures(ids)
            view.setFilterMode(QgsAttributeTableFilterModel.FilterMode.ShowFilteredList)
            notes.append(f"filtered to {len(ids)} rows")
        for _ in range(5):
            QApplication.processEvents()
        dialog.grab().save(str(s.OUT / f"{name}.png"))
        if sort:
            rows, top = first_rows(dialog, sort)
            notes.append(f"{name}: title '{dialog.windowTitle()}', {rows} rows; first: " + " | ".join(top))
        else:
            notes.append(f"{name}: title '{dialog.windowTitle()}'; buttons: " + " | ".join(sorted({b.toolTip() for b in dialog.findChildren(QToolButton) if b.isVisible() and b.toolTip()}))[:900])
        if filter_text:
            labels = sorted({b.text() for b in dialog.findChildren(QToolButton) if b.isVisible() and b.text()})
            notes.append(f"{name}: tool button texts: " + " | ".join(labels))
    step.__name__ = "picture_" + name.replace("-", "_")
    return step


def organize():
    """What Organize Columns does: keep six columns, in this order."""
    keep = ["KDEPUM", "WADMKD", "WADMKC", "LUASWH", "Status", "TIPADM"]
    config = s.desa.attributeTableConfig()
    columns = config.columns()
    for c in columns:
        c.hidden = c.name not in keep
    columns.sort(key=lambda c: keep.index(c.name) if c.name in keep else 99)
    config.setColumns(columns)
    s.desa.setAttributeTableConfig(config)


def fields_page():
    def look(dialog):
        dialog.resize(1000, 640)
        notes.append("layer properties pages: " + " | ".join(sorted({w.text() for w in dialog.findChildren(QLabel) if w.isVisible() and w.text() and len(w.text()) < 30}))[:400])
    s.snap_dialog("06-fields", lambda: iface.showLayerProperties(s.desa, "mOptsPage_SourceFields"), look)


def add_csv():
    for d in s.tables:
        d.close()
    s.tables = []
    s.pop = iface.addVectorLayer(str(HOME / "data" / "sleman_population_2025.csv"), "sleman_population_2025", "ogr")
    notes.append(f"csv added: provider {s.pop.providerType()}, fields " + " | ".join(f"{f.name()} {f.typeName()}" for f in s.pop.fields()))


def refactor_open():
    import processing
    mapping = [{"expression": f'"{n}"', "name": n, "type": t, "length": length, "precision": 0}
               for n, t, length in (("kode_wil", 10, 13), ("kal_kel", 10, 40), ("kec_kapn", 10, 40), ("l", 2, 0), ("p", 2, 0), ("jml", 2, 0))]
    s.refactor = processing.createAlgorithmDialog("native:refactorfields", {"INPUT": s.pop, "FIELDS_MAPPING": mapping})
    s.refactor.show()
    s.refactor.resize(1000, 640)
    notes.append(f"refactor dialog title: '{s.refactor.windowTitle()}'")


def refactor_picture():
    s.refactor.grab().save(str(s.OUT / "06-refactor.png"))
    s.refactor.close()


def refactor_run():
    import processing
    mapping = [{"expression": f'"{n}"', "name": n, "type": t, "length": length, "precision": 0}
               for n, t, length in (("kode_wil", 10, 13), ("kal_kel", 10, 40), ("kec_kapn", 10, 40), ("l", 2, 0), ("p", 2, 0), ("jml", 2, 0))]
    out = str(HOME / "data" / "population_2025.gpkg")
    processing.run("native:refactorfields", {"INPUT": s.pop, "FIELDS_MAPPING": mapping, "OUTPUT": out})
    s.fixed = iface.addVectorLayer(out, "population_2025", "ogr")
    config = s.fixed.attributeTableConfig()
    columns = config.columns()
    for c in columns:
        c.hidden = c.name == "fid"
    config.setColumns(columns)
    s.fixed.setAttributeTableConfig(config)
    notes.append("refactored fields: " + " | ".join(f"{f.name()} {f.typeName()}" for f in s.fixed.fields()))


def calc_ratio():
    """Sex ratio: men per 100 women, as the field calculator would compute it, on the fixed table."""
    from qgis.core import QgsExpressionContext, QgsExpressionContextUtils
    context = QgsExpressionContext(QgsExpressionContextUtils.globalProjectLayerScopes(s.fixed))
    values = {}
    for f in s.fixed.getFeatures():
        context.setFeature(f)
        values[f["kal_kel"]] = QgsExpression('"l" * 100 / "p"').evaluate(context)
    low, high = min(values, key=values.get), max(values, key=values.get)
    first = next(s.fixed.getFeatures())
    context.setFeature(first)
    notes.append(f'"l" * 100 / "p": {first["kal_kel"]} {values[first["kal_kel"]]}; lowest {low} {values[low]:.1f}; highest {high} {values[high]:.1f}; '
                 f'"l" / "p" for {first["kal_kel"]}: {QgsExpression(chr(34) + "l" + chr(34) + " / " + chr(34) + "p" + chr(34)).evaluate(context)}; '
                 f'"l" // "p": {QgsExpression(chr(34) + "l" + chr(34) + " // " + chr(34) + "p" + chr(34)).evaluate(context)}')
    total_l = sum(f["l"] for f in s.fixed.getFeatures())
    total_p = sum(f["p"] for f in s.fixed.getFeatures())
    notes.append(f"Sleman: l {total_l}, p {total_p}, ratio {total_l * 100 / total_p:.1f}")


def write_notes():
    for d in s.tables:
        d.close()
    (s.OUT / "ch06-checks.txt").write_text("\n".join(notes) + "\n", encoding="utf-8")


s.run("ch06", [s.light, folder, open_table("desa"), picture("06-table"), organize, open_table("desa", (760, 520)), picture("06-sorted", sort="LUASWH"),
               picture("06-filtered", filter_text="\"WADMKC\" = 'Depok'"), fields_page,
               add_csv, open_table("pop", (900, 520)), picture("06-text-sorted", sort="jml", descending=True),
               refactor_open, refactor_picture, refactor_run, open_table("fixed", (900, 520)),
               picture("06-number-sorted", sort="jml", descending=True), calc_ratio, write_notes])
