LAYER LIVE-SUCHE & ZOOM / LAYER LIVE SEARCH & ZOOM 1.3.0
QGIS 3.40 bis 3.x | Tested with QGIS 3.40.6
Deutsch / English: automatic language selection from QGIS.
Source, documentation and issues: https://github.com/luskabo/qgis-layer-live-search-zoom
License: GPL-2.0-or-later; Copyright (c) 2026 Lukas Bofinger

INSTALLATION
QGIS > Erweiterungen > Erweiterungen verwalten und installieren...
> Aus ZIP installieren > die ZIP-Datei auswählen und installieren.
Das Lupen-Symbol in der Erweiterungswerkzeugleiste öffnet die Suche.
Bei ausgeblendeter Werkzeugleiste: Ansicht > Werkzeugleisten > Erweiterungen.
Alternativ: Erweiterungen > Layer Live-Suche & Zoom.
Die interne Plugin-ID bleibt unverändert, damit die vorherige Version ersetzt
und die gespeicherte Projektkonfiguration erhalten wird.

EINRICHTUNG
1. Im Dockfenster auf Einstellungen klicken.
2. Bis zu zehn räumliche Vektorlayer des geöffneten Projekts auswählen.
3. Je Layer auf Felder wählen... klicken und beliebige Felder anhaken,
   beispielsweise Feldnummer, Biotopnummer, KE_NR oder Mähwiesennummer.
4. OK klicken und das QGIS-Projekt speichern.
   Die Einstellungen werden projektbezogen gespeichert.
   Einige typische Kartierlayer und Feldnamen werden automatisch vorgeschlagen.

SUCHE
Einfach eingeben: Die Trefferliste wird live reduziert. Auch Teilstrings,
Groß-/Kleinschreibung unabhängig und mehrere Suchwörter sind möglich.
Alle Suchwörter müssen in den ausgewählten Attributwerten eines Objekts stehen.
Bei Bedarf kann die Suche über die Layer-Auswahl eingegrenzt werden.
Der erste Treffer wird nach jeder neuen Suche automatisch markiert.
Pfeil nach unten aus dem Suchfeld: Fokus auf den ersten Treffer.
Pfeiltasten: Treffer auswählen; Pfeil nach oben am ersten Treffer: zurück
zum Suchfeld. Enter in der Trefferliste, Doppelklick oder der Zoom-Button
unten: Die Karte springt zum Objekt
und hebt die Geometrie kurz hervor.

SPALTEN
Suchwert enthält nur die zu deiner Eingabe passenden Attributwerte, ohne Feldnamen.
Bei leerer Suche erscheint der erste nicht leere Suchwert.
Layer zeigt den Layernamen; Suchwert-Detail zeigt alle Suchfelder mit Bezeichnungen.
Über Spalten oder Rechtsklick auf den Spaltenkopf lassen sich Spalten ein-/ausblenden.
Die Überschriften können per Drag-and-drop verschoben werden.
Reihenfolge und Sichtbarkeit werden im QGIS-Profil gespeichert.

ZOOM
100 %: Objekt mit kleinem Rand einpassen.
50 % (Standard): doppelte lineare Ausdehnung, mehr Umgebung.
20 %: fünffache lineare Ausdehnung, viel Umgebung.
Die tatsächliche Abdeckung hängt von Objektform und Kartenausschnitt ab.
Bei Punktobjekten gelten ca. 1:1500, 1:3000 bzw. 1:7500.
Die zuletzt gewählte Zoomstufe wird im QGIS-Profil gespeichert.
Bereits vorhandene Objektselektionen werden nicht verändert.

Daten aus ausgewählten Layern werden lokal im Plugin zwischengespeichert.
Normale QGIS-Änderungen lösen eine Aktualisierung aus. Nach externen
Datenänderungen zunächst den Layer in QGIS aktualisieren und anschließend
im Plugin auf Aktualisieren klicken. Bestehende Layer-Teilfilter gelten.

ENGLISH QUICK START
QGIS > Plugins > Manage and Install Plugins > Install from ZIP.
Open the magnifying-glass toolbar button. In Settings, choose up to ten vector
layers and their searchable fields, then save your QGIS project.
Enter a search term; exact matches appear first. Down Arrow enters the results,
Up/Down navigates, Enter zooms. Double-click or use Zoom to feature.
Columns can be shown/hidden and reordered. Zoom 100% fits the feature; 50%
and 20% show approximately 2x and 5x the linear extent, respectively.
Point scales are approx. 1:1500, 1:3000 and 1:7500. Search fields are stored
with the project; display preferences are saved in the QGIS profile.
No telemetry, no plugin-generated network requests, no additional dependencies.
