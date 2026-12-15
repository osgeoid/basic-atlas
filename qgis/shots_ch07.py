"""Screenshots of Chapter 7: the Joins page of `desa`, the desa table with the joined population and the density, the
Delimited Text page for the BPS table, the BPS table read with detected types, and the kecamatan after the join by
name, before and after the fix. Run with: python qgis/shoot.py ch07
"""
import os
import shutil
import sys
from pathlib import Path

sys.path.insert(0, os.environ["SHOT_LIB"])
from qgis.core import QgsExpression, QgsExpressionContext, QgsExpressionContextUtils, QgsField, QgsProject, QgsVectorLayer, QgsVectorLayerJoinInfo  # noqa: E402
from qgis.gui import QgsDualView, QgsFileWidget  # noqa: E402
from qgis.PyQt import sip  # noqa: E402
from qgis.PyQt.QtCore import QMetaType, Qt  # noqa: E402
from qgis.PyQt.QtWidgets import QAbstractButton, QApplication, QLabel, QListWidget, QWidget  # noqa: E402
from qgis.utils import iface  # noqa: E402

import shotlib as s  # noqa: E402

SAMPLE = Path(os.environ["SHOT_LIB"]).parent / "sample-data"
HOME = s.WORK / "atlas-sleman"
DATA = HOME / "data"
notes = []
s.tables = []
TO_REAL = "to_real(replace(replace(\"{}\", '.', ''), ',', '.'))"


def folder():
    import processing
    DATA.mkdir(parents=True)
    for name in ("sleman_boundaries.gpkg", "sleman_population_2025.csv", "sleman_kecamatan_2025.csv"):
        shutil.copy(SAMPLE / name, DATA)
    lines = (DATA / "sleman_kecamatan_2025.csv").read_text(encoding="utf-8").splitlines()
    (DATA / "sleman_kecamatan_2025_kec.csv").write_text("\n".join(lines[:-1]) + "\n", encoding="utf-8")   # the total row deleted
    iface.messageBar().clearWidgets()
    iface.newProject()
    s.desa = iface.addVectorLayer(f"{DATA / 'sleman_boundaries.gpkg'}|layername=desa", "desa", "ogr")
    s.kec = iface.addVectorLayer(f"{DATA / 'sleman_boundaries.gpkg'}|layername=kecamatan", "kecamatan", "ogr")
    mapping = [{"expression": f'"{n}"', "name": n, "type": t, "length": length, "precision": 0}
               for n, t, length in (("kode_wil", 10, 13), ("kal_kel", 10, 40), ("kec_kapn", 10, 40), ("l", 2, 0), ("p", 2, 0), ("jml", 2, 0))]
    csv = QgsVectorLayer(str(DATA / "sleman_population_2025.csv"), "csv", "ogr")
    processing.run("native:refactorfields", {"INPUT": csv, "FIELDS_MAPPING": mapping, "OUTPUT": str(DATA / "population_2025.gpkg")})
    s.pop = iface.addVectorLayer(str(DATA / "population_2025.gpkg"), "population_2025", "ogr")


def join(target, source, target_field, source_field, prefix, fields=None):
    info = QgsVectorLayerJoinInfo()
    info.setJoinLayer(source)
    info.setJoinFieldName(source_field)
    info.setTargetFieldName(target_field)
    info.setPrefix(prefix)
    info.setUsingMemoryCache(True)
    if fields:
        info.setJoinFieldNamesSubset(fields)
    target.addJoin(info)


def join_population():
    join(s.desa, s.pop, "KDEPUM", "kode_wil", "pop_", ["l", "p", "jml"])
    s.desa.addExpressionField('"pop_jml" / "LUASWH"', QgsField("kepadatan", QMetaType.Type.Double))
    missing = sum(1 for f in s.desa.getFeatures() if f["pop_jml"] is None)
    notes.append(f"desa joined: fields {[n for n in s.desa.fields().names() if n.startswith('pop_') or n == 'kepadatan']}; without a match {missing}")


def joins_page():
    def look(dialog):
        dialog.resize(1000, 560)
        from qgis.PyQt.QtWidgets import QTreeWidget
        for tree in dialog.findChildren(QTreeWidget):
            if tree.isVisible():
                tree.expandAll()
                for c in range(tree.columnCount()):
                    tree.resizeColumnToContents(c)
                rows = []
                for i in range(tree.topLevelItemCount()):
                    item = tree.topLevelItem(i)
                    rows += [f"{item.child(j).text(0)}={item.child(j).text(1)}" for j in range(item.childCount())]
                notes.append("joins page rows: " + " | ".join(rows))
        notes.append("joins page labels: " + " | ".join(sorted({w.text() for w in dialog.findChildren(QLabel) if w.isVisible() and w.text() and len(w.text()) < 40})))
    s.snap_dialog("07-joins", lambda: iface.showLayerProperties(s.desa, "mOptsPage_Joins"), look)


def keep(layer, names):
    config = layer.attributeTableConfig()
    columns = config.columns()
    for c in columns:
        c.hidden = c.name not in names
    columns.sort(key=lambda c: names.index(c.name) if c.name in names else 99)
    config.setColumns(columns)
    layer.setAttributeTableConfig(config)


def dual(dialog):
    view = next(w for w in dialog.findChildren(QWidget) if w.metaObject().className() == "QgsDualView")
    return sip.cast(view, QgsDualView)


