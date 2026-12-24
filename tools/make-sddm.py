#!/usr/bin/env python3
"""Erzeugt das Anmelde-Theme luna-sddm (SDDM 0.21, Qt 6) aus tokens/luna.json.

Aufruf:
  python3 tools/make-sddm.py           # schreibt src/sddm/luna-sddm/
  python3 tools/make-sddm.py --check   # prüft nur, ob die Dateien aktuell sind

tools/build.sh zeichnet daraus die PNG-Bilder und legt den Tahoma-Nachbau bei: Der Anmeldebildschirm läuft
als eigener Benutzer „sddm“ und sieht weder ~/.local/share noch ~/.icons.
Schnittstellen geprüft an SDDM v0.21.0: greeter/GreeterApp.cpp, GreeterProxy.h, UserModel.cpp, SessionModel.cpp,
KeyboardModel.h, common/ThemeMetadata.cpp, common/ThemeConfig.cpp. Eigene Zeichnungen, eigene Formulierungen.
"""
import re
import runpy
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from luna_tokens import ROOT, load_variant  # noqa: E402

PKG = ROOT / "src/sddm/luna-sddm"
NOTE = "erzeugt von tools/make-sddm.py, nicht von Hand bearbeiten"
STARTMENU = runpy.run_path(str(Path(__file__).resolve().parent / "make-startmenu.py"))
svg, lin, footer_icon, daisy = (STARTMENU[n] for n in ("svg", "lin", "footer_icon", "daisy"))

METADATA = f"""# {NOTE}
[SddmGreeterTheme]
Name=Luna (XP)
Description=Anmeldebildschirm im Stil von Windows XP
Author=plasma-xp-overlay
Copyright=2026 plasma-xp-overlay
License=GPL-2.0-or-later
Type=sddm-theme
Version=0.8
Website=https://github.com/jeyjey12347/plasma-xp-overlay
Screenshot=preview.png
MainScript=Main.qml
ConfigFile=theme.conf
Theme-Id=luna-sddm
Theme-API=2.0
QtVersion=6
"""
# SDDM liest theme.conf; eigene Änderungen gehören in theme.conf.user
CONFIG = f"""# {NOTE}
[General]
needsFullUserModel=true
"""


def images(t):
    go = [(0, "#7FD67A"), (0.45, "#3DA83B"), (1, "#1E7A22")]
    arrow = ('<g fill="none" stroke="#FFFFFF" stroke-width="2.6" stroke-linecap="round" stroke-linejoin="round">'
             '<path d="M6 12H17"/><path d="M12.4 7.2L17.2 12L12.4 16.8"/></g>\n')
    power = ('<g fill="none" stroke="#FFFFFF" stroke-width="2.2" stroke-linecap="round">'
             '<path d="M8.7 7.9A6 6 0 1 0 15.3 7.9"/><path d="M12 5.6V12"/></g>\n')
    restart = ('<g fill="none" stroke="#FFFFFF" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round">'
               '<path d="M17.6 10A6 6 0 1 0 18 13.4"/><path d="M18.2 5.8V10.2H13.8"/></g>\n')
    moon = '<path d="M14.8 5.6A6.8 6.8 0 1 0 18.4 14.9A5.6 5.6 0 0 1 14.8 5.6Z" fill="#FFFFFF"/>\n'
    red = [(0, "#F0977C"), (0.45, "#DD4B2B"), (1, "#B22A10")]
    return {
        "go": footer_icon(go, "#14581A", arrow),
        "shutdown": footer_icon(red, "#7C2412", power),
        "restart": footer_icon(go, "#14581A", restart),
        "standby": footer_icon([(0, "#F9D67A"), (0.5, "#EDA62E"), (1, "#CF7D0C")], "#8A5A14", moon),
        "user": daisy(),
    }


