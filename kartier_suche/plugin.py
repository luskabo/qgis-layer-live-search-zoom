# SPDX-License-Identifier: GPL-2.0-or-later
# Copyright (c) 2026 Lukas Bofinger
"""Projektbezogene Live-Suche für QGIS 3.40+."""
import json
from html import escape
import os
import re
import unicodedata
from dataclasses import dataclass

from qgis.PyQt.QtCore import QAbstractTableModel, QEvent, QModelIndex, Qt, QTimer
from qgis.PyQt.QtGui import QIcon
from qgis.PyQt.QtWidgets import (
    QAction, QAbstractItemView, QComboBox, QDialog, QDialogButtonBox,
    QDockWidget, QGridLayout, QHBoxLayout, QHeaderView, QLabel,
    QLineEdit, QListWidget, QListWidgetItem, QMenu, QMessageBox, QPushButton, QScrollArea,
    QTableView, QVBoxLayout, QWidget,
)
from qgis.core import (
    QgsApplication,
    QgsCoordinateTransform, QgsFeatureRequest, QgsPointXY, QgsProject,
    QgsSettings, QgsVariantUtils, QgsVectorLayer,
)

SCOPE = "KartierSuche"
KEY = "/LayerKonfiguration"
MAX_LAYERS = 10
COLUMN_KEY = "KartierSuche/columns_v12"
ZOOM_KEY = "KartierSuche/zoom_percent"
COLUMN_NAMES = (("Suchwert", "Search value"), ("Layer", "Layer"), ("Suchwert-Detail", "Search value details"))
DEFAULT_VISIBLE = (0, 1)
DEFAULT_WIDTHS = (245, 160, 280)
def tr(de, en):
    """Use German for German QGIS locales, English as the fallback."""
    return de if QgsApplication.locale().lower().startswith("de") else en


def plugin_name():
    return tr("Layer Live-Suche & Zoom", "Layer Live Search & Zoom")


def menu_name():
    return plugin_name().replace("&", "&&")


def normalized(value):
    return unicodedata.normalize("NFKC", str(value)).casefold().strip()


def compact(value):
    value = normalized(value).replace("ä", "ae").replace("ö", "oe").replace("ü", "ue")
    return re.sub(r"[^a-z0-9]", "", value)


def text_value(value):
    if value is None or QgsVariantUtils.isNull(value):
        return ""
    return str(value)


def available_layers(project):
    return sorted(
        (layer for layer in project.mapLayers().values()
         if isinstance(layer, QgsVectorLayer) and layer.isValid() and layer.isSpatial()),
        key=lambda layer: normalized(layer.name()),
    )


FIELD_KEYS = (
    {"feldnummer", "feldnr", "feldnum", "feldno", "feldid", "fieldnumber", "fieldnr"},
    {"biotopnummer", "biotopnr", "biotopnum", "biotopno", "biotopid",
     "kenr", "kenummer", "maehwiesennummer", "maehwiesenr", "maehwiesennr",
     "mwnr", "mwnummer", "lrtnr", "objektnummer", "objektnr"},
)


def suggested_fields(layer):
    chosen = []
    for group in FIELD_KEYS:
        for i, field in enumerate(layer.fields()):
            if compact(field.name()) in group or compact(layer.attributeAlias(i)) in group:
                if field.name() not in chosen:
                    chosen.append(field.name())
    return chosen


def default_config(project):
    selected = []
    for layer in available_layers(project):
        name = compact(layer.name())
        if ("biotop" in name and ("punkt" in name or "bestand" in name)) or (
            "maehwiese" in name and "bestand" in name
        ):
            fields = suggested_fields(layer)
            selected.append({"layer": layer.id(), "fields": fields})
    return selected[:MAX_LAYERS]


def read_config(project):
    raw, exists = project.readEntry(SCOPE, KEY, "")
    if not exists:
        return default_config(project)
    try:
        config = json.loads(raw)
        if isinstance(config, list):
            return [
                {"layer": row["layer"], "fields": [f for f in row["fields"] if isinstance(f, str)]}
                for row in config[:MAX_LAYERS]
                if isinstance(row, dict) and isinstance(row.get("layer"), str)
                and isinstance(row.get("fields"), list)
            ]
    except (ValueError, TypeError):
        pass
    return default_config(project)


