# SPDX-License-Identifier: GPL-2.0-or-later
# Copyright (c) 2026 Lukas Bofinger
"""Integration tests with synthetic in-memory QGIS layers; no real project data."""
import os
import sys
import tempfile
from pathlib import Path
profile = tempfile.TemporaryDirectory(prefix="qgis-layer-search-test-")
os.environ["QGIS_CUSTOM_CONFIG_PATH"] = profile.name
os.environ["QT_QPA_PLATFORM"] = "offscreen"
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from qgis.core import QgsApplication, QgsProject, QgsVectorLayer, QgsFeature, QgsGeometry, QgsCoordinateReferenceSystem, QgsSettings
from qgis.gui import QgsMapCanvas
from qgis.PyQt.QtWidgets import QMainWindow
from qgis.PyQt.QtCore import Qt, QLocale
from qgis.PyQt.QtTest import QTest
from kartier_suche.plugin import SearchDock, ConfigDialog, FieldDialog, SCOPE, KEY, read_config, suggested_fields, KartierSuche, COLUMN_KEY, ZOOM_KEY
import json

app=QgsApplication([],False)
app.initQgis()
QgsApplication.setLocale(QLocale("de_DE"))
QgsSettings().remove(COLUMN_KEY)
QgsSettings().remove(ZOOM_KEY)
p=QgsProject.instance()
class Bar:
    def pushWarning(self,*args):
        raise AssertionError(args)
class Iface:
    def __init__(self):
        self.window=QMainWindow()
        self.canvas=QgsMapCanvas(self.window)
        self.canvas.resize(800,600)
        self.canvas.setDestinationCrs(QgsCoordinateReferenceSystem("EPSG:25832"))
    def mainWindow(self): return self.window
    def mapCanvas(self): return self.canvas
    def messageBar(self): return Bar()
    def addPluginToMenu(self,*args): pass
    def addToolBarIcon(self,*args): pass
    def addDockWidget(self, area, dock): self.window.addDockWidget(area,dock)
    def removeDockWidget(self,dock): self.window.removeDockWidget(dock)
    def removePluginMenu(self,*args): pass
    def removeToolBarIcon(self,*args): pass

def layer(name, geom_type, data):
    l=QgsVectorLayer(f"{geom_type}?crs=EPSG:25832&field=Feldnummer:string&field=KE_NR:string&field=Beschreibung:string", name, "memory")
    assert l.isValid()
    for attrs,wkt in data:
        f=QgsFeature(l.fields());f.setAttributes(attrs);f.setGeometry(QgsGeometry.fromWkt(wkt))
        assert l.dataProvider().addFeatures([f])[0]
    l.updateExtents()
    p.addMapLayer(l)
    return l

point=layer("BIOTOP_punkt","Point",[
    (["DEMO_1612_01","DEMO-360004","Nasswiese"],"POINT (550001 5300001)"),
    (["DEMO_1612_02",None,"Seggenried"],"POINT (550010 5300010)")])
poly=layer("Biotop Bestand","Polygon",[
    (["DEMO_1612_03","DEMO-360005","Hecke"],"POLYGON ((550001 5300001,550050 5300001,550050 5300050,550001 5300050,550001 5300001))")])
mw=layer("Mähwiese Bestand","Point",[
    (["MEADOW_1612_01","MEADOW-DEMO-0123","Magere Wiese"],"POINT (550100 5300100)")])
extras=layer("Weitere Daten","Point",[
    (["OTHER_123","OTHER-DEMO-98765","LRT"],"POINT (550120 5300120)")])

