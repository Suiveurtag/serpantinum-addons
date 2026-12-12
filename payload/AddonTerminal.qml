import QtQuick
import QtQuick.Layouts
import QtQuick.Effects
import Quickshell
import Quickshell.Io
import "../../"
import "../../reusables"
import "../../reusables/guide"

SettingsBlob {
    id: terminal
    required property var tab
    readonly property var rootObj: tab.rootObj
    property string mode: "off"
    readonly property bool active: mode !== "off"
    readonly property bool clearMode: active ? mode === "clear" : Config.getSetting("addonsV2TerminalClear", false)
    property bool failed: false

    Process {
        id: helper
        function apply(action) {
            command = ["python3", Qt.resolvedUrl("terminal.py").toString().replace(/^file:\/\//, ""), action]
            running = true
        }
        stdout: SplitParser {
            onRead: data => {
                terminal.mode = data.trim()
                if (terminal.active && Config.getSetting("addonsV2TerminalClear", false) !== terminal.clearMode)
                    Config.setSetting("addonsV2TerminalClear", terminal.clearMode)
            }
        }
        onExited: (code, status) => terminal.failed = code !== 0
        Component.onCompleted: apply("status")
    }

    SettingsRow {
        rootObj: terminal.rootObj
        settingId: "addons_terminal_transparency"
        title: "Transparent terminal"
        icon: "󰆍"
        description: terminal.failed ? "Could not update kitty.conf." : "Choose Kitty’s background opacity. Lower values show more of the wallpaper."
        searchKeywords: "kitty terminal transparency transparent opacité transparence"
        titleBadge: Component {
            Rectangle {
                id: addonBadge
                implicitWidth: addonBadgeText.implicitWidth + rootObj.s(12)
                implicitHeight: rootObj.s(18)
                radius: ThemeBackend.borderRadius
                color: Qt.alpha(ThemeBackend.mauve, 0.15)
                border.color: Qt.alpha(ThemeBackend.mauve, 0.4)
                border.width: 1
                clip: true
                layer.enabled: true
                layer.effect: MultiEffect { maskEnabled: true; maskSource: addonBadgeMask }

                Rectangle {
                    id: addonBadgeMask
                    anchors.fill: parent
                    radius: addonBadge.radius
                    color: "black"
                    visible: false
                    layer.enabled: true
                }

                Text {
                    id: addonBadgeText
                    anchors.centerIn: parent
                    text: "Addon"
                    font.family: ThemeBackend.fontFamily
                    font.pixelSize: rootObj.s(10)
                    font.bold: true
                    color: ThemeBackend.mauve
                }

                MouseArea {
                    anchors.fill: parent
                    hoverEnabled: true
                    acceptedButtons: Qt.NoButton
                    onEntered: badgeShimmerAnimation.restart()
                }

                Rectangle {
                    id: badgeShimmer
                    x: -width
                    y: -height / 4
                    width: parent.width * 0.45
                    height: parent.height * 1.5
                    rotation: 18
                    gradient: Gradient {
                        orientation: Gradient.Horizontal
                        GradientStop { position: 0.0; color: "transparent" }
                        GradientStop { position: 0.5; color: Qt.alpha(ThemeBackend.text, 0.45) }
                        GradientStop { position: 1.0; color: "transparent" }
                    }
                    NumberAnimation on x {
                        id: badgeShimmerAnimation
                        from: -badgeShimmer.width
                        to: badgeShimmer.parent.width + badgeShimmer.width
                        duration: 450
                        running: false
                    }
                }
            }
        }
        Switch {
            Layout.alignment: Qt.AlignRight | Qt.AlignVCenter
            implicitWidth: terminal.rootObj.s(210)
            implicitHeight: terminal.rootObj.s(32)
            cornerRadius: ThemeBackend.borderRadius
            fontPixelSize: terminal.rootObj.s(11)
            enabled: terminal.active && !helper.running
            options: ["Default · 82%", "Clear · 65%"]
            currentIndex: terminal.clearMode ? 1 : 0
            accentColor: ThemeBackend.mauve
            baseColor: ThemeBackend.surface1
            textColor: ThemeBackend.text
            activeTextColor: ThemeBackend.crust
            onValueChanged: index => helper.apply(index === 1 ? "clear" : "on")
        }
        Toggle {
            Layout.alignment: Qt.AlignRight | Qt.AlignVCenter
            checked: terminal.active
            enabled: !helper.running
            accentColor: ThemeBackend.mauve
            baseColor: ThemeBackend.surface1
            handleColor: ThemeBackend.crust
            handleOffColor: ThemeBackend.text
            onToggled: value => helper.apply(value ? (terminal.clearMode ? "clear" : "on") : "off")
        }
    }
}
