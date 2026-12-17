# SPDX-License-Identifier: GPL-2.0-or-later
# Copyright (c) 2026 Lukas Bofinger
"""Generate reproducible UI previews with fictional data, not a real QGIS project."""
import os
import sys
import tempfile
import json
from pathlib import Path

os.environ["QT_QPA_PLATFORM"] = "offscreen"
profile = tempfile.TemporaryDirectory(prefix="qgis-layer-search-preview-")
os.environ["QGIS_CUSTOM_CONFIG_PATH"] = profile.name
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from qgis.core import QgsApplication, QgsProject, QgsVectorLayer, QgsFeature, QgsGeometry, QgsSettings
from qgis.PyQt.QtWidgets import QMainWindow
from qgis.PyQt.QtCore import Qt, QLocale
from qgis.PyQt.QtTest import QTest
from kartier_suche.plugin import SearchDock, ConfigDialog, SCOPE, KEY, COLUMN_KEY, ZOOM_KEY

app = QgsApplication([], False)
app.initQgis()
project = QgsProject.instance()

class PreviewInterface:
    def __init__(self):
        self.window = QMainWindow()

    def mainWindow(self):
        return self.window


def make_layer(name, field_names, rows):
    fields = "&".join("field=" + field + ":string" for field in field_names)
    layer = QgsVectorLayer("Point?crs=EPSG:3857&" + fields, name, "memory")
    for number, row in enumerate(rows):
        feature = QgsFeature(layer.fields())
        feature.setAttributes(list(row))
        feature.setGeometry(QgsGeometry.fromWkt(f"POINT ({number * 10} 0)"))
        layer.dataProvider().addFeatures([feature])
    layer.updateExtents()
    project.addMapLayer(layer)
    return layer


def capture(language):
    project.clear()
    QgsSettings().remove(COLUMN_KEY)
    QgsSettings().remove(ZOOM_KEY)
    QgsApplication.setLocale(QLocale(language))
    german = language.startswith("de")
    fields = ("Feldnummer", "Referenznummer") if german else ("Field_ID", "Reference")
    names = ("Kartierpunkte", "Biotopflächen", "Mähwiesen") if german else ("Survey points", "Habitat areas", "Meadows")
    data = [
        [("DEMO-101", "REF-001"), ("DEMO-102", "REF-002"), ("DEMO-103", "REF-003")],
        [("DEMO-105", "REF-005"), ("DEMO-106", "REF-006")],
        [("DEMO-108", "REF-008"), ("DEMO-209", "REF-009")],
    ]
    layers = [make_layer(name, fields, rows) for name, rows in zip(names, data)]
    project.writeEntry(SCOPE, KEY, json.dumps([{"layer": layer.id(), "fields": list(fields)} for layer in layers]))
    iface = PreviewInterface()
    dock = SearchDock(iface)
    iface.window.addDockWidget(Qt.RightDockWidgetArea, dock)
    iface.window.resize(620, 480)
    iface.window.show()
    dock.show()
    dock.search.setText("DEMO-10")
    QTest.qWait(120)
    dock.table.setColumnWidth(0, 245)
    dock.select_result(0)
    app.processEvents()
    suffix = "de" if german else "en"
    assert dock.grab().save(str(ROOT / "docs" / f"search-{suffix}.png"))
    dialog = ConfigDialog(project, dock.config, dock)
    dialog.show()
    QTest.qWait(60)
    app.processEvents()
    assert dialog.grab().save(str(ROOT / "docs" / f"settings-{suffix}.png"))
    dialog.close()
    dock.dispose()
    iface.window.close()
    dock.deleteLater()
    app.processEvents()


capture("de_DE")
capture("en_US")
profile.cleanup()
os._exit(0)