class FieldDialog(QDialog):
    def __init__(self, layer, selected, parent):
        super().__init__(parent)
        self.setWindowTitle(tr("Suchfelder – ", "Search fields – ") + layer.name())
        self.resize(430, 450)
        layout = QVBoxLayout(self)
        layout.addWidget(QLabel(tr("Wähle alle Attributfelder aus, die durchsucht werden sollen.", "Choose all attribute fields to search.")))
        self.list = QListWidget()
        self.list.setSelectionMode(QAbstractItemView.NoSelection)
        for i, field in enumerate(layer.fields()):
            alias = layer.attributeAlias(i)
            name = field.name()
            label = f"{alias} ({name})" if alias and alias != name else name
            item = QListWidgetItem(label)
            item.setData(Qt.UserRole, name)
            item.setFlags(item.flags() | Qt.ItemIsUserCheckable)
            item.setCheckState(Qt.Checked if name in selected else Qt.Unchecked)
            self.list.addItem(item)
        layout.addWidget(self.list)
        buttons = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)

    def fields(self):
        return [self.list.item(i).data(Qt.UserRole) for i in range(self.list.count())
                if self.list.item(i).checkState() == Qt.Checked]


class ConfigDialog(QDialog):
    def __init__(self, project, config, parent):
        super().__init__(parent)
        self.project = project
        self.setWindowTitle(plugin_name() + tr(" – Einstellungen", " – Settings"))
        self.resize(760, 550)
        self.selected = [[] for _ in range(MAX_LAYERS)]
        self.combos, self.buttons, self.labels = [], [], []
        layout = QVBoxLayout(self)
        title = QLabel(tr("Wähle bis zu zehn Layer und beliebig viele Suchfelder pro Layer.", "Choose up to ten layers and one or more searchable fields per layer."))
        title.setWordWrap(True)
        layout.addWidget(title)
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        grid_body = QWidget()
        grid = QGridLayout(grid_body)
        grid.setContentsMargins(2, 2, 2, 2)
        grid.setColumnStretch(1, 2)
        grid.setColumnStretch(3, 3)
        grid.addWidget(QLabel("Layer"), 0, 1)
        grid.addWidget(QLabel(tr("Durchsuchte Felder", "Search fields")), 0, 3)
        layers = available_layers(project)
        for i in range(MAX_LAYERS):
            combo = QComboBox()
            combo.addItem(tr("— Nicht verwenden —", "— Not used —"), "")
            for layer in layers:
                combo.addItem(layer.name(), layer.id())
            row = config[i] if i < len(config) else {}
            index = combo.findData(row.get("layer", ""))
            if index >= 0:
                combo.setCurrentIndex(index)
            self.selected[i] = list(row.get("fields", [])) if index > 0 else []
            button = QPushButton(tr("Felder wählen…", "Choose fields…"))
            label = QLabel()
            label.setWordWrap(True)
            label.setTextFormat(Qt.PlainText)
            label.setMinimumWidth(140)
            self.combos.append(combo)
            self.buttons.append(button)
            self.labels.append(label)
            grid.addWidget(QLabel(f"{i + 1}."), i + 1, 0)
            grid.addWidget(combo, i + 1, 1)
            grid.addWidget(button, i + 1, 2)
            grid.addWidget(label, i + 1, 3)
            combo.currentIndexChanged.connect(lambda _index, slot=i: self.layer_changed(slot))
            button.clicked.connect(lambda _checked=False, slot=i: self.choose_fields(slot))
            self.update_row(i)
        grid.setRowStretch(MAX_LAYERS + 1, 1)
        scroll.setWidget(grid_body)
        layout.addWidget(scroll, 1)
        note = QLabel(tr("Die Einstellung wird in diesem QGIS-Projekt gespeichert. Speichere danach das Projekt.", "The configuration is stored in this QGIS project. Save the project afterward."))
        note.setWordWrap(True)
        layout.addWidget(note)
        buttons = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        buttons.accepted.connect(self.validate)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)

    def current_layer(self, slot):
        return self.project.mapLayer(self.combos[slot].currentData())

    def update_row(self, slot):
        layer = self.current_layer(slot)
        self.buttons[slot].setEnabled(layer is not None)
        if layer:
            fields = layer.fields()
            valid = [name for name in self.selected[slot] if fields.indexFromName(name) >= 0]
            self.selected[slot] = valid
            names = [layer.attributeAlias(fields.indexFromName(name)) or name for name in valid]
            self.labels[slot].setText(", ".join(names) if names else tr("Keine Felder ausgewählt", "No fields selected"))
            self.labels[slot].setToolTip(", ".join(valid))
        else:
            self.labels[slot].setText("")

    def layer_changed(self, slot):
        layer = self.current_layer(slot)
        self.selected[slot] = suggested_fields(layer) if layer else []
        self.update_row(slot)

    def choose_fields(self, slot):
        layer = self.current_layer(slot)
        if layer is None:
            return
        dialog = FieldDialog(layer, self.selected[slot], self)
        if dialog.exec_() == QDialog.Accepted:
            self.selected[slot] = dialog.fields()
            self.update_row(slot)

    def config(self):
        return [{"layer": combo.currentData(), "fields": list(self.selected[i])}
                for i, combo in enumerate(self.combos) if combo.currentData()]

    def validate(self):
        config = self.config()
        ids = [row["layer"] for row in config]
        if len(set(ids)) != len(ids):
            QMessageBox.warning(self, tr("Einstellungen", "Settings"), tr("Bitte jeden Layer nur einmal auswählen.", "Select each layer only once."))
            return
        if any(not row["fields"] for row in config):
            QMessageBox.warning(self, tr("Einstellungen", "Settings"), tr("Bitte für jeden ausgewählten Layer mindestens ein Suchfeld wählen.", "Choose at least one search field for each selected layer."))
            return
        self.accept()


