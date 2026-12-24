/*
    SPDX-FileCopyrightText: 2026 plasma-xp-overlay
    SPDX-License-Identifier: GPL-2.0-or-later

    erzeugt von tools/make-lookandfeel.py, nicht von Hand bearbeiten
*/
import QtQuick
import org.kde.kirigami as Kirigami
import org.kde.kwin as KWin
import org.kde.plasma.core as PlasmaCore

KWin.TabBoxSwitcher {
    id: tabBox

    // Das Fenster entsteht erst beim Anzeigen (wie bei den Umschaltern von KDE)
    Instantiator {
        active: tabBox.visible
        delegate: SwitcherDialog { }
    }

    component SwitcherDialog: PlasmaCore.Dialog {
        location: PlasmaCore.Types.Floating
        backgroundHints: PlasmaCore.Dialog.NoBackground
        flags: Qt.ToolTip | Qt.X11BypassWindowManagerHint
        visible: tabBox.visible
        x: tabBox.screenGeometry.x + Math.round((tabBox.screenGeometry.width - box.width) / 2)
        y: tabBox.screenGeometry.y + Math.round((tabBox.screenGeometry.height - box.height) / 2)

        mainItem: Rectangle {
            id: box

            readonly property int columns: 7
            readonly property int cell: 43
            readonly property int iconSize: 32
            readonly property int count: icons.count
            readonly property int visibleRows: Math.min(3, Math.max(1, Math.ceil(count / columns)))

            function select(index: int) {
                if (count > 0) {
                    tabBox.currentIndex = (index + count) % count;
                }
            }

            width: columns * cell + 26
            height: grid.height + caption.height + 34
            color: "#ECE9D8"
            focus: true

            Keys.onPressed: event => {
                const step = { [Qt.Key_Left]: -1, [Qt.Key_Right]: 1, [Qt.Key_Up]: -box.columns, [Qt.Key_Down]: box.columns }[event.key];
                if (step !== undefined) {
                    // Zeilensprung nur, wenn es das Ziel gibt; links und rechts laufen im Kreis
                    const target = tabBox.currentIndex + step;
                    if (Math.abs(step) === 1 || (target >= 0 && target < box.count)) {
                        box.select(target);
                    }
                    event.accepted = true;
                }
            }

            // Erhabener Rahmen: außen Licht und Dunkelschatten, innen Weiß und Schatten
            Edge { anchors.fill: parent; light: "#F1EFE2"; dark: "#716F64" }
            Edge { anchors.fill: parent; anchors.margins: 1; light: "#FFFFFF"; dark: "#ACA899" }

            Item {
                id: grid
                anchors.top: parent.top
                anchors.topMargin: 13
                anchors.horizontalCenter: parent.horizontalCenter
                width: Math.min(box.columns, Math.max(1, box.count)) * box.cell
                height: box.visibleRows * box.cell

                GridView {
                    id: icons
                    anchors.fill: parent
                    cellWidth: box.cell
                    cellHeight: box.cell
                    clip: true
                    interactive: false
                    highlightMoveDuration: 0
                    model: tabBox.model
                    currentIndex: tabBox.currentIndex
                    onCurrentIndexChanged: positionViewAtIndex(currentIndex, GridView.Contain)

                    delegate: Item {
                        id: entry
                        required property int index
                        required property string caption
                        required property var icon

                        width: box.cell
                        height: box.cell
                        Accessible.role: Accessible.ListItem
                        Accessible.name: caption

                        Kirigami.Icon {
                            anchors.centerIn: parent
                            width: box.iconSize
                            height: box.iconSize
                            source: entry.icon
                        }
                        Rectangle {
                            anchors.fill: parent
                            visible: entry.GridView.isCurrentItem
                            color: "transparent"
                            border.width: 2
                            border.color: "#316AC5"
                        }
                        TapHandler {
                            onTapped: {
                                if (entry.index === tabBox.currentIndex) {
                                    tabBox.model.activate(entry.index);
                                } else {
                                    box.select(entry.index);
                                }
                            }
                        }
                    }
                }
            }

            // Vertieftes Feld mit dem Fenstertitel
            Item {
                id: caption
                anchors.bottom: parent.bottom
                anchors.bottomMargin: 11
                anchors.horizontalCenter: parent.horizontalCenter
                width: parent.width - 22
                height: title.implicitHeight + 8

                Edge { anchors.fill: parent; light: "#ACA899"; dark: "#FFFFFF" }
                Text {
                    id: title
                    anchors.fill: parent
                    anchors.leftMargin: 5
                    anchors.rightMargin: 5
                    horizontalAlignment: Text.AlignHCenter
                    verticalAlignment: Text.AlignVCenter
                    elide: Text.ElideRight
                    maximumLineCount: 1
                    textFormat: Text.PlainText
                    color: "#000000"
                    font.family: "Tahoma"
                    font.pointSize: 8
                    text: box.count > 0 ? icons.currentItem?.caption ?? ""
                                        : Qt.locale().name.startsWith("de") ? "Keine offenen Fenster" : "No open windows"
                }
            }
        }

        onSceneGraphError: () => {
            // absichtlich leer: sonst beendet Qt Quick bei einem Grafik-Neustart KWin (wie bei KDE)
        }
    }

    // Eine Kante: oben und links hell, unten und rechts dunkel
    component Edge: Item {
        id: edge
        property color light
        property color dark
        Rectangle { color: edge.dark; anchors { right: parent.right; top: parent.top; bottom: parent.bottom } width: 1 }
        Rectangle { color: edge.dark; anchors { bottom: parent.bottom; left: parent.left; right: parent.right } height: 1 }
        Rectangle { color: edge.light; anchors { left: parent.left; top: parent.top; bottom: parent.bottom; bottomMargin: 1 } width: 1 }
        Rectangle { color: edge.light; anchors { top: parent.top; left: parent.left; right: parent.right; rightMargin: 1 } height: 1 }
    }
}