iface=Iface()
plugin=KartierSuche(iface)
plugin.initGui()
plugin.show_dock()
d=plugin.dock
assert d.zoom_percent.currentData()==50
d.zoom_percent.setCurrentIndex(d.zoom_percent.findData(100))
assert len(d.config)==3, d.config
assert suggested_fields(point)==["Feldnummer","KE_NR"]
assert d.model.rowCount()==4
d.search.setText("36000")
QTest.qWait(120)
assert d.model.rowCount()==2
d.search.setText("demo_1612 360005")
QTest.qWait(120)
assert d.model.rowCount()==1
assert d.model.records[0].layer_id==poly.id()
d.zoom_index(d.model.index(0,0))
assert abs(iface.canvas.center().x()-550025.5)<2, iface.canvas.center()
d.search.setText("DEMO_1612_01")
QTest.qWait(120)
d.table.selectRow(0)
assert d.zoom_button.isEnabled(), (d.table.currentIndex(),d.table.selectionModel().selectedRows())
d.zoom_selected()
assert abs(iface.canvas.center().x()-550001)<2, iface.canvas.center()
assert abs(iface.canvas.scale()-1500)<10, iface.canvas.scale()
assert point.selectedFeatureCount()==0
d.search.setText("1612")
QTest.qWait(120)
assert d.model.rowCount()==4
d.scope.setCurrentIndex(d.scope.findData(point.id()))
assert d.model.rowCount()==2
d.scope.setCurrentIndex(0)
d.search.setText("Nasswiese")
QTest.qWait(120)
assert d.model.rowCount()==0
cfg=[{"layer":l.id(),"fields":["Feldnummer","KE_NR","Beschreibung"]} for l in [point,poly,mw,extras]]
dialog=ConfigDialog(p,cfg,d)
assert len(dialog.combos)==10
assert dialog.config()==cfg
field_dialog=FieldDialog(point,["KE_NR"],dialog)
assert field_dialog.fields()==["KE_NR"]
dialog.close()
p.writeEntry(SCOPE,KEY,json.dumps(cfg))
d.config=read_config(p);d.rebuild()
assert d.model.rowCount()==1
d.search.setText("LRT")
QTest.qWait(120)
assert d.model.rowCount()==1 and d.model.records[0].layer_id==extras.id()
d.search.setText("new-123")
QTest.qWait(120)
assert d.model.rowCount()==0
point.startEditing()
fid=next(point.getFeatures()).id()
point.changeAttributeValue(fid,0,"new-123")
QTest.qWait(350)
assert d.model.rowCount()==1
point.rollBack()
QTest.qWait(350)
assert d.model.rowCount()==0
d.search.clear()
QTest.qWait(120)
assert d.model.rowCount()==5
p.removeMapLayer(extras.id())
QTest.qWait(350)
assert d.model.rowCount()==4
assert "fehlt" in d.warning
# Keyboard and the bottom zoom button: operate the actual widgets.
iface.window.resize(1000,700)
iface.window.show()
d.show()
d.search.setFocus()
QTest.qWait(50)
d.search.setText("demo_1612")
# Deliberately do not wait for the debounce timer.
QTest.keyClick(d.search, Qt.Key_Down)
assert d.table.hasFocus(), "Down must focus results"
assert d.model.rowCount() == 3
assert d.table.currentIndex().row() == 0
assert d.zoom_button.isEnabled()
QTest.keyClick(d.table, Qt.Key_Down)
assert d.table.currentIndex().row() == 1
rec = d.model.records[1]
feature = p.mapLayer(rec.layer_id).getFeature(rec.fid)
target = feature.geometry().boundingBox().center()
QTest.keyClick(d.table, Qt.Key_Return)
assert abs(iface.canvas.center().x() - target.x()) < 2
assert d.table.hasFocus()
QTest.keyClick(d.table, Qt.Key_Up)
assert d.table.currentIndex().row() == 0
QTest.keyClick(d.table, Qt.Key_Up)
assert d.search.hasFocus(), "Up at first row must return to the search"
d.search.setText("DEMO_1612_02")
# Click before the debounce timer expires: must use the new query, not stale row.
d.zoom_button.click()
assert d.model.rowCount() == 1
assert abs(iface.canvas.center().x() - 550010) < 2
d.search.setText("no match")
QTest.keyClick(d.search, Qt.Key_Down)
assert d.search.hasFocus()
assert d.model.rowCount() == 0
assert not d.zoom_button.isEnabled()
assert d.toolTip() == "" or isinstance(d.toolTip(), str)
assert d.windowTitle() == "Layer Live-Suche & Zoom"
assert not plugin.action.icon().isNull()
assert d.zoom_button.geometry().top() > d.table.geometry().top()
d.close()
plugin.action.trigger()
assert d.isVisible() and d.search.hasFocus()
print("PASS: Down to results, arrow navigation, Return zoom, Up to search, immediate filter, no matches, bottom zoom, toolbar action")
# Verify raw matching values, optional columns, ordering, and persistence.
d.search.setText("360005")
QTest.qWait(120)
assert d.model.rowCount() == 1
assert d.model.data(d.model.index(0,0)) == "DEMO-360005"
assert d.model.data(d.model.index(0,1)) == "Biotop Bestand"
assert "KE_NR: DEMO-360005" in d.model.data(d.model.index(0,2))
assert d.visible_columns() == [0,1]
d.set_column_visible(2, True)
assert d.visible_columns() == [0,1,2]
header=d.table.horizontalHeader()
header.moveSection(header.visualIndex(1),0)
assert d.visible_columns()==[1,0,2]
d.set_column_visible(0,False)
d.set_column_visible(2,False)
d.set_column_visible(1,False)  # can't hide the last column
assert d.visible_columns()==[1]
d.zoom_selected()
assert abs(iface.canvas.center().x()-550025.5)<2
d.search.setFocus()
d.search.setText("DEMO_1612_02")
QTest.keyClick(d.search, Qt.Key_Down)
assert d.table.hasFocus()
assert d.table.currentIndex().column()==1
QTest.keyClick(d.table, Qt.Key_Return)
assert abs(iface.canvas.center().x()-550010)<2
# Verify zoom ratio and profile persistence.
for pct, expected in [(100,1500),(50,3000),(20,7500)]:
    d.zoom_percent.setCurrentIndex(d.zoom_percent.findData(pct))
    d.zoom_selected()
    assert abs(iface.canvas.scale()-expected) < 15, (pct,iface.canvas.scale())
