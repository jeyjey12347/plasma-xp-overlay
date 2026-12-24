/*
    SPDX-FileCopyrightText: 2014 Eike Hein <hein@kde.org>
    SPDX-FileCopyrightText: 2026 plasma-xp-overlay

    SPDX-License-Identifier: GPL-2.0-or-later

    XP-Overlay (Abzweig von plasma-desktop v6.8.4): auf die Einstellungen des XP-Menüs gekürzt.
*/
import QtQuick
import QtQuick.Controls as QQC2

import org.kde.kcmutils as KCMUtils
import org.kde.kirigami as Kirigami

KCMUtils.SimpleKCM {
    id: configGeneral

    property alias cfg_showInternet: showInternet.checked
    property alias cfg_showEmail: showEmail.checked
    property alias cfg_frequentCount: frequentCount.value
    property alias cfg_appNameFormat: appNameFormat.currentIndex
    property alias cfg_limitDepth: limitDepth.checked
    property alias cfg_alphaSort: alphaSort.checked
    property alias cfg_highlightNewlyInstalledApps: highlightNewlyInstalledApps.checked
    property alias cfg_useExtraRunners: useExtraRunners.checked

    readonly property bool german: (Qt.locale().uiLanguages[0] ?? Qt.locale().name).startsWith("de")
    function tr(de: string, en: string): string {
        return german ? de : en;
    }

    Kirigami.FormLayout {
        QQC2.CheckBox {
            id: showInternet
            Kirigami.FormData.label: configGeneral.tr("Linke Spalte:", "Left column:")
            text: configGeneral.tr("Internet (Standard-Browser)", "Internet (default browser)")
        }
        QQC2.CheckBox {
            id: showEmail
            text: configGeneral.tr("E-Mail (erstes gefundene Mailprogramm)", "E-mail (first mail program found)")
        }
        QQC2.SpinBox {
            id: frequentCount
            Kirigami.FormData.label: configGeneral.tr("Oft benutzte Programme:", "Frequently used programs:")
            from: 0
            to: 15
        }

        Item {
            Kirigami.FormData.isSection: true
        }

        QQC2.ComboBox {
            id: appNameFormat
            Kirigami.FormData.label: i18ndc("plasma_applet_org.kde.plasma.kicker", "@label:listbox", "Show applications as:")
            model: [i18ndc("plasma_applet_org.kde.plasma.kicker", "@item:inlistbox", "Name only"),
                    i18ndc("plasma_applet_org.kde.plasma.kicker", "@item:inlistbox", "Description only"),
                    i18ndc("plasma_applet_org.kde.plasma.kicker", "@item:inlistbox", "Name (Description)"),
                    i18ndc("plasma_applet_org.kde.plasma.kicker", "@item:inlistbox", "Description (Name)")]
        }
        QQC2.CheckBox {
            id: alphaSort
            Kirigami.FormData.label: configGeneral.tr("Alle Programme:", "All Programs:")
            text: i18ndc("plasma_applet_org.kde.plasma.kicker", "@option:check", "Sort applications alphabetically")
        }
        QQC2.CheckBox {
            id: limitDepth
            text: i18ndc("plasma_applet_org.kde.plasma.kicker", "@option:check", "Flatten sub-menus to a single level")
        }
        QQC2.CheckBox {
            id: highlightNewlyInstalledApps
            text: i18ndc("plasma_applet_org.kde.plasma.kicker", "@option:check", "Highlight newly-installed applications")
        }

        Item {
            Kirigami.FormData.isSection: true
        }

        QQC2.CheckBox {
            id: useExtraRunners
            Kirigami.FormData.label: i18ndc("plasma_applet_org.kde.plasma.kicker", "@title:group prefix for checkbox group", "Search:")
            text: i18ndc("plasma_applet_org.kde.plasma.kicker", "@option:check", "Expand search to bookmarks, files and emails")
        }
    }
}
