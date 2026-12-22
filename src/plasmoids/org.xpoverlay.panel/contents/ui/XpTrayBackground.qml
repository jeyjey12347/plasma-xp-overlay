/*
    SPDX-FileCopyrightText: 2026 plasma-xp-overlay
    SPDX-License-Identifier: GPL-2.0-or-later

    XP-Overlay: hellerer Bereich hinter Systemabschnitt und Uhr (wie der Infobereich in XP).
    Gezeichnet wird "widgets/xp-tray" aus dem aktiven Plasma-Stil. Fehlt die Datei dort
    (z. B. unter Breeze), bleibt die Fläche unsichtbar und die Leiste sieht aus wie gewohnt.
*/
import QtQuick
import org.kde.ksvg as KSvg
import org.kde.kirigami as Kirigami
import org.kde.plasma.core as PlasmaCore

KSvg.FrameSvgItem {
    id: tray

    // AppletContainer des Systemabschnitts, oder null
    property Item anchorItem: null
    // Lage von anchorItem in den Koordinaten der Leiste (vom Aufrufer gebunden)
    property real anchorPos: 0
    property bool horizontal: true
    property int location: PlasmaCore.Types.BottomEdge
    // Luft vor dem ersten Symbol, wie in XP
    readonly property int lead: Kirigami.Units.smallSpacing

    imagePath: "widgets/xp-tray"
    prefix: horizontal ? "horizontal" : "vertical"
    visible: anchorItem !== null && fromCurrentImageSet

    x: horizontal ? Math.max(0, Math.round(anchorPos - lead)) : 0
    y: horizontal ? 0 : Math.max(0, Math.round(anchorPos - lead))
    width: horizontal ? (parent ? parent.width - x : 0) : (parent ? parent.width : 0)
    height: horizontal ? (parent ? parent.height : 0) : (parent ? parent.height - y : 0)

    // Nur die Seiten zur Leiste hin und zur Bildschirmmitte hin; am Bildschirmrand keine Kante.
    enabledBorders: {
        switch (location) {
        case PlasmaCore.Types.TopEdge:
            return KSvg.FrameSvg.LeftBorder | KSvg.FrameSvg.BottomBorder;
        case PlasmaCore.Types.LeftEdge:
            return KSvg.FrameSvg.TopBorder | KSvg.FrameSvg.RightBorder;
        case PlasmaCore.Types.RightEdge:
            return KSvg.FrameSvg.TopBorder | KSvg.FrameSvg.LeftBorder;
        default:
            return KSvg.FrameSvg.LeftBorder | KSvg.FrameSvg.TopBorder;
        }
    }
}
