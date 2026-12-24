/*
    SPDX-FileCopyrightText: 2026 plasma-xp-overlay
    SPDX-License-Identifier: GPL-2.0-or-later

    erzeugt von tools/make-startmenu.py, nicht von Hand bearbeiten
*/
pragma Singleton

import QtQuick

QtObject {
    readonly property color leftBackground: "#FFFFFF"
    readonly property color rightBackground: "#D3E5FA"
    readonly property color leftText: "#000000"
    readonly property color leftSubText: "#808080"
    readonly property color rightText: "#0A246A"
    readonly property color leftSeparator: "#BEBEBE"
    readonly property color rightSeparator: "#AFC4E0"
    readonly property color divider: "#BECCD6"
    readonly property color accent: "#DA8B45"
    readonly property color border: "#3A5096"
    readonly property color borderLight: "#7C9ADB"
    readonly property color headerText: "#FFFFFF"
    readonly property color headerShadow: "#1A3F87"
    readonly property color highlight: "#316AC5"
    readonly property color highlightText: "#FFFFFF"
    readonly property color menuBackground: "#FFFFFF"
    readonly property color menuBorder: "#ACA899"
    readonly property color inputBorder: "#7F9DB9"

    readonly property int minimumWidth: 380
    readonly property int headerHeight: 64
    readonly property int footerHeight: 41
    readonly property int leftRow: 40
    readonly property int rightRow: 32
    readonly property int pictureSize: 48

    readonly property Gradient headerGradient: Gradient {
        GradientStop { position: 0.0; color: "#3B7AEA" }
        GradientStop { position: 0.047; color: "#5B9EFC" }
        GradientStop { position: 0.093; color: "#2266C7" }
        GradientStop { position: 0.186; color: "#0C5ECC" }
        GradientStop { position: 0.279; color: "#0D5FCB" }
        GradientStop { position: 0.372; color: "#1467D1" }
        GradientStop { position: 0.465; color: "#196CD4" }
        GradientStop { position: 0.558; color: "#2072D6" }
        GradientStop { position: 0.651; color: "#2677E0" }
        GradientStop { position: 0.744; color: "#2D7FE3" }
        GradientStop { position: 0.837; color: "#3689E5" }
        GradientStop { position: 0.93; color: "#428CF0" }
        GradientStop { position: 1.0; color: "#428CF0" }
    }

    readonly property Gradient footerGradient: Gradient {
        GradientStop { position: 0.0; color: "#4489E3" }
        GradientStop { position: 0.167; color: "#3E89E5" }
        GradientStop { position: 0.333; color: "#3684EB" }
        GradientStop { position: 0.5; color: "#287BE1" }
        GradientStop { position: 0.667; color: "#1D6FDD" }
        GradientStop { position: 0.833; color: "#1769D7" }
        GradientStop { position: 1.0; color: "#1264D0" }
    }
}
