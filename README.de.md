# Layer Live-Suche & Zoom

**Layerübergreifende Live-Suche mit direktem Zoom in QGIS.**

[English](README.md) · [Downloads](https://github.com/luskabo/qgis-layer-live-search-zoom/releases) · [Fehler melden](https://github.com/luskabo/qgis-layer-live-search-zoom/issues)

Das Plugin durchsucht Nummern, Namen und weitere Attributwerte von bis zu zehn Vektorlayern, ohne dass dafür mehrere Attributtabellen geöffnet werden müssen. Die Trefferliste aktualisiert sich während der Eingabe.

![Deutsches Suchfenster mit fiktiven Beispieldaten](docs/search-de.png)

## Installation

1. Die Installationsdatei `layer-live-search-zoom-1.3.0.zip` unter [Releases](https://github.com/luskabo/qgis-layer-live-search-zoom/releases) herunterladen. Nicht die automatisch erzeugte GitHub-Quellcode-ZIP verwenden.
2. In QGIS **Erweiterungen → Erweiterungen verwalten und installieren → Aus ZIP installieren** öffnen und die ZIP installieren.
3. Über das Lupensymbol in der Erweiterungswerkzeugleiste oder das Erweiterungsmenü das Dock öffnen.

Unterstützt: QGIS 3.40 bis 3.x. Integrationstest mit QGIS 3.40.6 unter Linux. Windows, weitere QGIS-Versionen sowie QGIS 4/Qt 6 wurden noch nicht unabhängig getestet.

Ein Update der bisherigen Version ist ohne Änderung der internen Plugin-ID möglich.

## Bedienung

- In **Einstellungen** bis zu zehn Layer und je Layer die zu durchsuchenden Attributfelder auswählen. Anschließend das QGIS-Projekt speichern.
- Einfach tippen: Teilwerte und mehrere Suchwörter sind möglich (alle Wörter müssen in den Suchfeldern desselben Objekts enthalten sein). Exakte Werte werden zuerst angezeigt.
- **↓** im Suchfeld wechselt zum ersten Treffer; **↑/↓** navigiert. **Enter**, Doppelklick oder der untere Button zoomt zum ausgewählten Objekt.
- Die Spalten lassen sich über **Spalten** ein- und ausblenden oder durch Ziehen der Spaltenüberschrift verschieben.
- Über die Zoomstufe den sichtbaren Landschaftskontext festlegen.
- Das Lupensymbol öffnet das Dock und markiert die bisherige Suche für die Eingabe eines neuen Werts.

![Einstellungen für bis zu zehn Layer](docs/settings-de.png)

| Zoomstufe | Fläche oder Linie | Punkt (ca. Maßstab) |
| --- | --- | --- |
| 100 % | Objekt einpassen, kleiner Rand | 1:1.500 |
| 50 % (Standard) | Doppelte lineare Kartenausdehnung | 1:3.000 |
| 20 % | Fünffache lineare Kartenausdehnung | 1:7.500 |

Die tatsächliche Abdeckung hängt von Objektform und Kartenausschnitt ab.

## Daten und Voraussetzungen

Keine zusätzlichen Python-Pakete, keine Telemetrie, keine vom Plugin ausgelösten Netzwerkabfragen. QGIS kann jedoch beim Lesen vorhandener Layer auf deren Datenquellen zugreifen (z. B. einen WFS oder eine Datenbank). Attributwerte werden vorübergehend im Arbeitsspeicher gehalten. Das Plugin verändert keine Objektattribute und keine vorhandenen Objektselektionen.

Suchkonfigurationen sind im Projekt gespeichert, Spalten- und Zoomeinstellungen im QGIS-Profil. Vorhandene Layer-Teilfilter gelten. Das Einlesen sehr großer oder entfernter Layer kann Zeit beanspruchen. Nach externen Datenänderungen zunächst den Layer in QGIS neu laden und im Plugin auf **Aktualisieren** klicken.

## Weiterentwicklung und Lizenz

Eine installierbare ZIP lässt sich mit `python scripts/build_plugin.py` erzeugen. Hinweise zum Testen stehen in der [englischen README](README.md).

Copyright © 2026 Lukas Bofinger. Freie Software unter **GPL-2.0-or-later**; vollständiger Lizenztext: [LICENSE](LICENSE). Keine Gewährleistung im Rahmen der Lizenz.

Das Plugin ist ein eigenständiges, inoffizielles QGIS-Plugin.