d.search.setText("360005")
QTest.qWait(120)
scales=[]
for pct in (100,50,20):
    d.zoom_percent.setCurrentIndex(d.zoom_percent.findData(pct))
    d.zoom_selected()
    scales.append(iface.canvas.scale())
assert abs(scales[1]/scales[0]-2)<0.12, scales
assert abs(scales[2]/scales[0]-5)<0.25, scales
from kartier_suche.plugin import SearchDock
other=SearchDock(iface)
assert other.visible_columns()==[1]
assert other.zoom_percent.currentData()==20
other.dispose()
other.deleteLater()
d.reset_columns()
assert d.visible_columns()==[0,1]
# Configure all ten unique spatial layers and use the tenth.
more=[]
for i in range(7):
    more.append(layer(f"Extra {i}", "Point", [([f"extra{i}","",None],f"POINT ({550200+i} 5300200)")]))
ten=[{"layer":l.id(),"fields":["Feldnummer"]} for l in [point,poly,mw]+more]
assert len(ten)==10
p.writeEntry(SCOPE,KEY,json.dumps(ten))
d.config=read_config(p)
d.rebuild()
assert d.active_count==10
dialog=ConfigDialog(p,d.config,d)
assert len(dialog.combos)==10 and dialog.config()==ten
d.search.setText("extra6")
QTest.keyClick(d.search,Qt.Key_Down)
assert d.model.rowCount()==1 and d.model.records[0].layer_id==more[-1].id()
d.zoom_percent.setCurrentIndex(d.zoom_percent.findData(50))
QTest.keyClick(d.table,Qt.Key_Return)
assert abs(iface.canvas.center().x()-550206)<2
# Test localized labels and exact-match prioritization.
d.search.clear()
d.config=ten
d.rebuild()
more[-1].startEditing()
original_fid=next(more[-1].getFeatures()).id()
assert more[-1].changeAttributeValue(original_fid, 0, "extra6-full")
f=QgsFeature(more[-1].fields())
f.setAttributes(["extra6", "", None])
f.setGeometry(QgsGeometry.fromWkt("POINT (550210 5300200)"))
assert more[-1].addFeature(f)
QTest.qWait(350)
d.search.setText("extra6")
QTest.qWait(120)
assert d.model.rowCount()==2
assert d.model.data(d.model.index(0,0))=="extra6"
more[-1].rollBack()
QgsApplication.setLocale(QLocale("en_US"))
english=SearchDock(iface)
assert english.windowTitle()=="Layer Live Search & Zoom"
assert english.settings.text()=="Settings"
assert english.model.headerData(0,Qt.Horizontal)=="Search value"
assert english.zoom_button.text()=="Zoom to feature"
english.dispose()
english.deleteLater()
QgsApplication.setLocale(QLocale("de_DE"))
QgsSettings().remove(COLUMN_KEY)
QgsSettings().remove(ZOOM_KEY)
print("PASS: English interface and exact-match priority")
print("PASS: raw values, details, 10 layers, move/hide columns and persist, keyboard when first column hidden, percentage zoom for point and polygon",scales)
plugin.unload()
app.processEvents()
print("PASS: plugin load/unload, default layers, filtering, scope, config, point+polygon zoom, edit+rollback, remove layer")
# QGIS can be sensitive to teardown of canvas-owned objects on headless Qt.
profile.cleanup()
os._exit(0)