def table(name, attr, columns=None, sort=None, descending=False):
    def step():
        for d in s.tables:
            d.close()
        layer = getattr(s, attr)
        if columns:
            keep(layer, columns)
        dialog = iface.showAttributeTable(layer)
        s.tables = [dialog]
        if sort:
            dual(dialog).setSortExpression(f'"{sort}"', Qt.SortOrder.DescendingOrder if descending else Qt.SortOrder.AscendingOrder)
        for _ in range(5):
            QApplication.processEvents()
        dialog.grab().save(str(s.OUT / f"{name}.png"))
        model = dual(dialog).tableView().model()
        heads = [model.headerData(c, Qt.Orientation.Horizontal) for c in range(model.columnCount())]
        rows = [" / ".join(str(model.index(r, c).data()) for c in range(model.columnCount())) for r in range(min(4, model.rowCount()))]
        notes.append(f"{name}: {model.rowCount()} rows; {heads}; " + " | ".join(rows))
    step.__name__ = "table_" + name.replace("-", "_")
    return step


def delimited_dialog():
    iface.openDataSourceManagerPage("delimitedtext")
    manager = next(w for w in QApplication.topLevelWidgets() if w.metaObject().className() == "QgsDataSourceManagerDialog")
    pages = manager.findChildren(QListWidget)[0]
    names = [pages.item(r).text() for r in range(pages.count())]
    pages.setCurrentRow(names.index("Delimited Text"))
    QApplication.processEvents()
    manager.resize(1000, 980)
    page = next(w for w in manager.findChildren(QWidget) if w.metaObject().className() == "QgsDelimitedTextSourceSelect")
    page.findChild(QgsFileWidget).setFilePath(str(DATA / "sleman_kecamatan_2025.csv"))
    QApplication.processEvents()
    found = {}
    for name, value in (("delimiterChars", True), ("cbxDelimSemicolon", True), ("cbxDelimComma", False), ("cbxPointIsComma", True),
                        ("cbxDetectTypes", True), ("cbxUseHeader", True), ("geomTypeNone", True)):
        w = page.findChild(QAbstractButton, name)
        found[name] = (w.text() if w else None)
        if w:
            w.setChecked(value)
    groups = [w for w in page.findChildren(QWidget) if w.metaObject().className() == "QgsCollapsibleGroupBox"]
    for g in groups:
        if g.title() in ("Record and Fields Options", "Geometry Definition"):
            from qgis.gui import QgsCollapsibleGroupBox
            sip.cast(g, QgsCollapsibleGroupBox).setCollapsed(False)
    notes.append("delimited text groups: " + " | ".join(g.title() for g in groups))
    QApplication.processEvents()
    notes.append(f"delimited text page '{manager.windowTitle()}': " + " | ".join(f"{k}={v}" for k, v in found.items()))
    s.manager = manager


def delimited_picture():
    s.manager.grab().save(str(s.OUT / "07-delimited.png"))
    s.manager.close()


def load_bps():
    uri = (DATA / "sleman_kecamatan_2025.csv").as_uri() + "?delimiter=;&decimalPoint=,&detectTypes=yes&geomType=none"
    s.bps = iface.addVectorLayer(uri, "sleman_kecamatan_2025", "delimitedtext")
    notes.append("bps detected: " + " | ".join(f"{f.name()} {f.typeName()}" for f in s.bps.fields()))


def join_bps_wrong():
    join(s.kec, s.bps, "WADMKC", "Kecamatan", "bps_")


def fix_bps():
    s.kec.removeJoin(s.bps.id())
    QgsProject.instance().removeMapLayer(s.bps.id())
    uri = (DATA / "sleman_kecamatan_2025_kec.csv").as_uri() + "?delimiter=;&detectTypes=no&geomType=none"
    s.bps = iface.addVectorLayer(uri, "sleman_kecamatan_2025_kec", "delimitedtext")
    join(s.kec, s.bps, "WADMKC", "Kecamatan", "bps_")
    s.kec.addExpressionField(TO_REAL.format("bps_Penduduk_ribu") + " * 1000", QgsField("penduduk_bps", QMetaType.Type.Double))
    s.kec.addExpressionField(TO_REAL.format("bps_Kepadatan"), QgsField("kepadatan_bps", QMetaType.Type.Double))
    context = QgsExpressionContext(QgsExpressionContextUtils.globalProjectLayerScopes(s.kec))
    total = 0
    for f in s.kec.getFeatures():
        total += f["penduduk_bps"]
        if f["WADMKC"] == "Sleman":
            notes.append(f"fixed: Sleman penduduk_bps {f['penduduk_bps']}, kepadatan_bps {f['kepadatan_bps']}")
    notes.append(f"fixed: sum of penduduk_bps over {s.kec.featureCount()} kecamatan {total}")


def write_notes():
    for d in s.tables:
        d.close()
    (s.OUT / "ch07-checks.txt").write_text("\n".join(notes) + "\n", encoding="utf-8")


KEC = ["WADMKC", "bps_Penduduk_ribu", "bps_Kepadatan", "bps_Sex_ratio"]
s.run("ch07", [s.light, folder, join_population, joins_page,
               table("07-desa-joined", "desa", ["KDEPUM", "WADMKD", "WADMKC", "LUASWH", "pop_jml", "kepadatan"], "kepadatan", True),
               delimited_dialog, delimited_picture, load_bps, table("07-bps-detected", "bps"),
               join_bps_wrong, table("07-kec-wrong", "kec", KEC, "WADMKC", True),
               fix_bps, table("07-kec-fixed", "kec", KEC + ["penduduk_bps", "kepadatan_bps"], "WADMKC", True), write_notes])
