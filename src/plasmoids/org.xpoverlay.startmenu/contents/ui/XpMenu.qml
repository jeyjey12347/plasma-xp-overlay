/*
    SPDX-FileCopyrightText: 2026 plasma-xp-overlay
    SPDX-License-Identifier: GPL-2.0-or-later

    Inhalt des XP-Startmenüs: Kopf mit Benutzerbild und Name, links Programme, rechts Orte,
    unten Abmelden und Ausschalten. Farben und Maße kommen aus XpTheme.qml (tokens/luna.json).

    Tastatur: Pfeiltasten, Eingabe, Escape, Tab (Spalte wechseln), Menü-Taste (Kontextmenü).
    Tippen startet die Suche (gab es in XP nicht); die Treffer ersetzen die linke Spalte.
*/
pragma ComponentBehavior: Bound

import QtQuick
import QtQuick.Window

import org.kde.coreaddons as KCoreAddons
import org.kde.kcmutils as KCMUtils
import org.kde.kirigami as Kirigami
import org.kde.plasma.private.kicker as Kicker

import "code/tools.js" as Tools

FocusScope {
    id: root

    required property KickerModel kickerModel
    required property Component subMenuComponent
    property real maximumHeight: 10000
    property Kicker.SubMenu childDialog: null
    property Item childOwner: null

    signal interactionConcluded()
    signal focusRequested()

    readonly property bool searching: searchField.text !== ""
    // Auswahl (Maus und Tastatur teilen sie sich): eine Zeile oder ein Knopf im Fuß
    property Item current: null

    readonly property int leftWidth: Math.ceil(Math.max(XpTheme.minimumWidth / 2, Math.min(230, pinnedColumn.wanted)))
    readonly property int rightWidth: Math.ceil(Math.max(XpTheme.minimumWidth / 2, Math.min(260, placesColumn.wanted)))
    readonly property int fixedLeft: 5 + 8 + 8 + allPrograms.height + 4
    // Was nicht mehr auf den Bildschirm passt, fällt bei den oft benutzten Programmen weg
    readonly property int room: Math.floor((maximumHeight - XpTheme.headerHeight - XpTheme.footerHeight - 2 - fixedLeft) / XpTheme.leftRow)
    readonly property var frequentShown: kickerModel.frequent.slice(0, Math.max(0, room - kickerModel.pinned.length))
    readonly property int bodyHeight: Math.max(fixedLeft + (kickerModel.pinned.length + frequentShown.length) * XpTheme.leftRow, 5 + placesColumn.implicitHeight + 5)

    width: leftWidth + rightWidth
    height: XpTheme.headerHeight + 2 + bodyHeight + XpTheme.footerHeight
    focus: true

    function reset(): void {
        closeSubMenu();
        searchField.text = "";
        current = null;
        searchField.forceActiveFocus();
    }

    // ---- Auswahl und Untermenüs -------------------------------------------------

    onCurrentChanged: subMenuTimer.restart()

    // Untermenü zu (auch durch „Links“ im Untermenü): Tastatur zurück ins Hauptfenster
    onChildDialogChanged: {
        if (!childDialog) {
            childOwner = null;
            root.focusRequested();
        }
    }

    // Untermenüs gehen beim Verweilen auf und bleiben kurz offen, damit die Maus schräg
    // hinüberfahren kann (XP: rund 400 ms)
    Timer {
        id: subMenuTimer
        interval: 300
        onTriggered: {
            if (ActionMenu.opened || (!root.current && root.childDialog)) {
                return;
            }
            if (root.current && root.current.entry?.children) {
                root.openSubMenu(root.current, false);
            } else if (root.childDialog && root.current !== root.childOwner) {
                root.closeSubMenu();
            }
        }
    }

    function openSubMenu(item: Item, selectFirst: bool): void {
        if (childDialog && childOwner === item) {
            if (selectFirst) {
                childDialog.requestActivate();
                childDialog.mainItem.forceActiveFocus(Qt.TabFocusReason);
                childDialog.mainItem.currentIndex = 0;
            }
            return;
        }
        closeSubMenu();
        childOwner = item;
        childDialog = subMenuComponent.createObject(item, {
            mainSearchField: searchField,
            visualParent: item,
            model: item.entry.children,
            visible: true,
            dialogMirrored: root.LayoutMirroring.enabled
        }) as Kicker.SubMenu;
        childDialog.interactionConcluded.connect(root.interactionConcluded);
        childDialog.mainItem.forceActiveFocus(Qt.TabFocusReason);
        if (selectFirst) {
            childDialog.mainItem.currentIndex = 0;
        }
    }

    function closeSubMenu(): void {
        if (childDialog) {
            childDialog.delayedDestroy();
        }
        childDialog = null;
        childOwner = null;
    }

    function activate(item: Item): void {
        if (!item) {
            return;
        }
        if (item.entry.children) {
            openSubMenu(item, true);
        } else if (kickerModel.trigger(item.entry)) {
            root.interactionConcluded();
        }
    }

    function openContextMenu(item: Item, x: var, y: var): void {
        const entry = item?.entry;
        if (!entry || entry.plain || !(entry.source || entry.actions)) {
            return;
        }
        contextDelegate.index = entry.row ?? 0;
        contextDelegate.baseModel = entry.actions ? kickerModel.sessionActions : entry.source;
        ActionMenu.visualParent = item;
        ActionMenu.delegate = contextDelegate;
        if (entry.actions) {
            ActionMenu.actionList = entry.actions;
        } else {
            const favoritesModel = kickerModel.rootModel.favoritesModel;
            Tools.fillActionMenu((...args) => i18nd("plasma_applet_org.kde.plasma.kicker", ...args), ActionMenu,
                                 entry.model?.actionList ?? [], favoritesModel, entry.id);
        }
        if (ActionMenu.actionList?.length) {
            ActionMenu.open(x, y);
        }
    }

    QtObject {
        id: contextDelegate
        property int index: 0
        property var baseModel: null
        signal interactionConcluded()
        onInteractionConcluded: root.interactionConcluded()
    }

    // ---- Tastatur ---------------------------------------------------------------

    function visibleRows(repeater: Repeater): var {
        const rows = [];
        for (let i = 0; i < repeater.count; ++i) {
            const item = repeater.itemAt(i);
            if (item && item.entry) {
                rows.push(item);
            }
        }
        return rows;
    }

    function columns(): var {
        return [
            [...visibleRows(pinnedRows), ...visibleRows(frequentRows), allPrograms],
            visibleRows(placeRows).map(loader => loader.item).filter(item => item && item.entry),
            visibleRows(sessionRows)
        ];
    }

    function moveVertical(step: int): void {
        const cols = columns();
        const c = cols.findIndex(col => col.includes(current));
        if (c < 0) {
            // XP: „Runter“ beginnt oben links, „Hoch“ ganz unten
            current = step > 0 ? cols[0][0] : cols[0][cols[0].length - 1];
            return;
        }
        if (c === 2) {
            current = step > 0 ? cols[0][0] : cols[1][cols[1].length - 1];
            return;
        }
        const next = cols[c].indexOf(current) + step;
        if (next >= 0 && next < cols[c].length) {
            current = cols[c][next];
        } else {
            current = cols[2][0] ?? cols[c][next < 0 ? cols[c].length - 1 : 0];
        }
    }

    function moveHorizontal(step: int): void {
        const cols = columns();
        const c = cols.findIndex(col => col.includes(current));
        if (c < 0) {
            current = cols[0][0];
        } else if (c === 2) {
            current = cols[2][Math.max(0, Math.min(cols[2].length - 1, cols[2].indexOf(current) + step))];
        } else if (step > 0 && current.entry.children) {
            openSubMenu(current, true);
        } else {
            // andere Spalte, Zeile auf gleicher Höhe
            const y = current.mapToItem(root, 0, current.height / 2).y;
            const other = cols[1 - c];
            let best = other[0];
            for (const item of other) {
                const distance = i => Math.abs(i.mapToItem(root, 0, i.height / 2).y - y);
                if (distance(item) < distance(best)) {
                    best = item;
                }
            }
            current = best;
        }
    }

    function handleKey(event: KeyEvent): void {
        const mirrored = root.LayoutMirroring.enabled ? -1 : 1;
        event.accepted = true;
        switch (event.key) {
        case Qt.Key_Escape:
            if (searching) {
                searchField.text = "";
            } else {
                root.interactionConcluded();
            }
            return;
        case Qt.Key_Down:
        case Qt.Key_Up: {
            const step = event.key === Qt.Key_Down ? 1 : -1;
            searching ? results.moveSelection(step) : moveVertical(step);
            return;
        }
        case Qt.Key_Return:
        case Qt.Key_Enter:
            searching ? results.launch() : activate(current);
            return;
        case Qt.Key_Tab:
        case Qt.Key_Backtab:
            if (!searching) {
                const cols = columns();
                const c = cols.findIndex(col => col.includes(current));
                const back = event.key === Qt.Key_Backtab;
                current = cols[c < 0 ? (back ? 2 : 0) : (c + (back ? 2 : 1)) % 3][0] ?? null;
            }
            return;
        case Qt.Key_Menu:
            searching ? results.openMenu() : openContextMenu(current, undefined, undefined);
            return;
        case Qt.Key_Left:
        case Qt.Key_Right:
            if (!searching) {
                moveHorizontal((event.key === Qt.Key_Right ? 1 : -1) * mirrored);
                return;
            }
            break;
        case Qt.Key_Space:
            if (!searching) {
                activate(current);
                return;
            }
            break;
        }
        event.accepted = false;
    }

    // ---- Flächen ----------------------------------------------------------------

    // Kopf mit runden oberen Ecken; darunter eckig
    Rectangle {
        id: header
        width: parent.width
        height: XpTheme.headerHeight
        topLeftRadius: 7
        topRightRadius: 7
        gradient: XpTheme.headerGradient

        Item {
            id: picture
            x: 7
            y: 6
            width: XpTheme.pictureSize + 5
            height: width

            Rectangle {
                anchors.fill: parent
                radius: 4
                color: XpTheme.pictureBackground
                border.width: 1
                border.color: XpTheme.pictureBorder
            }
            Image {
                id: face
                anchors.centerIn: parent
                width: XpTheme.pictureSize
                height: width
                source: kuser.faceIconUrl
                sourceSize: Qt.size(width * 2, height * 2)
                fillMode: Image.PreserveAspectCrop
                cache: false
                visible: status === Image.Ready
            }
            Image {
                anchors.fill: face
                source: "../images/user.svg"
                sourceSize: Qt.size(96, 96)
                visible: !face.visible
            }
            MouseArea {
                anchors.fill: parent
                cursorShape: Qt.PointingHandCursor
                onClicked: {
                    KCMUtils.KCMLauncher.openSystemSettings("kcm_users");
                    root.interactionConcluded();
                }
            }
        }

        Text {
            id: userName
            anchors.left: picture.right
            anchors.leftMargin: 7
            anchors.right: parent.right
            anchors.rightMargin: 10
            anchors.verticalCenter: picture.verticalCenter
            text: kuser.fullName !== "" ? kuser.fullName : kuser.loginName
            textFormat: Text.PlainText
            // XP: Franklin Gothic Medium 14 pt (proprietär, wird nicht mitgeliefert)
            font.family: ["Franklin Gothic Medium", "Libre Franklin", "Fira Sans", "Fira Sans Medium"].find(f => Qt.fontFamilies().includes(f)) ?? Kirigami.Theme.defaultFont.family
            font.weight: Font.Medium
            font.pixelSize: 19
            color: XpTheme.headerText
            style: Text.Raised
            styleColor: XpTheme.headerShadow
            elide: Text.ElideRight
        }
    }

    KCoreAddons.KUser {
        id: kuser
    }

    Item {
        id: body
        y: header.height
        width: parent.width
        height: root.bodyHeight + 2

        Rectangle {
            width: root.leftWidth
            height: parent.height
            color: XpTheme.leftBackground
        }
        Rectangle {
            x: root.leftWidth
            width: root.rightWidth
            height: parent.height
            color: XpTheme.rightBackground
        }
        Rectangle {
            x: root.leftWidth - 1
            width: 1
            height: parent.height
            color: XpTheme.divider
        }
        // orange Linie, läuft zu den Seiten aus
        Rectangle {
            width: parent.width
            height: 2
            gradient: Gradient {
                orientation: Gradient.Horizontal
                GradientStop { position: 0; color: XpTheme.leftBackground }
                GradientStop { position: 0.45; color: XpTheme.accent }
                GradientStop { position: 1; color: XpTheme.rightBackground }
            }
        }
    }

    Rectangle {
        id: footer
        y: body.y + body.height
        width: parent.width
        height: XpTheme.footerHeight
        gradient: XpTheme.footerGradient

        Row {
            anchors.right: parent.right
            anchors.rightMargin: 5
            anchors.verticalCenter: parent.verticalCenter
            anchors.verticalCenterOffset: -1
            spacing: 5

            Repeater {
                id: sessionRows
                model: root.kickerModel.session
                delegate: XpFooterButton {
                    id: button
                    required property var modelData
                    entry: modelData
                    selected: root.current === button
                    onSelectRequested: root.current = button
                    onLeaveRequested: if (root.current === button) { root.current = null }
                    onActivated: root.activate(button)
                    onMenuRequested: (x, y) => root.openContextMenu(button, x, y)
                }
            }
        }
    }

    // Außenkanten
    Rectangle {
        y: 7
        width: 1
        height: parent.height - y
        color: XpTheme.border
    }
    Rectangle {
        anchors.right: parent.right
        y: 7
        width: 1
        height: parent.height - y
        color: XpTheme.border
    }
    Rectangle {
        anchors.right: parent.right
        anchors.rightMargin: 1
        y: 7
        width: 1
        height: parent.height - y
        color: XpTheme.borderLight
    }

    // ---- linke Spalte -----------------------------------------------------------

    component LeftRow: XpMenuEntry {
        id: row
        width: root.leftWidth - 2
        height: XpTheme.leftRow
        selected: root.current === row
        onSelectRequested: root.current = row
        onLeaveRequested: if (root.current === row && root.childOwner !== row) { root.current = null }
        onActivated: root.activate(row)
        onMenuRequested: (x, y) => root.openContextMenu(row, x, y)
    }

    Item {
        id: leftPane
        x: 1
        y: body.y + 7
        width: root.leftWidth - 2
        height: body.height - 7
        visible: !root.searching

        Column {
            id: pinnedColumn
            width: parent.width
            readonly property real wanted: {
                let w = 0;
                for (const item of children) {
                    w = Math.max(w, (item as XpMenuEntry)?.wantedWidth ?? 0);
                }
                return w + 2;
            }

            Repeater {
                id: pinnedRows
                model: root.kickerModel.pinned
                delegate: LeftRow {
                    required property var modelData
                    entry: modelData
                }
            }
            XpSeparator {
                width: parent.width
                visible: root.kickerModel.pinned.length > 0 && root.frequentShown.length > 0
            }
            Repeater {
                id: frequentRows
                model: root.frequentShown
                delegate: LeftRow {
                    required property var modelData
                    entry: modelData
                }
            }
        }

        XpSeparator {
            width: parent.width
            anchors.bottom: allPrograms.top
        }

        // „Alle Programme“: fett und mittig, mit grünem Pfeil
        Item {
            id: allPrograms
            readonly property var entry: ({
                title: root.kickerModel.tr("Alle Programme", "All Programs"),
                children: root.kickerModel.rootModel
            })
            readonly property bool selected: root.current === allPrograms

            anchors.bottom: parent.bottom
            anchors.bottomMargin: 4
            width: parent.width
            height: 28

            Accessible.role: Accessible.MenuItem
            Accessible.name: entry.title
            Accessible.onPressAction: root.activate(allPrograms)

            Rectangle {
                anchors.fill: parent
                anchors.leftMargin: 4
                anchors.rightMargin: 4
                visible: allPrograms.selected
                color: XpTheme.highlight
            }
            Row {
                anchors.centerIn: parent
                spacing: 11
                XpLabel {
                    anchors.verticalCenter: parent.verticalCenter
                    text: allPrograms.entry.title
                    font.bold: true
                    color: allPrograms.selected ? XpTheme.highlightText : XpTheme.leftText
                }
                Image {
                    width: 18
                    height: 24
                    source: "../images/all-programs.svg"
                    sourceSize: Qt.size(72, 96)
                    mipmap: true
                    mirror: root.LayoutMirroring.enabled
                }
            }
            MouseArea {
                anchors.fill: parent
                hoverEnabled: true
                onPositionChanged: if (!allPrograms.selected) { root.current = allPrograms }
                onExited: if (root.current === allPrograms && root.childOwner !== allPrograms) { root.current = null }
                onClicked: root.activate(allPrograms)
            }
        }
    }

    // ---- rechte Spalte ----------------------------------------------------------

    Column {
        id: placesColumn
        x: root.leftWidth
        y: body.y + 7
        width: root.rightWidth - 2
        readonly property real wanted: {
            let w = 0;
            for (const item of children) {
                w = Math.max(w, ((item as Loader)?.item as XpMenuEntry)?.wantedWidth ?? 0);
            }
            return w + 2;
        }

        Repeater {
            id: placeRows
            model: root.kickerModel.places
            delegate: Loader {
                id: loader
                required property var modelData
                readonly property var entry: modelData
                width: placesColumn.width
                sourceComponent: modelData ? placeRow : placeSeparator

                Component {
                    id: placeSeparator
                    XpSeparator {
                        implicitHeight: 10
                        color: XpTheme.rightSeparator
                        plateau: 0.7
                    }
                }
                Component {
                    id: placeRow
                    XpMenuEntry {
                        id: place
                        implicitHeight: XpTheme.rightRow
                        entry: loader.modelData
                        iconSize: 24
                        textColor: XpTheme.rightText
                        selected: root.current === place
                        onSelectRequested: root.current = place
                        onLeaveRequested: if (root.current === place && root.childOwner !== place) { root.current = null }
                        onActivated: root.activate(place)
                        onMenuRequested: (x, y) => root.openContextMenu(place, x, y)
                    }
                }
            }
        }
    }

    // ---- Suche ------------------------------------------------------------------

    Item {
        id: searchPane
        x: 1
        y: body.y + 7
        width: root.leftWidth - 2
        height: body.height - 7
        // nicht visible: das Feld behält den Tastaturfokus, damit Tippen sofort sucht
        opacity: root.searching ? 1 : 0
        enabled: true

        ListView {
            id: results
            anchors.fill: parent
            anchors.bottomMargin: 34
            clip: true
            visible: root.searching
            boundsBehavior: Flickable.StopAtBounds
            keyNavigationEnabled: false
            model: root.searching && root.kickerModel.runnerModel.count > 0 ? root.kickerModel.runnerModel.modelForRow(0) : null
            currentIndex: 0
            onCountChanged: {
                currentIndex = count > 0 ? 0 : -1;
                if (launchTimer.running) {
                    Qt.callLater(results.launchIfReady);
                }
            }

            delegate: XpMenuEntry {
                id: result
                required property var model
                required property int index
                width: ListView.view.width
                height: XpTheme.leftRow
                entry: ({ title: model.display ?? "", subtitle: model.description ?? "", icon: model.decoration ?? "",
                          id: model.favoriteId ?? "", source: ListView.view.model, row: index, model: model })
                selected: ListView.isCurrentItem
                onSelectRequested: results.currentIndex = index
                onActivated: root.activate(result)
                onMenuRequested: (x, y) => root.openContextMenu(result, x, y)
            }

            function moveSelection(step: int): void {
                if (count > 0) {
                    currentIndex = (currentIndex + step + count) % count;
                    positionViewAtIndex(currentIndex, ListView.Contain);
                }
            }
            function openMenu(): void {
                root.openContextMenu(currentItem, undefined, undefined);
            }
            // Wer schnell tippt und Eingabe drückt, soll nicht einen alten Treffer starten:
            // bis der erste Treffer zum Text passt, höchstens 750 ms warten (wie Kicker)
            function launchIfReady(): void {
                const title = (currentItem?.entry.title ?? "").toLowerCase();
                if (currentItem && (!root.kickerModel.runnerModel.querying || title.includes(searchField.text.toLowerCase()))) {
                    launchTimer.stop();
                    root.activate(currentItem);
                }
            }
            function launch(): void {
                launchTimer.restart();
                launchIfReady();
            }
            Timer {
                id: launchTimer
                interval: 750
                onTriggered: root.activate(results.currentItem)
            }
            Connections {
                target: root.kickerModel.runnerModel
                enabled: launchTimer.running
                function onQueryFinished() { Qt.callLater(results.launchIfReady) }
            }
        }

        XpLabel {
            anchors.horizontalCenter: parent.horizontalCenter
            y: 12
            visible: root.searching && results.count === 0 && !root.kickerModel.runnerModel.querying
            text: root.kickerModel.tr("Keine Treffer", "No matches")
            color: XpTheme.leftSubText
        }

        Rectangle {
            anchors.left: parent.left
            anchors.right: parent.right
            anchors.bottom: parent.bottom
            anchors.margins: 6
            height: 22
            color: "#FFFFFF"
            border.width: 1
            border.color: XpTheme.inputBorder

            TextInput {
                id: searchField
                anchors.fill: parent
                anchors.leftMargin: 4
                anchors.rightMargin: 4
                verticalAlignment: TextInput.AlignVCenter
                focus: true
                clip: true
                font.family: Kirigami.Theme.defaultFont.family
                font.pointSize: Kirigami.Theme.defaultFont.pointSize
                color: XpTheme.leftText
                selectionColor: XpTheme.highlight
                selectedTextColor: XpTheme.highlightText
                Accessible.name: root.kickerModel.tr("Suchen", "Search")

                Keys.priority: Keys.BeforeItem
                Keys.onPressed: event => root.handleKey(event)

                onTextChanged: {
                    root.closeSubMenu();
                    root.current = null;
                    launchTimer.stop();
                    root.kickerModel.runnerModel.query = text;
                }
            }
        }
    }
}
