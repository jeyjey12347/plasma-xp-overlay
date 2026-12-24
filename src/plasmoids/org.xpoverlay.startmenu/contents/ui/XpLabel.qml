/*
    SPDX-FileCopyrightText: 2026 plasma-xp-overlay
    SPDX-License-Identifier: GPL-2.0-or-later

    Text in der Systemschrift. Die Fettschrift des freien Tahoma-Nachbaus (Wine) hat die
    richtigen Breiten, ist aber kaum dicker als die normale. Fetter Text wird deshalb ein
    zweites Mal 0,8 px versetzt darübergezeichnet; das trifft die Strichstärke von XP.
*/
import QtQuick

import org.kde.kirigami as Kirigami

Text {
    id: root

    textFormat: Text.PlainText
    font.family: Kirigami.Theme.defaultFont.family
    font.pointSize: Kirigami.Theme.defaultFont.pointSize

    Loader {
        active: root.font.bold && root.font.family === "Tahoma"
        x: 0.8
        width: root.width
        sourceComponent: Text {
            textFormat: Text.PlainText
            text: root.text
            font: root.font
            color: root.color
            wrapMode: root.wrapMode
            elide: root.elide
            maximumLineCount: root.maximumLineCount
            Accessible.ignored: true
        }
    }
}
