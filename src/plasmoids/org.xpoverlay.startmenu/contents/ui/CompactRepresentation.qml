/*
    SPDX-FileCopyrightText: 2013-2014 Eike Hein <hein@kde.org>
    SPDX-FileCopyrightText: 2026 plasma-xp-overlay

    SPDX-License-Identifier: GPL-2.0-or-later

    XP-Overlay: ersetzt Kickers CompactRepresentation.qml (plasma-desktop v6.8.4).
    Statt des Symbols zeigt die Leiste den grünen Start-Knopf "widgets/xp-startbutton"
    aus dem aktiven Plasma-Stil, mit den Zuständen normal, hover und pressed (Menü offen).
    Ist der Stil kein Luna-Stil, erscheint wie bei Kicker das eingestellte Symbol.
    Die Dashboard-Variante von Kicker entfällt; wie dort erzeugt der Knopf das Fenster.
*/

pragma ComponentBehavior: Bound

import QtQuick
import QtQuick.Layouts

import org.kde.kirigami as Kirigami
import org.kde.ksvg as KSvg
import org.kde.plasma.core as PlasmaCore
import org.kde.plasma.plasmoid

Item {
    id: root

    // von main.qml gesetzt: das Menüfenster, am Knopf ausgerichtet
    property Component menuWindowComponent
    property QtObject menuWindow: null
    property string toolTipSubText: ""

    readonly property bool vertical: Plasmoid.formFactor === PlasmaCore.Types.Vertical
    readonly property bool inPanel: Plasmoid.formFactor === PlasmaCore.Types.Horizontal || vertical
    readonly property bool xpButton: buttonSvg.fromCurrentImageSet && buttonImage.naturalSize.width > 0
    // Schmale senkrechte Leiste: nur das runde Zeichen ("compact-*"), sonst der ganze Knopf
    readonly property bool compact: vertical && width < Kirigami.Units.gridUnit * 6
    // Seitenverhältnis (Breite/Höhe), aus der Grafik
    readonly property real ratio: xpButton && buttonImage.naturalSize.height > 0
        ? buttonImage.naturalSize.width / buttonImage.naturalSize.height : 1

    readonly property string state_: kicker.menuOpen || mouseArea.pressed ? "pressed"
                                   : (mouseArea.containsMouse || mouseArea.activeFocus ? "hover" : "normal")

    // Waagerecht: volle Leistenhöhe, Breite nach Seitenverhältnis.
    // Senkrecht: volle Leistenbreite, Höhe nach Seitenverhältnis.
    Layout.minimumWidth: !xpButton ? -1 : (vertical ? -1 : Math.round(height * ratio))
    Layout.maximumWidth: !xpButton ? Kirigami.Units.iconSizes.huge : (vertical ? -1 : Math.round(height * ratio))
    Layout.minimumHeight: !xpButton ? -1 : (vertical ? Math.round(width / ratio) : -1)
    Layout.maximumHeight: !xpButton ? Kirigami.Units.iconSizes.huge : (vertical ? Math.round(width / ratio) : -1)
    Layout.preferredWidth: Layout.minimumWidth
    Layout.preferredHeight: Layout.minimumHeight

    KSvg.Svg {
        id: buttonSvg
        imagePath: "widgets/xp-startbutton"
    }

    KSvg.SvgItem {
        id: buttonImage
        anchors.fill: parent
        visible: root.xpButton
        svg: buttonSvg
        elementId: (root.compact ? "compact-" : "") + root.state_
    }

    Kirigami.Icon {
        id: fallbackIcon
        anchors.fill: parent
        visible: !root.xpButton
        active: mouseArea.containsMouse
        source: Plasmoid.configuration.icon
        roundToIconSize: true
    }

    MouseArea {
        id: mouseArea

        anchors.fill: parent

        property bool wasOpen: false

        activeFocusOnTab: true
        hoverEnabled: true

        Keys.onReturnPressed: Plasmoid.activated()
        Keys.onEnterPressed: Plasmoid.activated()
        Keys.onSpacePressed: Plasmoid.activated()
        Keys.onSelectPressed: Plasmoid.activated()

        Accessible.name: Plasmoid.title
        Accessible.description: root.toolTipSubText
        Accessible.role: Accessible.Button

        onPressed: mouse => {
            wasOpen = kicker.menuOpen
        }

        onClicked: mouse => {
            kicker.menuOpen = !wasOpen;
        }
    }

    Component.onCompleted: {
        if (menuWindowComponent) {
            menuWindow = menuWindowComponent.createObject(root, { visualParent: root });
        }
    }
}
