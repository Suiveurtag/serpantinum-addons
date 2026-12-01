import QtQuick
import QtQuick.Layouts
import QtQuick.Effects
import Quickshell
import Quickshell.Wayland
import "../"
import "../reusables"
import "."

// Serpantinum's "What's new" card for the addons. Its size follows the release kind:
// overhaul (X.0.0) > major (X.Y.0) > minor (X.Y.Z) > fix (X.Y.Z-N).
ShellOverlayWindow {
    id: popup

    WlrLayershell.namespace: "serpantinum-addons-whatsnew"
    overlayOpen: true
    escapeEnabled: false
    dismissOnOutsideClick: false
    focusTarget: card

    // Kept locally: the singleton drops its data as soon as the card is dismissed.
    property var release: ({ current: "", previous: "", kind: "minor", title: "", theme: "", groups: [] })
    readonly property bool hasPrevious: release.previous !== ""
    readonly property bool christmas: release.theme === "christmas"
    readonly property bool big: release.kind === "overhaul" || release.kind === "major"
    readonly property bool compact: release.kind === "fix"
    readonly property color accent: compact ? ThemeBackend.blue : ThemeBackend.peach

    function defaultTitle() {
        switch (release.kind) {
        case "overhaul": return "A whole new version";
        case "major": return "Major update";
        case "fix": return "Compatibility fix";
        default: return "What's new";
        }
    }

    property real reveal: 0.0
    property bool closing: false

    property real oldReveal: 0.0
    property real arrowReveal: 0.0
    property real newReveal: 0.0

    function close() {
        if (popup.closing) return;
        popup.closing = true;
        introAnim.stop();
        revealAnim.to = 0.0;
        revealAnim.restart();
    }

    NumberAnimation {
        id: revealAnim
        target: popup
        property: "reveal"
        to: 1.0
        duration: 320
        easing.type: Easing.OutCubic
        onFinished: {
            if (popup.closing) AddonsWhatsNew.dismiss();
        }
    }

    SequentialAnimation {
        id: introAnim
        PauseAnimation { duration: 200 }
        NumberAnimation { target: popup; property: "oldReveal"; to: 1.0; duration: popup.hasPrevious ? 260 : 0; easing.type: Easing.OutCubic }
        NumberAnimation { target: popup; property: "arrowReveal"; to: 1.0; duration: popup.hasPrevious ? 320 : 0; easing.type: Easing.OutCubic }
        NumberAnimation { target: popup; property: "newReveal"; to: 1.0; duration: 360; easing.type: Easing.OutBack }
    }

    Component.onCompleted: {
        if (AddonsWhatsNew.release) popup.release = AddonsWhatsNew.release;
        popup.screen = Compositor.focusedScreen();
        revealAnim.start();
        introAnim.start();
    }

    Rectangle {
        anchors.fill: parent
        color: "black"
        opacity: 0.55 * popup.reveal
    }

    MouseArea {
        anchors.fill: parent
        hoverEnabled: true
        acceptedButtons: Qt.AllButtons
        onWheel: (wheel) => wheel.accepted = true
    }

    Rectangle {
        id: card
        anchors.centerIn: parent
        width: popup.s(popup.compact ? 520 : 680)
        height: hero.y + hero.height + cardLayout.implicitHeight + popup.s(22) + popup.s(28)
        color: ThemeBackend.base
        radius: ThemeBackend.clampedBorderRadius
        opacity: popup.reveal
        scale: 0.94 + 0.06 * popup.reveal

        layer.enabled: true
        layer.effect: MultiEffect {
            shadowEnabled: true
            shadowColor: Qt.rgba(0, 0, 0, 0.4)
            shadowVerticalOffset: popup.s(4)
            shadowBlur: 0.5
        }

        Item {
            id: hero
            anchors.top: parent.top
            anchors.left: parent.left
            anchors.right: parent.right
            height: heroColumn.implicitHeight + popup.s(popup.compact ? 18 : 24) * 2 + popup.s(popup.christmas ? 16 : 0)

            Rectangle {
                id: heroMask
                anchors.fill: parent
                topLeftRadius: card.radius
                topRightRadius: card.radius
                visible: false
                layer.enabled: true
            }

            Item {
                anchors.fill: parent
                layer.enabled: true
                layer.effect: MultiEffect {
                    maskEnabled: true
                    maskSource: heroMask
                    maskThresholdMin: 0.5
                    maskSpreadAtMin: 1.0
                }

                Rectangle {
                    anchors.fill: parent
                    color: Qt.alpha(popup.accent, 0.16)
                }

                Snake {
                    anchors.fill: parent
                    visible: !popup.compact
                    running: visible
                    unit: popup.s(55) / 100
                    speed: 0.25
                    segments: 32
                    color: popup.accent
                    opacity: 0.22 * popup.reveal
                }

                Loader {
                    anchors.fill: parent
                    active: popup.big
                    opacity: popup.newReveal
                    Component.onCompleted: setSource(Qt.resolvedUrl("../notifications/styles/MaterialDecor.qml"), { card: decorCard })
                }
            }

            HoverHandler {
                id: heroHover
            }

            QtObject {
                id: decorCard
                property color accentColor: popup.accent
                property real contentTopPad: 0
                property bool showIcon: false
                property bool decorActive: true
                property bool isHovered: heroHover.hovered
                function s(v) { return popup.s(v * 1.8); }
            }

            ColumnLayout {
                id: heroColumn
                anchors.left: parent.left
                anchors.right: parent.right
                anchors.top: parent.top
                anchors.margins: popup.s(popup.compact ? 18 : 24)
                anchors.topMargin: popup.s(popup.christmas ? 40 : popup.compact ? 18 : 24)
                spacing: 0

                RowLayout {
                    Layout.fillWidth: true
                    layoutDirection: I18n.layoutDirection

                    Item {
                        Layout.preferredWidth: popup.s(popup.compact ? 40 : 52)
                        Layout.preferredHeight: popup.s(popup.compact ? 40 : 52)
                        scale: popup.newReveal

                        ShaderEffect {
                            anchors.centerIn: parent
                            width: parent.width / 0.72
                            height: width
                            property vector2d itemSize: Qt.vector2d(width, height)
                            property color accentColor: popup.accent
                            property vector4d cfg1: Qt.vector4d(10, 0.055, 1, 1)
                            property vector4d cfg2: Qt.vector4d(10, 0.055, 1, 1)
                            property vector4d params: Qt.vector4d(0, 0, 0, 0)
                            fragmentShader: "file://" + Caching.serpantinumDir + "/assets/shaders/ui/loader_blob.frag.qsb"
                        }

                        Text {
                            anchors.centerIn: parent
                            text: popup.christmas ? "󰐅" : popup.compact ? "󰁨" : "󰏗"
                            color: ThemeBackend.crust
                            font.family: ThemeBackend.iconFont
                            font.pixelSize: popup.s(popup.compact ? 18 : 22)
                        }
                    }

                    ColumnLayout {
                        Layout.fillWidth: true
                        Layout.leftMargin: popup.s(6)
                        Layout.rightMargin: popup.s(6)
                        spacing: popup.s(1)
                        opacity: popup.oldReveal

                        Text {
                            Layout.fillWidth: true
                            text: popup.release.title || popup.defaultTitle()
                            color: ThemeBackend.text
                            font.family: ThemeBackend.fontFamily
                            font.pixelSize: popup.s(popup.compact ? 20 : 26)
                            font.bold: true
                            elide: Text.ElideRight
                        }

                        Text {
                            Layout.fillWidth: true
                            text: "Serpantinum Addons"
                            color: popup.accent
                            font.family: ThemeBackend.fontFamily
                            font.pixelSize: popup.s(13)
                            font.bold: true
                        }
                    }
                }

                Text {
                    Layout.fillWidth: true
                    Layout.topMargin: popup.s(popup.compact ? 10 : 18)
                    text: "v" + popup.release.current
                    color: ThemeBackend.text
                    font.family: ThemeBackend.fontFamily
                    font.pixelSize: popup.s(popup.release.kind === "overhaul" ? 58 : popup.big ? 44 : popup.compact ? 24 : 34)
                    font.weight: Font.DemiBold
                    horizontalAlignment: I18n.textAlignment
                    opacity: Math.min(1, popup.newReveal)
                    transform: Translate {
                        y: popup.s(10) * (1 - Math.min(1, popup.newReveal))
                    }
                }

                Text {
                    Layout.fillWidth: true
                    visible: popup.hasPrevious
                    text: "v" + popup.release.previous
                    color: ThemeBackend.subtext0
                    font.family: ThemeBackend.fontFamily
                    font.pixelSize: popup.s(14)
                    font.strikeout: true
                    horizontalAlignment: I18n.textAlignment
                    opacity: 0.35 * popup.arrowReveal
                }
            }
        }

        Loader {
            anchors.fill: parent
            source: popup.christmas ? "ChristmasDecor.qml" : ""
        }

        ColumnLayout {
            id: cardLayout
            anchors.top: hero.bottom
            anchors.left: parent.left
            anchors.right: parent.right
            anchors.margins: popup.s(28)
            anchors.topMargin: popup.s(22)
            spacing: popup.s(18)

            // One block per addon: its name, then its notes. Scrolls when the screen is too short.
            Flickable {
                Layout.fillWidth: true
                Layout.preferredHeight: Math.min(notesColumn.implicitHeight, Math.max(popup.s(120), popup.height - hero.height - popup.s(170)))
                contentHeight: notesColumn.implicitHeight
                boundsBehavior: Flickable.StopAtBounds
                clip: true

                Column {
                    id: notesColumn
                    width: parent.width
                    spacing: popup.s(16)

                    Repeater {
                        model: popup.release.groups

                        delegate: Column {
                            id: group
                            required property var modelData
                            width: notesColumn.width
                            spacing: popup.s(8)

                            Rectangle {
                                anchors.right: I18n.rtl ? parent.right : undefined
                                width: addonName.implicitWidth + popup.s(18)
                                height: addonName.implicitHeight + popup.s(6)
                                radius: Math.min(height / 2, ThemeBackend.clampedBorderRadius)
                                color: Qt.alpha(popup.accent, 0.16)

                                Text {
                                    id: addonName
                                    anchors.centerIn: parent
                                    text: group.modelData.addon
                                    color: popup.accent
                                    font.family: ThemeBackend.fontFamily
                                    font.pixelSize: popup.s(12)
                                    font.bold: true
                                }
                            }

                            Repeater {
                                model: group.modelData.notes

                                delegate: Row {
                                    required property string modelData
                                    width: group.width
                                    spacing: popup.s(10)
                                    layoutDirection: I18n.rtl ? Qt.RightToLeft : Qt.LeftToRight

                                    Rectangle {
                                        y: popup.s(7)
                                        width: popup.s(6)
                                        height: popup.s(6)
                                        radius: width / 2
                                        color: popup.accent
                                    }

                                    Text {
                                        width: parent.width - popup.s(16)
                                        text: modelData
                                        textFormat: Text.PlainText
                                        color: ThemeBackend.text
                                        font.family: ThemeBackend.fontFamily
                                        font.pixelSize: popup.s(14)
                                        wrapMode: Text.WordWrap
                                        horizontalAlignment: I18n.rtl ? Text.AlignRight : Text.AlignLeft
                                    }
                                }
                            }
                        }
                    }
                }
            }

            RowLayout {
                Layout.fillWidth: true
                layoutDirection: I18n.layoutDirection
                spacing: popup.s(10)

                Item { Layout.fillWidth: true }

                ClickButton {
                    visible: popup.christmas
                    implicitHeight: popup.s(30)
                    horizontalPadding: popup.s(18)
                    cornerRadius: ThemeBackend.clampedBorderRadius
                    buttonText: I18n.t("whatsnew.banner", "Christmas banner")
                    buttonIcon: "󰐅"
                    iconFontSize: popup.s(13)
                    textFontSize: popup.s(12)
                    accentColor: ThemeBackend.red
                    textColor: ThemeBackend.crust
                    enabled: !popup.closing
                    // Opens Addons → Banners. Closing arms the one-time highlight (AddonsWhatsNew.dismiss).
                    onClicked: {
                        Quickshell.execDetached(["bash", Caching.serpantinumDir + "/scripts/settings.sh", "open", "addons", "addons_banners"]);
                        popup.close();
                    }
                }

                // First install only: the card explains the addons, then opens their options.
                ClickButton {
                    visible: popup.release.welcome === true
                    implicitHeight: popup.s(30)
                    horizontalPadding: popup.s(18)
                    cornerRadius: ThemeBackend.clampedBorderRadius
                    buttonText: I18n.t("whatsnew.options", "Open addon options")
                    buttonIcon: "󰒓"
                    iconFontSize: popup.s(13)
                    textFontSize: popup.s(12)
                    accentColor: popup.accent
                    textColor: ThemeBackend.crust
                    enabled: !popup.closing
                    onClicked: {
                        Quickshell.execDetached(["bash", Caching.serpantinumDir + "/scripts/settings.sh", "open", "addons"]);
                        popup.close();
                    }
                }

                ClickButton {
                    implicitHeight: popup.s(30)
                    horizontalPadding: popup.s(18)
                    cornerRadius: ThemeBackend.clampedBorderRadius
                    buttonText: I18n.t("whatsnew.exit", "Exit")
                    textFontSize: popup.s(12)
                    accentColor: popup.accent
                    textColor: ThemeBackend.crust
                    enabled: !popup.closing
                    onClicked: popup.close()
                }
            }
        }
    }
}