@dataclass(frozen=True)
class Record:
    layer_id: str
    layer_name: str
    fid: int
    values: tuple
    searchable: str

    def display(self, tokens):
        values = [value for _, value in self.values if value]
        if not values:
            return ""
        if not tokens:
            return values[0]
        # Wenn ein Feld die ganze Suche beantwortet, nur diese Werte zeigen.
        # Andernfalls die Felder zeigen, die zu den Suchwörtern beitragen.
        whole = [v for v in values if all(t in normalized(v) for t in tokens)]
        relevant = whole or [v for v in values if any(t in normalized(v) for t in tokens)]
        return "  ·  ".join(dict.fromkeys(relevant or values[:1]))

    @property
    def labeled_values(self):
        return "  ·  ".join(f"{label}: {value}" for label, value in self.values if value)

    @property
    def details(self):
        return "\n".join(f"{label}: {value or '—'}" for label, value in self.values)


class ResultsModel(QAbstractTableModel):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.records = []
        self.tokens = ()

    def replace(self, records, tokens=()):
        self.beginResetModel()
        self.records = records
        self.tokens = tuple(tokens)
        self.endResetModel()

    def rowCount(self, parent=QModelIndex()):
        return 0 if parent.isValid() else len(self.records)

    def columnCount(self, parent=QModelIndex()):
        return 0 if parent.isValid() else len(COLUMN_NAMES)

    def data(self, index, role=Qt.DisplayRole):
        if not index.isValid() or not (0 <= index.row() < len(self.records)):
            return None
        record = self.records[index.row()]
        if role == Qt.DisplayRole:
            if index.column() == 0:
                return record.display(self.tokens)
            if index.column() == 1:
                return record.layer_name
            if index.column() == 2:
                return record.labeled_values
        if role == Qt.ToolTipRole:
            return "<qt>" + escape(f"{record.layer_name}\n{record.details}").replace("\n", "<br>") + "</qt>"
        return None

    def headerData(self, section, orientation, role=Qt.DisplayRole):
        if orientation == Qt.Horizontal and role == Qt.DisplayRole:
            return tr(*COLUMN_NAMES[section]) if 0 <= section < len(COLUMN_NAMES) else None
        return None


