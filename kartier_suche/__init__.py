# SPDX-License-Identifier: GPL-2.0-or-later
# Copyright (c) 2026 Lukas Bofinger
def classFactory(iface):
    from .plugin import KartierSuche
    return KartierSuche(iface)
