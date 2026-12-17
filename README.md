# Layer Live Search & Zoom

**Fast, keyboard-friendly attribute search across multiple layers in QGIS.**

[Deutsch](README.de.md) · [Releases](https://github.com/luskabo/qgis-layer-live-search-zoom/releases) · [Report an issue](https://github.com/luskabo/qgis-layer-live-search-zoom/issues)

Search for feature IDs, names, reference numbers or any configured attribute value across up to ten vector layers. Find the feature while typing and jump straight to its location, without opening multiple attribute tables.

![English search window with fictional example data](docs/search-en.png)

## Features

- Search up to **10 spatial vector layers**, with individually configurable attribute fields.
- Immediate, case-insensitive partial matching; complete attribute-value matches are shown first.
- Results show the matched value, layer name and optional attribute details.
- Move columns by dragging their headers and show/hide them as needed.
- Keyboard navigation and direct zoom to the selected feature, with a brief map highlight.
- Three context-sensitive zoom levels: **100%, 50%, 20%**.
- Project-specific search configuration; display and zoom preferences in your QGIS profile.
- German or English interface, automatically selected according to the QGIS language.
- No additional Python packages, telemetry or plugin-generated network requests.

## Installation

1. Download **`layer-live-search-zoom-1.3.0.zip`** from [Releases](https://github.com/luskabo/qgis-layer-live-search-zoom/releases). Do not use the GitHub-generated “Source code (zip)” archive as a plugin installer.
2. In QGIS, open **Plugins → Manage and Install Plugins → Install from ZIP**.
3. Choose the downloaded plugin ZIP, install it, and enable the plugin.
4. Click the magnifying-glass icon in the Plugins toolbar to open the dock. Alternatively, open it through the Plugins menu.

**Compatibility:** QGIS 3.40–3.x. Integration-tested with QGIS 3.40.6 on Linux. Windows and newer QGIS 3.x versions have not been independently tested. QGIS 4 / Qt 6 compatibility is not yet verified.

If upgrading from Kartier-Suche or earlier versions of this plugin, install the new ZIP over the existing plugin. The internal package ID and project settings remain unchanged.

## Usage

1. Open **Settings**, choose up to ten layers of the current project and select the fields to search.
2. Confirm and save the QGIS project to retain your configuration.
3. Enter a search value; every word must match somewhere in the chosen fields of the same feature. You can optionally restrict the search to one configured layer.
4. Double-click a result or use **Zoom to feature**.

![Layer and field configuration with fictional data](docs/settings-en.png)

### Keyboard shortcuts

| Key / action | Behavior |
| --- | --- |
| Type into the search box | Filter the results |
| Down arrow in search box | Focus the first result |
| Up / Down in results | Navigate the results |
| Enter in results | Zoom to the selected feature |
| Up on first result | Return to the search box |
| Toolbar icon | Open the dock and select the current query |

### Zoom levels

| Zoom | Polygon / line feature | Point feature (approximate scale) |
| --- | --- | --- |
| 100% | Fit feature, with a small margin | 1:1,500 |
| 50% (default) | 2× linear map extent | 1:3,000 |
| 20% | 5× linear map extent | 1:7,500 |

The actual proportion of the map occupied by the feature depends on the geometry shape and canvas aspect ratio. Point features have no extent, so they use the corresponding fixed scale.

### Data and limitations

The plugin reads the configured attributes via QGIS and temporarily caches them in memory. It does not edit the features, change their selections, or send search values to external services. QGIS may still access configured remote data providers when reading a layer. Existing layer subset filters are respected. Very large or remote layers may take time to index initially or after edits. Use **Refresh** after external data changes have been loaded into QGIS.

Layer and field selections are stored in the QGIS project file; column layout and zoom percentage are stored in the local QGIS profile.

## Development

The plugin lives in `kartier_suche/` (the package ID is retained for update compatibility). The rest of the repository contains documentation, example screenshots, tests and a packaging script.

Build an installable ZIP with Python 3 (standard library only):

```bash
python scripts/build_plugin.py
```

The generated file is written to `dist/`. The GitHub Actions workflow checks Python syntax and builds the package; it does not automatically publish a release or install QGIS.

To run the integration test in an environment where PyQGIS 3.40 and Qt are available:

```bash
QT_QPA_PLATFORM=offscreen /usr/bin/python3 tests/test_integration.py
```

Tests use synthetic in-memory layers and a temporary QGIS profile. Screenshots can be regenerated with `scripts/create_screenshots.py` in the same environment.

See [CHANGELOG.md](CHANGELOG.md) for changes. Issues and contributions are welcome. Please do not include sensitive project data in bug reports.

## License

Copyright © 2026 Lukas Bofinger.

This project is free software licensed under **GNU General Public License v2.0 or later (GPL-2.0-or-later)**. See [LICENSE](LICENSE). Distributed without warranty, as described in the license.

This is an independent plugin and is not an official product of the QGIS project.