class SearchDock(QDockWidget):
    def __init__(self, iface):
        super().__init__(plugin_name(), iface.mainWindow())
        self.setObjectName("KartierSucheDock")
        self.iface = iface
        self.project = QgsProject.instance()
        self.config = read_config(self.project)
        self.all_records = []
        self.connections = []
        self.warning = ""
        self.active_count = 0
        self.last_filter = None

        body = QWidget()
        layout = QVBoxLayout(body)
        layout.setContentsMargins(8, 8, 8, 8)
        search_row = QHBoxLayout()
        self.search = QLineEdit()
        self.search.setPlaceholderText(tr("Feldnummer, Biotopnummer oder Suchwert …", "ID, name or other attribute value …"))
        self.search.setClearButtonEnabled(True)
        self.search.setToolTip(tr("Live-Suche: Teilwerte und mehrere Suchwörter sind möglich. ↓ zu den Treffern.", "Live search: partial values and multiple words are supported. ↓ to results."))
        self.settings = QPushButton(tr("Einstellungen", "Settings"))
        self.settings.setToolTip(tr("Bis zu zehn Layer und deren Suchfelder auswählen", "Choose up to ten layers and their search fields"))
        search_row.addWidget(self.search, 1)
        search_row.addWidget(self.settings)
        layout.addLayout(search_row)

        scope_row = QHBoxLayout()
        self.scope = QComboBox()
        self.scope.addItem(tr("Alle Suchlayer", "All search layers"), "")
        self.refresh = QPushButton(tr("Aktualisieren", "Refresh"))
        self.refresh.setToolTip(tr("Suchdaten neu aus den Layern laden", "Reload search data from the layers"))
        self.columns_button = QPushButton(tr("Spalten", "Columns"))
        self.columns_button.setToolTip(tr("Spalten ein- und ausblenden; Überschriften zum Verschieben ziehen", "Show or hide columns; drag headers to reorder"))
        scope_row.addWidget(self.scope, 1)
        scope_row.addWidget(self.refresh)
        scope_row.addWidget(self.columns_button)
        layout.addLayout(scope_row)

        self.status = QLabel()
        self.status.setWordWrap(True)
        self.status.setTextFormat(Qt.PlainText)
        layout.addWidget(self.status)
        self.model = ResultsModel(self)
        self.table = QTableView()
        self.table.setModel(self.model)
        self.table.setSelectionBehavior(QAbstractItemView.SelectRows)
        self.table.setSelectionMode(QAbstractItemView.SingleSelection)
        self.table.setEditTriggers(QAbstractItemView.NoEditTriggers)
        self.table.setAlternatingRowColors(True)
        self.table.setWordWrap(False)
        self.table.verticalHeader().hide()
        header = self.table.horizontalHeader()
        header.setSectionResizeMode(QHeaderView.Interactive)
        header.setSectionsMovable(True)
        header.setFirstSectionMovable(True)
        header.setStretchLastSection(True)
        header.setToolTip(tr("Spaltenüberschriften ziehen, um die Reihenfolge zu ändern.", "Drag column headers to reorder them."))
        self.setup_columns()
        layout.addWidget(self.table, 1)

        self.detail = QLabel(tr("↓ zur Trefferliste · Enter oder Doppelklick zum Zoomen.", "↓ to results · Enter or double-click to zoom."))
        self.detail.setWordWrap(True)
        self.detail.setTextFormat(Qt.PlainText)
        layout.addWidget(self.detail)

        zoom_row = QHBoxLayout()
        self.zoom_button = QPushButton(tr("Zum Objekt zoomen", "Zoom to feature"))
        self.zoom_button.setToolTip(tr("Auf den ausgewählten Treffer zoomen (Enter in der Trefferliste)", "Zoom to the selected result (Enter in the results list)"))
        self.zoom_button.setEnabled(False)
        self.zoom_percent = QComboBox()
        for pct in (100, 50, 20):
            self.zoom_percent.addItem(f"{pct} %", pct)
        self.zoom_percent.setToolTip(
            tr("Ungefährer Anteil des Objekts am Kartenausschnitt. 100 % = einpassen, "
               "50 % = doppelte Kartenausdehnung, 20 % = fünffache Kartenausdehnung. "
               "Bei Punkten wird der Maßstab entsprechend angepasst.",
               "Approximate share of the map occupied by the feature. 100% = fit, "
               "50% = double the map extent, 20% = five times the map extent. "
               "For point features, the map scale is adjusted accordingly.")
        )
        saved = QgsSettings().value(ZOOM_KEY, 50, type=int)
        zoom_index = self.zoom_percent.findData(saved)
        self.zoom_percent.setCurrentIndex(zoom_index if zoom_index >= 0 else 1)
        self.zoom_percent.currentIndexChanged.connect(self.save_zoom)
        zoom_row.addWidget(self.zoom_button, 1)
        zoom_row.addWidget(QLabel("Zoom:"))
        zoom_row.addWidget(self.zoom_percent)
        layout.addLayout(zoom_row)
        self.setWidget(body)
        self.resize(550, 520)

        self.filter_timer = QTimer(self)
        self.filter_timer.setSingleShot(True)
        self.filter_timer.setInterval(70)
        self.filter_timer.timeout.connect(self.apply_filter)
        self.reload_timer = QTimer(self)
        self.reload_timer.setSingleShot(True)
        self.reload_timer.setInterval(250)
        self.reload_timer.timeout.connect(self.rebuild)
        self.search.textChanged.connect(lambda _: self.filter_timer.start())
        self.search.returnPressed.connect(self.zoom_first)
        self.search.installEventFilter(self)
        self.table.installEventFilter(self)
        self.scope.currentIndexChanged.connect(self.apply_filter)
        self.settings.clicked.connect(self.open_settings)
        self.refresh.clicked.connect(self.rebuild)
        self.zoom_button.clicked.connect(self.zoom_selected)
        self.table.doubleClicked.connect(self.zoom_clicked)
        self.table.selectionModel().selectionChanged.connect(self.selection_changed)

        self.project.readProject.connect(self.project_changed)
        self.project.cleared.connect(self.project_changed)
        self.project.layersAdded.connect(self.layers_changed)
        self.project.layersRemoved.connect(self.layers_changed)
        self.rebuild()

    def setup_columns(self):
        header = self.table.horizontalHeader()
        self.columns_menu = QMenu(self.columns_button)
        self.column_actions = []
        for logical, name in enumerate(COLUMN_NAMES):
            action = self.columns_menu.addAction(tr(*name))
            action.setCheckable(True)
            action.triggered.connect(lambda checked, col=logical: self.set_column_visible(col, checked))
            self.column_actions.append(action)
        self.columns_menu.addSeparator()
        self.columns_menu.addAction(tr("Standardansicht wiederherstellen", "Restore default view"), self.reset_columns)
        self.columns_button.setMenu(self.columns_menu)
        self.columns_menu.aboutToShow.connect(self.sync_column_menu)
        header.setContextMenuPolicy(Qt.CustomContextMenu)
        header.customContextMenuRequested.connect(
            lambda pos: self.columns_menu.exec_(header.mapToGlobal(pos))
        )
        self.restore_columns()
        header.sectionMoved.connect(lambda *_: self.save_columns())

    def visible_columns(self):
        header = self.table.horizontalHeader()
        return [header.logicalIndex(i) for i in range(len(COLUMN_NAMES))
                if not self.table.isColumnHidden(header.logicalIndex(i))]

    def restore_columns(self):
        self.apply_columns(list(range(len(COLUMN_NAMES))), list(DEFAULT_VISIBLE))
        raw = QgsSettings().value(COLUMN_KEY, "", type=str)
        try:
            pref = json.loads(raw)
            order, visible = pref["order"], pref["visible"]
            if (sorted(order) == list(range(len(COLUMN_NAMES))) and visible
                    and all(i in range(len(COLUMN_NAMES)) for i in visible)):
                self.apply_columns(order, visible)
        except (ValueError, KeyError, TypeError):
            pass
        self.sync_column_menu()

    def apply_columns(self, order, visible):
        header = self.table.horizontalHeader()
        previous = header.blockSignals(True)
        for logical in range(len(COLUMN_NAMES)):
            self.table.setColumnHidden(logical, False)
            self.table.setColumnWidth(logical, DEFAULT_WIDTHS[logical])
        for visual, logical in enumerate(order):
            old = header.visualIndex(logical)
            if old != visual:
                header.moveSection(old, visual)
        for logical in range(len(COLUMN_NAMES)):
            self.table.setColumnHidden(logical, logical not in visible)
        header.blockSignals(previous)

    def sync_column_menu(self):
        visible = self.visible_columns()
        for logical, action in enumerate(self.column_actions):
            action.setChecked(logical in visible)
            action.setEnabled(logical not in visible or len(visible) > 1)

    def set_column_visible(self, logical, visible):
        if not visible and logical in self.visible_columns() and len(self.visible_columns()) <= 1:
            self.sync_column_menu()
            return
        selected = self.table.currentIndex().row()
        self.table.setColumnHidden(logical, not visible)
        self.sync_column_menu()
        self.save_columns()
        if selected >= 0:
            self.select_result(selected)

    def save_columns(self):
        header = self.table.horizontalHeader()
        prefs = {"order": [header.logicalIndex(i) for i in range(len(COLUMN_NAMES))],
                 "visible": self.visible_columns()}
        QgsSettings().setValue(COLUMN_KEY, json.dumps(prefs))

    def reset_columns(self):
        selected = self.table.currentIndex().row()
        self.apply_columns(list(range(len(COLUMN_NAMES))), list(DEFAULT_VISIBLE))
        self.sync_column_menu()
        self.save_columns()
        if selected >= 0:
            self.select_result(selected)

    def save_zoom(self, *_):
        QgsSettings().setValue(ZOOM_KEY, int(self.zoom_percent.currentData()))

    def project_changed(self, *_):
        self.config = read_config(self.project)
        self.search.clear()
        self.reload_timer.start()

    def layers_changed(self, *_):
        self.config = read_config(self.project)
        self.reload_timer.start()

    def open_settings(self):
        dialog = ConfigDialog(self.project, self.config, self)
        if dialog.exec_() == QDialog.Accepted:
            config = dialog.config()
            self.project.writeEntry(SCOPE, KEY, json.dumps(config, ensure_ascii=False))
            self.project.setDirty(True)
            self.config = config
            self.rebuild()

    def disconnect_layers(self):
        for signal in self.connections:
            try:
                signal.disconnect(self.schedule_reload)
            except (TypeError, RuntimeError):
                pass
        self.connections.clear()

    def schedule_reload(self, *_):
        self.reload_timer.start()

    def rebuild(self):
        self.reload_timer.stop()
        self.filter_timer.stop()
        self.disconnect_layers()
        records, warnings, active = [], [], []
        previous_scope = self.scope.currentData()
        self.scope.blockSignals(True)
        self.scope.clear()
        self.scope.addItem(tr("Alle Suchlayer", "All search layers"), "")
        seen_layer_ids = set()
        for row in self.config[:MAX_LAYERS]:
            if row["layer"] in seen_layer_ids:
                continue
            seen_layer_ids.add(row["layer"])
            layer = self.project.mapLayer(row["layer"])
            if not isinstance(layer, QgsVectorLayer) or not layer.isValid() or not layer.isSpatial():
                warnings.append(tr("Ein konfigurierter Layer fehlt.", "A configured layer is missing."))
                continue
            fields = layer.fields()
            indices = [fields.indexFromName(name) for name in row["fields"]]
            missing = len([idx for idx in indices if idx < 0])
            indices = list(dict.fromkeys(idx for idx in indices if idx >= 0))
            if missing:
                warnings.append(f"{layer.name()}: " + tr("Suchfeld fehlt.", "Search field is missing."))
            if not indices:
                warnings.append(f"{layer.name()}: " + tr("Suchfelder wählen.", "Choose search fields."))
                continue
            active.append(layer)
            self.scope.addItem(layer.name(), layer.id())
            labels = [layer.attributeAlias(idx) or fields[idx].name() for idx in indices]
            req = QgsFeatureRequest()
            req.setFlags(QgsFeatureRequest.NoGeometry)
            req.setSubsetOfAttributes(indices)
            try:
                for feature in layer.getFeatures(req):
                    values = tuple((label, text_value(feature[idx])) for label, idx in zip(labels, indices))
                    search_values = [value for _, value in values if value]
                    if not search_values:
                        continue
                    records.append(Record(
                        layer.id(), layer.name(), feature.id(), values,
                        " ".join(normalized(value) for value in search_values),
                    ))
            except Exception:
                warnings.append(f"{layer.name()}: " + tr("Daten konnten nicht vollständig gelesen werden.", "Could not read all data."))
            for signal_name in ("attributeValueChanged", "featureAdded", "featureDeleted",
                                "geometryChanged", "editingStopped", "updatedFields",
                                "nameChanged", "dataChanged", "subsetStringChanged",
                                "afterCommitChanges", "afterRollBack"):
                signal = getattr(layer, signal_name, None)
                if signal is not None:
                    try:
                        signal.connect(self.schedule_reload)
                        self.connections.append(signal)
                    except (TypeError, RuntimeError):
                        pass
        scope_idx = self.scope.findData(previous_scope)
        self.scope.setCurrentIndex(max(0, scope_idx))
        self.scope.blockSignals(False)
        self.active_count = len(active)
        self.warning = " ".join(dict.fromkeys(warnings))
        self.all_records = records
        self.apply_filter()

    def apply_filter(self, *_):
        self.filter_timer.stop()
        tokens = normalized(self.search.text()).split()
        scope = self.scope.currentData()
        filter_key = (tuple(tokens), scope)
        previous = self.table.currentIndex()
        previous_id = None
        # Eine Datenaktualisierung soll die aktuelle Auswahl möglichst behalten.
        # Bei einer neuen Suche ist dagegen der erste Treffer sofort aktiv.
        if (filter_key == self.last_filter and previous.isValid()
                and previous.row() < len(self.model.records)):
            record = self.model.records[previous.row()]
            previous_id = (record.layer_id, record.fid)
        self.last_filter = filter_key
        matches = [record for record in self.all_records
                   if (not scope or record.layer_id == scope)
                   and all(token in record.searchable for token in tokens)]
        query = " ".join(tokens)
        if query:
            def priority(record):
                return 0 if any(normalized(value) == query for _, value in record.values) else 1
            matches.sort(key=priority)
        self.model.replace(matches, tokens)
        if matches:
            row = next((i for i, record in enumerate(matches)
                        if (record.layer_id, record.fid) == previous_id), 0)
            self.select_result(row)
        self.selection_changed()
        if not self.active_count:
            message = tr("Noch keine Suchlayer eingerichtet. Öffne die Einstellungen.", "No search layers configured. Open Settings.")
        else:
            result_word = "result" if len(matches) == 1 else "results"
            layer_word = "search layer" if self.active_count == 1 else "search layers"
            message = tr(f"{len(matches):,} Treffer · {self.active_count} Suchlayer".replace(",", "."),
                         f"{len(matches):,} {result_word} · {self.active_count} {layer_word}")
        if self.warning:
            message += "\n" + self.warning
        self.status.setText(message)

    def select_result(self, row):
        if not 0 <= row < len(self.model.records):
            return
        visible = self.visible_columns()
        if not visible:
            return
        index = self.model.index(row, visible[0])
        self.table.setCurrentIndex(index)
        self.table.selectRow(row)
        self.table.setCurrentIndex(index)
        self.table.scrollTo(index)

    def selection_changed(self, *_):
        index = self.table.currentIndex()
        has_selection = bool(self.table.selectionModel().selectedRows())
        self.zoom_button.setEnabled(has_selection and index.isValid())
        if has_selection and index.isValid() and index.row() < len(self.model.records):
            self.detail.setText(self.model.records[index.row()].details)
        else:
            self.detail.setText(tr("↓ zur Trefferliste · Enter oder Doppelklick zum Zoomen.", "↓ to results · Enter or double-click to zoom."))

    def eventFilter(self, watched, event):
        if event.type() in (QEvent.KeyPress, QEvent.ShortcutOverride):
            key = event.key()
            modifiers = event.modifiers() & (Qt.ControlModifier | Qt.AltModifier | Qt.ShiftModifier | Qt.MetaModifier)
            if not modifiers:
                from_search = watched is self.search and key == Qt.Key_Down
                from_table = watched is self.table and key in (Qt.Key_Return, Qt.Key_Enter)
                back_to_search = (watched is self.table and key == Qt.Key_Up
                                  and self.table.currentIndex().row() <= 0)
                if from_search or from_table or back_to_search:
                    # Verhindert, dass globale QGIS-Tastenkürzel diese Tasten abfangen.
                    event.accept()
                    if event.type() == QEvent.ShortcutOverride:
                        return True
                    if from_search:
                        if self.filter_timer.isActive():
                            self.apply_filter()
                        if self.model.records:
                            self.select_result(0)
                            self.table.setFocus(Qt.OtherFocusReason)
                    elif from_table:
                        if not event.isAutoRepeat():
                            self.zoom_selected()
                    else:
                        self.search.setFocus(Qt.OtherFocusReason)
                    return True
        return super().eventFilter(watched, event)

    def zoom_first(self):
        if self.filter_timer.isActive():
            self.apply_filter()
        if len(self.model.records) == 1:
            self.select_result(0)
            self.zoom_index(self.model.index(0, 0))
        elif self.model.records:
            self.select_result(0)
            self.table.setFocus(Qt.OtherFocusReason)

    def zoom_selected(self):
        if self.filter_timer.isActive():
            self.apply_filter()
        if self.table.selectionModel().selectedRows():
            self.zoom_index(self.table.currentIndex())

    def zoom_clicked(self, index):
        if self.filter_timer.isActive():
            self.apply_filter()
            return
        self.zoom_index(index)

    def zoom_index(self, index):
        if not index.isValid() or not (0 <= index.row() < len(self.model.records)):
            return
        record = self.model.records[index.row()]
        layer = self.project.mapLayer(record.layer_id)
        if not isinstance(layer, QgsVectorLayer):
            self.rebuild()
            return
        try:
            feature = layer.getFeature(record.fid)
            if not feature.isValid() or not feature.hasGeometry() or feature.geometry().isEmpty():
                self.iface.messageBar().pushWarning(plugin_name(), tr("Das Objekt fehlt oder hat keine Geometrie.", "The feature is missing or has no geometry."))
                self.schedule_reload()
                return
            canvas = self.iface.mapCanvas()
            geom = feature.geometry()
            transform = QgsCoordinateTransform(layer.crs(), canvas.mapSettings().destinationCrs(), self.project)
            rect = transform.transformBoundingBox(geom.boundingBox())
            percent = int(self.zoom_percent.currentData() or 50)
            factor = 100.0 / percent
            if rect.width() <= 0 and rect.height() <= 0:
                canvas.setCenter(QgsPointXY(rect.center()))
                canvas.zoomScale(1500 * factor)
            else:
                # Eine horizontale/vertikale Linie hat evtl. eine Ausdehnung von Null
                # in einer Dimension. Mit kleinem Puffer bleibt auch sie einpassbar.
                if rect.isEmpty():
                    rect.grow(max(rect.width(), rect.height()) * 0.01)
                rect.scale(factor)
                canvas.zoomToFeatureExtent(rect)
            canvas.refresh()
            canvas.flashGeometries([geom], layer.crs())
        except Exception as exc:
            self.iface.messageBar().pushWarning(plugin_name(), tr(f"Zoom nicht möglich: {exc}", f"Could not zoom: {exc}"))

    def dispose(self):
        self.filter_timer.stop()
        self.reload_timer.stop()
        self.disconnect_layers()
        for signal, slot in (
            (self.project.readProject, self.project_changed),
            (self.project.cleared, self.project_changed),
            (self.project.layersAdded, self.layers_changed),
            (self.project.layersRemoved, self.layers_changed),
        ):
            try:
                signal.disconnect(slot)
            except (TypeError, RuntimeError):
                pass