# @color:name@, @stops:name@ setzt fill() ein; alles andere ist gewöhnliches QML
MAIN = r"""/*
    SPDX-FileCopyrightText: 2026 plasma-xp-overlay
    SPDX-License-Identifier: GPL-2.0-or-later

    @note@
*/
import QtQuick
import QtQuick.Shapes

// Kontextobjekte von SDDM: sddm, userModel, sessionModel, keyboard, config
Rectangle {
    id: root

    width: 1024
    height: 768
    color: "@color:welcome.background@"

    // XP rechnet hier mit 1024×768; alle Maße wachsen mit dem Bildschirm
    readonly property real unit: Math.max(0.6, Math.min(width / 1024, height / 768))
    readonly property bool german: Qt.locale().name.startsWith("de")
    readonly property string uiFont: tahoma.status === FontLoader.Ready ? tahoma.name : "sans-serif"

    property int userIndex: -1          // -1: niemand gewählt
    property bool otherUser: userModel.count === 0
    property int sessionIndex: Math.max(0, sessionModel.lastIndex)
    property string sessionName: ""
    property bool busy: false
    property string message: ""
    property bool powerOpen: false
    property bool sessionOpen: false

    function px(value: real): int { return Math.max(1, Math.round(value * unit)) }
    function tr(de: string, en: string): string { return german ? de : en }

    function login(user: string, password: string): void {
        if (busy || user === "")
            return
        message = ""
        busy = true
        busyTimeout.restart()
        sddm.login(user, password, sessionIndex)
    }
    function selectUser(index: int): void {
        if (busy || userModel.count === 0)
            return
        message = ""
        otherUser = false
        sessionOpen = false
        userIndex = Math.max(0, Math.min(userModel.count - 1, index))
        users.keepVisible()
        focusField()
    }
    function focusField(): void {
        if (otherUser)
            otherName.input.forceActiveFocus()
        else if (users.currentItem)     // ohne „as UserTile“: ergibt in Qt 6.4 null
            users.currentItem.focusPassword()
        else
            root.forceActiveFocus()
    }
    function closePopups(): void {
        powerOpen = false
        sessionOpen = false
        focusField()
    }

    focus: true
    Keys.onUpPressed: if (!otherUser) selectUser(userIndex - 1)
    Keys.onDownPressed: if (!otherUser) selectUser(userIndex + 1)
    Keys.onEscapePressed: closePopups()

    // Beim Start den zuletzt angemeldeten Benutzer wählen, das Kennwortfeld ist dann sofort bereit
    Component.onCompleted: {
        if (userModel.count > 0)
            userIndex = Math.max(0, Math.min(userModel.count - 1, userModel.lastIndex))
        Qt.callLater(root.focusField)
    }

    FontLoader { id: tahoma; source: "fonts/tahoma.ttf" }
    FontLoader { source: "fonts/tahomabd.ttf" }

    // Falls SDDM einmal gar nicht antwortet, darf die Eingabe nicht gesperrt bleiben
    Timer { id: busyTimeout; interval: 30000; onTriggered: root.busy = false }

    Connections {
        target: sddm
        function onLoginSucceeded(): void { root.message = "" }
        function onLoginFailed(): void {
            busyTimeout.stop()
            root.busy = false
            root.message = root.tr("Die Anmeldung hat nicht geklappt. Bitte das Kennwort noch einmal eingeben; auf Groß- und Kleinschreibung achten.",
                                   "Could not log in. Please type the password again and check upper and lower case.")
            otherPassword.clear()
            if (users.currentItem)
                users.currentItem.clearPassword()
            root.focusField()
        }
        function onInformationMessage(message: string): void { root.message = message }
    }

    component Label: Text {
        color: "@color:welcome.text@"
        textFormat: Text.PlainText
        font.family: root.uiFont
        font.pixelSize: root.px(12)
    }

    component ImageButton: Item {
        id: button
        property alias source: picture.source
        property alias text: caption.text
        property real size: root.px(26)
        signal clicked()
        implicitWidth: size + (caption.text === "" ? 0 : root.px(8) + caption.implicitWidth)
        implicitHeight: size
        opacity: enabled ? 1 : 0.4
        activeFocusOnTab: true
        Accessible.role: Accessible.Button
        Accessible.name: caption.text
        Keys.onReturnPressed: clicked()
        Keys.onEnterPressed: clicked()
        Keys.onSpacePressed: clicked()
        Image {
            id: picture
            width: button.size
            height: button.size
            smooth: true
            mipmap: true
        }
        Rectangle {
            anchors.fill: picture
            anchors.margins: -2
            visible: button.activeFocus
            color: "transparent"
            border.color: "@color:welcome.text@"
            radius: root.px(4)
        }
        Label {
            id: caption
            anchors.left: picture.right
            anchors.leftMargin: root.px(8)
            anchors.verticalCenter: picture.verticalCenter
            font.pixelSize: root.px(16)
            font.underline: mouse.containsMouse
        }
        MouseArea {
            id: mouse
            anchors.fill: parent
            hoverEnabled: true
            cursorShape: Qt.PointingHandCursor
            onClicked: button.clicked()
        }
    }

    component Field: Rectangle {
        id: field
        property alias text: line.text
        property alias input: line
        property bool secret: false
        property string hint: ""
        signal accepted()
        width: root.px(200)
        height: root.px(26)
        radius: root.px(3)
        color: "@color:view.background@"
        border.color: "@color:input.border@"
        function clear(): void { line.clear() }
        TextInput {
            id: line
            anchors.fill: parent
            anchors.leftMargin: root.px(6)
            anchors.rightMargin: root.px(6)
            verticalAlignment: TextInput.AlignVCenter
            clip: true
            activeFocusOnTab: true
            selectByMouse: true
            readOnly: root.busy
            color: "@color:window.text@"
            selectionColor: "@color:selection.background@"
            selectedTextColor: "@color:selection.text@"
            font.family: root.uiFont
            font.pixelSize: root.px(14)
            echoMode: field.secret ? TextInput.Password : TextInput.Normal
            passwordCharacter: "●"
            inputMethodHints: Qt.ImhNoPredictiveText | Qt.ImhNoAutoUppercase | (field.secret ? Qt.ImhHiddenText | Qt.ImhSensitiveData : Qt.ImhNone)
            onAccepted: field.accepted()
            Label {
                anchors.fill: parent
                verticalAlignment: Text.AlignVCenter
                visible: line.text === "" && field.hint !== ""
                text: field.hint
                color: "@color:disabled.text@"
                font.pixelSize: line.font.pixelSize
            }
        }
    }

    // Gelbe Sprechblase unter dem Eingabefeld: Fehler, Meldungen von PAM, Feststelltaste
    component Balloon: Rectangle {
        id: balloon
        property alias text: balloonText.text
        width: Math.min(root.px(300), balloonText.implicitWidth + root.px(20))
        height: balloonText.height + root.px(14)
        radius: root.px(6)
        visible: text !== ""
        color: "@color:tooltip.background@"
        border.color: "@color:tooltip.border@"
        Rectangle {
            x: root.px(18)
            y: -height / 2
            width: root.px(9)
            height: width
            rotation: 45
            color: balloon.color
            border.color: balloon.border.color
        }
        Rectangle { x: root.px(12); y: 1; width: root.px(24); height: root.px(9); color: balloon.color }
        Text {
            id: balloonText
            x: root.px(10)
            y: root.px(7)
            width: root.px(280)
            wrapMode: Text.Wrap
            textFormat: Text.PlainText
            color: "@color:tooltip.text@"
            font.family: root.uiFont
            font.pixelSize: root.px(11)
        }
    }
    readonly property string hintText: message !== "" ? message
        : keyboard.capsLock ? tr("Die Feststelltaste ist an.", "Caps Lock is on.") : ""

    // --- Hintergrund: heller Schein oben links, dunkle Streifen, zwei Zierlinien -----------------------------
    Shape {
        anchors.fill: parent
        ShapePath {
            strokeWidth: -1
            fillGradient: RadialGradient {
                centerX: root.width * 0.12; centerY: root.height * 0.2
                focalX: centerX; focalY: centerY
                centerRadius: root.height * 0.75
                GradientStop { position: 0; color: "@color:welcome.glow@" }
                GradientStop { position: 1; color: "@color:welcome.background@" }
            }
            startX: 0; startY: 0
            PathLine { x: root.width; y: 0 }
            PathLine { x: root.width; y: root.height }
            PathLine { x: 0; y: root.height }
            PathLine { x: 0; y: 0 }
        }
    }
    MouseArea { anchors.fill: parent; onClicked: root.closePopups() }

    component Line: Rectangle {
        property color tint
        height: Math.max(2, root.px(2))
        width: root.width
        gradient: Gradient {
            orientation: Gradient.Horizontal
            GradientStop { position: 0; color: "@color:welcome.band@" }
            GradientStop { position: 0.45; color: tint }
            GradientStop { position: 1; color: "@color:welcome.band@" }
        }
    }
    Rectangle { id: upperBand; width: parent.width; height: root.px(80); color: "@color:welcome.band@" }
    Rectangle { id: lowerBand; anchors.bottom: parent.bottom; width: parent.width; height: root.px(96); color: "@color:welcome.band@" }
    Line { anchors.top: upperBand.bottom; tint: "@color:welcome.line.light@" }
    Line { anchors.bottom: lowerBand.top; tint: "@color:welcome.line.accent@" }

    // --- Mitte: links der Gruß, senkrechte Linie, rechts die Benutzer ----------------------------------------
    Item {
        id: middle
        anchors { left: parent.left; right: parent.right; top: upperBand.bottom; bottom: lowerBand.top }

        Rectangle {
            id: divider
            x: Math.round(parent.width / 2)
            anchors.verticalCenter: parent.verticalCenter
            width: Math.max(1, Math.round(root.unit))
            height: parent.height * 0.86
            gradient: Gradient {
                GradientStop { position: 0; color: "transparent" }
                GradientStop { position: 0.5; color: "@color:welcome.line.light@" }
                GradientStop { position: 1; color: "transparent" }
            }
        }

        Column {
            anchors { right: divider.left; rightMargin: root.px(32); verticalCenter: parent.verticalCenter }
            width: divider.x - root.px(64)
            spacing: root.px(14)
            Item {
                width: parent.width
                height: greeting.height
                Text {
                    x: greeting.x + root.px(2); y: root.px(2)
                    width: greeting.width
                    horizontalAlignment: Text.AlignRight
                    text: greeting.text; font: greeting.font; color: "@color:welcome.text.shadow@"
                }
                Text {
                    id: greeting
                    width: parent.width
                    horizontalAlignment: Text.AlignRight
                    text: root.tr("Willkommen", "Welcome")
                    textFormat: Text.PlainText
                    color: "@color:welcome.text@"
                    font { family: "Fira Sans"; italic: true; weight: Font.DemiBold; pixelSize: root.px(48) }
                }
            }
            Label {
                width: parent.width
                horizontalAlignment: Text.AlignRight
                wrapMode: Text.Wrap
                font.pixelSize: root.px(18)
                text: root.busy ? root.tr("Anmeldung läuft …", "Logging in …")
                                : root.tr("Zum Anmelden den Benutzernamen anklicken", "To log in, click your user name")
            }
        }

        ListView {
            id: users
            objectName: "users"
            readonly property int row: root.px(84)
            readonly property int selectedRow: root.px(root.hintText === "" ? 100 : 170)
            anchors { left: divider.right; leftMargin: root.px(24); right: parent.right; rightMargin: root.px(24)
                      verticalCenter: parent.verticalCenter }
            height: Math.min(contentHeight, parent.height - root.px(40))
            visible: !root.otherUser
            clip: true
            spacing: root.px(6)
            boundsBehavior: Flickable.StopAtBounds
            // Zeilen dürfen nicht ausgelagert werden, sonst ginge ein getipptes Kennwort verloren
            cacheBuffer: 100000
            model: userModel
            currentIndex: root.userIndex
            highlightFollowsCurrentItem: false
            keyNavigationEnabled: false         // Pfeiltasten wertet root aus
            // Die gewählte Zeile ist höher und wächst mit der Sprechblase: sichtbar halten
            onContentHeightChanged: Qt.callLater(users.keepVisible)
            onHeightChanged: Qt.callLater(users.keepVisible)
            function keepVisible(): void { if (currentIndex >= 0) positionViewAtIndex(currentIndex, ListView.Contain) }
            delegate: UserTile { }
        }

        // Benutzer, die nicht in der Liste stehen
        Column {
            anchors { left: divider.right; leftMargin: root.px(32); verticalCenter: parent.verticalCenter }
            visible: root.otherUser
            spacing: root.px(8)
            Field {
                id: otherName
                objectName: "otherName"
                hint: root.tr("Benutzername", "User name")
                onAccepted: otherPassword.input.forceActiveFocus()
            }
            Row {
                spacing: root.px(6)
                Field {
                    id: otherPassword
                    objectName: "otherPassword"
                    secret: true
                    hint: root.tr("Kennwort", "Password")
                    onAccepted: root.login(otherName.text, text)
                }
                ImageButton {
                    source: "images/go.png"
                    Accessible.name: root.tr("Anmelden", "Log in")
                    enabled: !root.busy
                    onClicked: root.login(otherName.text, otherPassword.text)
                }
            }
            Balloon { text: root.otherUser ? root.hintText : "" }
        }
    }

    component UserTile: Item {
        id: tile
        required property int index
        required property string name
        required property string realName
        required property string icon
        readonly property bool selected: ListView.isCurrentItem
        function focusPassword(): void { password.input.forceActiveFocus() }
        function clearPassword(): void { password.clear() }
        onSelectedChanged: if (!selected) password.clear()

        width: ListView.view ? ListView.view.width : 0
        height: selected ? users.selectedRow : users.row
        opacity: selected || hover.containsMouse || root.userIndex < 0 ? 1 : 0.6

        Rectangle {
            anchors.fill: parent
            visible: tile.selected
            radius: root.px(6)
            gradient: Gradient {
                orientation: Gradient.Horizontal
                GradientStop { position: 0; color: "@color:welcome.band@" }
                GradientStop { position: 1; color: "transparent" }
            }
        }
        MouseArea {
            id: hover
            anchors.fill: parent
            hoverEnabled: true
            cursorShape: tile.selected ? Qt.ArrowCursor : Qt.PointingHandCursor
            onClicked: root.selectUser(tile.index)
        }
        Rectangle {
            id: frame
            x: root.px(10)
            y: root.px(10)
            width: root.px(60)
            height: width
            radius: root.px(5)
            color: tile.selected || hover.containsMouse ? "@color:button.hover.3@" : "@color:welcome.line.light@"
            Image {
                anchors.fill: parent
                anchors.margins: root.px(3)
                sourceSize: Qt.size(192, 192)
                fillMode: Image.PreserveAspectCrop
                mipmap: true
                source: tile.icon
                // Bild fehlt oder ist für den Benutzer „sddm“ nicht lesbar
                onStatusChanged: if (status === Image.Error) source = Qt.resolvedUrl("images/user.png")
                Component.onCompleted: if (tile.icon === "") source = Qt.resolvedUrl("images/user.png")
            }
        }
        Label {
            id: caption
            anchors { left: frame.right; leftMargin: root.px(12); right: parent.right; rightMargin: root.px(8) }
            y: tile.selected ? root.px(12) : Math.round((users.row - height) / 2)
            text: tile.realName !== "" ? tile.realName : tile.name
            elide: Text.ElideRight
            font.pixelSize: root.px(19)
        }
        Label {
            id: prompt
            anchors { left: caption.left; top: caption.bottom; topMargin: root.px(4) }
            visible: tile.selected
            text: root.tr("Kennwort eingeben", "Type your password")
        }
        Row {
            anchors { left: caption.left; top: prompt.bottom; topMargin: root.px(4) }
            visible: tile.selected
            spacing: root.px(6)
            Field {
                id: password
                objectName: "password" + tile.index
                secret: true
                onAccepted: root.login(tile.name, text)
            }
            ImageButton {
                objectName: "go" + tile.index
                source: "images/go.png"
                Accessible.name: root.tr("Anmelden", "Log in")
                enabled: !root.busy
                onClicked: root.login(tile.name, password.text)
            }
        }
        Balloon {
            anchors { left: caption.left }
            y: root.px(104)
            text: tile.selected ? root.hintText : ""
        }
    }

    // --- Unterer Streifen: Ausschalten, Sitzung, Tastatur ----------------------------------------------------
    ImageButton {
        id: powerButton
        objectName: "power"
        anchors { left: parent.left; leftMargin: root.px(28); verticalCenter: lowerBand.verticalCenter }
        source: "images/shutdown.png"
        text: root.tr("Computer ausschalten", "Turn off computer")
        onClicked: {
            root.sessionOpen = false
            root.powerOpen = true
            cancelPower.forceActiveFocus()
        }
    }

    component Link: Label {
        id: link
        signal clicked()
        horizontalAlignment: Text.AlignRight
        activeFocusOnTab: true
        Accessible.role: Accessible.Button
        Accessible.name: text
        Keys.onReturnPressed: clicked()
        Keys.onEnterPressed: clicked()
        Keys.onSpacePressed: clicked()
        font.underline: activeFocus || linkMouse.containsMouse
        MouseArea {
            id: linkMouse
            anchors.fill: parent
            hoverEnabled: true
            cursorShape: Qt.PointingHandCursor
            onClicked: link.clicked()
        }
    }
    Column {
        id: links
        anchors { right: parent.right; rightMargin: root.px(28); verticalCenter: lowerBand.verticalCenter }
        spacing: root.px(6)
        Link {
            id: sessionLink
            objectName: "session"
            anchors.right: parent.right
            visible: sessionModel.count > 0
            text: root.tr("Sitzung: ", "Session: ") + root.sessionName
            onClicked: root.sessionOpen = !root.sessionOpen
        }
        Link {
            objectName: "layout"
            readonly property var layouts: keyboard.layouts
            readonly property var current: layouts && layouts.length > keyboard.currentLayout ? layouts[keyboard.currentLayout] : null
            anchors.right: parent.right
            visible: keyboard.enabled && layouts && layouts.length > 1
            text: root.tr("Tastatur: ", "Keyboard: ") + (current ? current.longName : "")
            onClicked: keyboard.currentLayout = (keyboard.currentLayout + 1) % layouts.length
        }
        Link {
            objectName: "other"
            anchors.right: parent.right
            visible: userModel.count > 0
            text: root.otherUser ? root.tr("Zurück zur Benutzerliste", "Back to the user list") : root.tr("Anderer Benutzer …", "Other user …")
            onClicked: {
                if (root.busy)
                    return
                root.message = ""
                root.otherUser = !root.otherUser
                otherPassword.clear()
                root.focusField()
            }
        }
    }

    // Sitzungsliste im Stil eines XP-Menüs. Sie ist immer geladen, damit der Name der gewählten Sitzung bekannt ist.
    Rectangle {
        id: sessionMenu
        objectName: "sessionMenu"
        anchors { right: parent.right; rightMargin: root.px(28); bottom: lowerBand.top; bottomMargin: root.px(4) }
        width: root.px(240)
        height: sessions.height + 4
        visible: root.sessionOpen
        color: "@color:menu.background@"
        border.color: "@color:menu.border@"
        Column {
            id: sessions
            x: 2; y: 2
            width: parent.width - 4
            Repeater {
                model: sessionModel
                delegate: Rectangle {
                    id: entry
                    required property int index
                    required property string name
                    readonly property bool chosen: index === root.sessionIndex
                    onChosenChanged: publish()
                    Component.onCompleted: publish()
                    function publish(): void { if (chosen) root.sessionName = name }
                    width: sessions.width
                    height: root.px(22)
                    color: entryMouse.containsMouse ? "@color:selection.background@" : "transparent"
                    Label {
                        anchors { fill: parent; leftMargin: root.px(8); rightMargin: root.px(8) }
                        verticalAlignment: Text.AlignVCenter
                        elide: Text.ElideRight
                        text: entry.name
                        font.bold: entry.chosen
                        color: entryMouse.containsMouse ? "@color:selection.text@" : "@color:window.text@"
                    }
                    MouseArea {
                        id: entryMouse
                        anchors.fill: parent
                        hoverEnabled: true
                        onClicked: {
                            root.sessionIndex = entry.index
                            root.closePopups()
                        }
                    }
                }
            }
        }
    }

    // --- Ausschalten: eigener Dialog mit drei Knöpfen --------------------------------------------------------
    Rectangle {
        anchors.fill: parent
        visible: root.powerOpen
        color: "#80000000"
        MouseArea { anchors.fill: parent; hoverEnabled: true; onClicked: root.closePopups() }

        Rectangle {
            id: dialog
            objectName: "powerDialog"
            anchors.centerIn: parent
            width: root.px(340)
            height: root.px(200)
            color: "@color:welcome.background@"
            border.color: "@color:welcome.band@"
            Keys.onEscapePressed: root.closePopups()
            MouseArea { anchors.fill: parent }

            Rectangle {
                x: 1; y: 1
                width: parent.width - 2
                height: root.px(42)
                color: "@color:welcome.band@"
                Label {
                    anchors.centerIn: parent
                    text: powerButton.text
                    font.pixelSize: root.px(17)
                }
            }
            Rectangle {
                x: 1
                anchors { bottom: parent.bottom; bottomMargin: 1 }
                width: parent.width - 2
                height: root.px(42)
                color: "@color:welcome.band@"
                Rectangle {
                    id: cancelPower
                    objectName: "cancelPower"
                    anchors { right: parent.right; rightMargin: root.px(10); verticalCenter: parent.verticalCenter }
                    width: root.px(80)
                    height: root.px(23)
                    radius: 3
                    border.color: "@color:button.border@"
                    border.width: activeFocus ? 2 : 1
                    gradient: Gradient {
@stops:button.background@
                    }
                    activeFocusOnTab: true
                    Keys.onReturnPressed: root.closePopups()
                    Keys.onEnterPressed: root.closePopups()
                    Keys.onSpacePressed: root.closePopups()
                    Label {
                        anchors.centerIn: parent
                        text: root.tr("Abbrechen", "Cancel")
                        color: "@color:window.text@"
                        font.pixelSize: root.px(11)
                    }
                    MouseArea { anchors.fill: parent; onClicked: root.closePopups() }
                }
            }
            Row {
                anchors.centerIn: parent
                Repeater {
                    model: [
                        { id: "suspend", icon: "standby", text: root.tr("Standby", "Stand by"), can: sddm.canSuspend },
                        { id: "powerOff", icon: "shutdown", text: root.tr("Ausschalten", "Turn off"), can: sddm.canPowerOff },
                        { id: "reboot", icon: "restart", text: root.tr("Neu starten", "Restart"), can: sddm.canReboot }
                    ]
                    delegate: Item {
                        id: choice
                        required property var modelData
                        width: root.px(104)
                        height: root.px(72)
                        ImageButton {
                            id: choiceButton
                            objectName: choice.modelData.id
                            anchors.horizontalCenter: parent.horizontalCenter
                            size: root.px(36)
                            source: "images/" + choice.modelData.icon + ".png"
                            enabled: choice.modelData.can && root.powerOpen
                            Accessible.name: choice.modelData.text
                            onClicked: {
                                root.closePopups()
                                if (choice.modelData.id === "suspend")
                                    sddm.suspend()
                                else if (choice.modelData.id === "powerOff")
                                    sddm.powerOff()
                                else
                                    sddm.reboot()
                            }
                        }
                        Label {
                            anchors { horizontalCenter: parent.horizontalCenter; top: choiceButton.bottom; topMargin: root.px(8) }
                            text: choice.modelData.text
                            opacity: choice.modelData.can ? 1 : 0.5
                            font.bold: true
                        }
                    }
                }
            }
        }
    }
}
"""


