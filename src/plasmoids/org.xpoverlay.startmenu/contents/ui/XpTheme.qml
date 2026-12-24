/*
    SPDX-FileCopyrightText: 2026 plasma-xp-overlay
    SPDX-License-Identifier: GPL-2.0-or-later

    erzeugt von tools/make-startmenu.py, nicht von Hand bearbeiten
*/
pragma Singleton

import QtQuick
import org.kde.ksvg as KSvg

QtObject {
    id: theme

    // Die Plasma-Stile luna-olive und luna-silver tragen im Start-Knopf eine unsichtbare Marke
    property string variant: "blue"
    readonly property KSvg.Svg marker: KSvg.Svg {
        imagePath: "widgets/xp-startbutton"
        onRepaintNeeded: theme.detect()
    }
    Component.onCompleted: detect()

    function detect() {
        variant = ["olive", "silver"].find(name => marker.hasElement("hint-variant-" + name)) ?? "blue";
    }

    readonly property var palettes: ({
        blue: {
            leftBackground: "#FFFFFF",
            rightBackground: "#D3E5FA",
            leftText: "#000000",
            leftSubText: "#808080",
            rightText: "#0A246A",
            leftSeparator: "#BEBEBE",
            rightSeparator: "#AFC4E0",
            divider: "#BECCD6",
            accent: "#DA8B45",
            border: "#3A5096",
            borderLight: "#7C9ADB",
            headerText: "#FFFFFF",
            headerShadow: "#1A3F87",
            highlight: "#316AC5",
            highlightText: "#FFFFFF",
            pictureBackground: "#C9D6EE",
            pictureBorder: "#5B7FC4",
            menuBackground: "#FFFFFF",
            menuBorder: "#ACA899",
            inputBorder: "#7F9DB9",
            header: ["#3B7AEA", "#5B9EFC", "#2266C7", "#0C5ECC", "#0D5FCB", "#1467D1", "#196CD4", "#2072D6", "#2677E0", "#2D7FE3", "#3689E5", "#428CF0", "#428CF0"],
            footer: ["#4489E3", "#3E89E5", "#3684EB", "#287BE1", "#1D6FDD", "#1769D7", "#1264D0"],
        },
        olive: {
            leftBackground: "#FFFFFF",
            rightBackground: "#E5EBD3",
            leftText: "#000000",
            leftSubText: "#808080",
            rightText: "#3A4A1C",
            leftSeparator: "#BEBEBE",
            rightSeparator: "#C2CDA4",
            divider: "#C6CFB2",
            accent: "#DA8B45",
            border: "#5E764F",
            borderLight: "#ABBD85",
            headerText: "#FFFFFF",
            headerShadow: "#41400A",
            highlight: "#93A070",
            highlightText: "#FFFFFF",
            pictureBackground: "#DCE3C6",
            pictureBorder: "#758D5E",
            menuBackground: "#FFFFFF",
            menuBorder: "#ACA899",
            inputBorder: "#A4B97F",
            header: ["#8A9B50", "#A1B26A", "#778645", "#728042", "#728142", "#788746", "#7C8C48", "#80914A", "#85964D", "#8B9D51", "#93A555", "#96A958", "#96A958"],
            footer: ["#899A4F", "#889A4F", "#85964E", "#7D8D49", "#758444", "#707E41", "#6B793E"],
        },
        silver: {
            leftBackground: "#FFFFFF",
            rightBackground: "#EEF0F6",
            leftText: "#000000",
            leftSubText: "#808080",
            rightText: "#2C2C44",
            leftSeparator: "#BEBEBE",
            rightSeparator: "#C9CAD8",
            divider: "#CBCCDA",
            accent: "#DA8B45",
            border: "#66667E",
            borderLight: "#C6C6D6",
            headerText: "#FFFFFF",
            headerShadow: "#3C3C54",
            highlight: "#B2B4BF",
            highlightText: "#000000",
            pictureBackground: "#E6E6EE",
            pictureBorder: "#83829D",
            menuBackground: "#FFFFFF",
            menuBorder: "#9D9DA1",
            inputBorder: "#A5ACB2",
            header: ["#9292A9", "#ADADBF", "#7F7F9B", "#7B7B97", "#7B7B97", "#81819C", "#84849F", "#8989A2", "#8D8DA6", "#9393AA", "#9A9AB0", "#9E9EB3", "#9E9EB3"],
            footer: ["#9090A7", "#8F8FA7", "#8C8CA5", "#85859F", "#7C7C98", "#787895", "#747491"],
        },
    })
    readonly property var palette: palettes[variant]

    readonly property color leftBackground: palette.leftBackground
    readonly property color rightBackground: palette.rightBackground
    readonly property color leftText: palette.leftText
    readonly property color leftSubText: palette.leftSubText
    readonly property color rightText: palette.rightText
    readonly property color leftSeparator: palette.leftSeparator
    readonly property color rightSeparator: palette.rightSeparator
    readonly property color divider: palette.divider
    readonly property color accent: palette.accent
    readonly property color border: palette.border
    readonly property color borderLight: palette.borderLight
    readonly property color headerText: palette.headerText
    readonly property color headerShadow: palette.headerShadow
    readonly property color highlight: palette.highlight
    readonly property color highlightText: palette.highlightText
    readonly property color pictureBackground: palette.pictureBackground
    readonly property color pictureBorder: palette.pictureBorder
    readonly property color menuBackground: palette.menuBackground
    readonly property color menuBorder: palette.menuBorder
    readonly property color inputBorder: palette.inputBorder

    readonly property int minimumWidth: 380
    readonly property int headerHeight: 64
    readonly property int footerHeight: 41
    readonly property int leftRow: 40
    readonly property int rightRow: 32
    readonly property int pictureSize: 48

    readonly property Gradient headerGradient: Gradient {
        GradientStop { position: 0.0; color: theme.palette.header[0] }
        GradientStop { position: 0.047; color: theme.palette.header[1] }
        GradientStop { position: 0.093; color: theme.palette.header[2] }
        GradientStop { position: 0.186; color: theme.palette.header[3] }
        GradientStop { position: 0.279; color: theme.palette.header[4] }
        GradientStop { position: 0.372; color: theme.palette.header[5] }
        GradientStop { position: 0.465; color: theme.palette.header[6] }
        GradientStop { position: 0.558; color: theme.palette.header[7] }
        GradientStop { position: 0.651; color: theme.palette.header[8] }
        GradientStop { position: 0.744; color: theme.palette.header[9] }
        GradientStop { position: 0.837; color: theme.palette.header[10] }
        GradientStop { position: 0.93; color: theme.palette.header[11] }
        GradientStop { position: 1.0; color: theme.palette.header[12] }
    }

    readonly property Gradient footerGradient: Gradient {
        GradientStop { position: 0.0; color: theme.palette.footer[0] }
        GradientStop { position: 0.167; color: theme.palette.footer[1] }
        GradientStop { position: 0.333; color: theme.palette.footer[2] }
        GradientStop { position: 0.5; color: theme.palette.footer[3] }
        GradientStop { position: 0.667; color: theme.palette.footer[4] }
        GradientStop { position: 0.833; color: theme.palette.footer[5] }
        GradientStop { position: 1.0; color: theme.palette.footer[6] }
    }
}