class KartierSuche:
    def __init__(self, iface):
        self.iface = iface
        self.dock = None
        self.action = None

    def initGui(self):
        icon = QIcon(os.path.join(os.path.dirname(__file__), "icon.svg"))
        self.menu_name = menu_name()
        self.action = QAction(icon, self.menu_name, self.iface.mainWindow())
        self.action.setObjectName("KartierSucheAction")
        self.action.setIconVisibleInMenu(True)
        self.action.setToolTip(plugin_name() + tr(" öffnen", " – Open"))
        self.action.triggered.connect(self.show_dock)
        self.iface.addPluginToMenu(self.menu_name, self.action)
        self.iface.addToolBarIcon(self.action)

    def show_dock(self, *_):
        if self.dock is None:
            self.dock = SearchDock(self.iface)
            self.iface.addDockWidget(Qt.RightDockWidgetArea, self.dock)
        self.dock.show()
        self.dock.raise_()
        self.dock.search.setFocus()
        self.dock.search.selectAll()

    def unload(self):
        if self.dock is not None:
            self.dock.dispose()
            self.iface.removeDockWidget(self.dock)
            self.dock.deleteLater()
            self.dock = None
        if self.action is not None:
            self.iface.removePluginMenu(self.menu_name, self.action)
            self.iface.removeToolBarIcon(self.action)
            self.action.deleteLater()
            self.action = None