def main_qml(t):
    text = MAIN.replace("@note@", NOTE)
    text = re.sub(r"@color:([\w.]+)@", lambda m: t.color(m[1]), text)
    return re.sub(r"@stops:([\w.]+)@", lambda m: "\n".join(
        f'                        GradientStop {{ position: {o}; color: "{c}" }}' for o, c in t.gradient(m[1])), text)


def build():
    t = load_variant("blue")
    files = {"metadata.desktop": METADATA, "theme.conf": CONFIG, "Main.qml": main_qml(t)}
    files.update({f"images-src/{n}.svg": text for n, text in images(t).items()})
    return files


def main():
    files = build()
    existing = {str(p.relative_to(PKG)) for p in PKG.rglob("*") if p.is_file()}
    stale = [n for n, text in files.items() if not (PKG / n).is_file() or (PKG / n).read_text(encoding="utf-8") != text]
    extra = sorted(existing - set(files))
    if "--check" in sys.argv[1:]:
        if stale or extra:
            print("Veraltet – bitte tools/make-sddm.py ausführen:\n  " + "\n  ".join(stale + extra))
            return 1
        print("OK: Anmelde-Theme ist aktuell.")
        return 0
    if extra:
        print("Unbekannte Dateien bleiben liegen: " + ", ".join(extra))
    for n, text in files.items():
        (PKG / n).parent.mkdir(parents=True, exist_ok=True)
        (PKG / n).write_text(text, encoding="utf-8")
    print(f"{len(files)} Dateien ({len(stale)} neu)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
