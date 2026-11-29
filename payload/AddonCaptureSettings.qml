import QtQuick
import QtQuick.Controls.Basic as Controls
import "../"

Item {
    id: root

    required property Item anchorToolbar
    required property Rectangle anchorShutter
    required property bool active
    required property real unit
    required property bool recording
    property bool opened: false

    readonly property bool morphing: active && (opened || progress > 0)
    property real progress: active && opened ? 1 : 0
    readonly property real panelX: Math.max(s(10), Math.min(width - panel.width - s(10), shutterX - panel.width / 2))
    readonly property bool fitsAbove: anchorToolbar.y >= panel.height + s(18)
    readonly property real panelY: fitsAbove ? anchorToolbar.y - panel.height - s(9) : anchorToolbar.y + anchorToolbar.height + s(9)

    readonly property point shutterCenter: {
        // mapToItem does not track movements of ancestors.
        const localCenter = anchorShutter.mapToItem(anchorToolbar, anchorShutter.width / 2, anchorShutter.height / 2);
        return Qt.point(anchorToolbar.x + localCenter.x, anchorToolbar.y + localCenter.y);
    }
    readonly property real shutterX: shutterCenter.x
    readonly property real shutterY: shutterCenter.y
    readonly property real details: Math.max(0, (progress - 0.83) / 0.17)

    readonly property bool french: I18n.currentLang === "fr"
    readonly property bool reducedMotion: !!Config.getSetting("general", {}).performance
    readonly property color accent: recording ? ThemeBackend.red : ThemeBackend.mauve
    readonly property string photo: Config.getSetting("addonsV2CapturePhoto", "default")
    readonly property string video: Config.getSetting("addonsV2CaptureVideo", "default")
    readonly property string fps: Config.getSetting("addonsV2CaptureFps", "default")

    function s(value) { return Math.round(value * unit); }
    function tr(en, fr) { return french ? fr : en; }
    function blend(from, to, t) { return from + (to - from) * t; }

    Behavior on progress {
        enabled: root.active && !root.reducedMotion
        NumberAnimation {
            duration: root.opened ? 250 : 180
            easing.type: Easing.OutCubic
        }
    }

    onOpenedChanged: {
        if (opened) Qt.callLater(() => { if (root.opened) formatRow.focusSelection(); });
        else if (panel.activeFocus) panel.focus = false;
    }
    onRecordingChanged: opened = false

    MouseArea {
        anchors.fill: parent
        enabled: root.morphing
        acceptedButtons: Qt.LeftButton | Qt.RightButton
        onClicked: mouse => {
            const dx = mouse.x - root.shutterX;
            const dy = mouse.y - root.shutterY;
            const onShutter = Math.hypot(dx, dy) <= root.s(28);
            root.opened = !root.opened && mouse.button === Qt.RightButton && onShutter;
        }
    }

    Rectangle {
        width: root.s(10)
        height: width
        x: root.panelX + Math.max(root.s(14), Math.min(panel.width - root.s(24), root.shutterX - root.panelX - width / 2))
        y: root.fitsAbove ? root.panelY + panel.height - height / 2 : root.panelY - height / 2
        visible: root.morphing && root.details > 0
        opacity: root.details
        rotation: 45
        radius: root.s(2)
        color: ThemeBackend.base
        border.color: ThemeBackend.surface1
    }

    Rectangle {
        id: surface

        readonly property real spread: Math.pow(root.progress, 1.5)
        readonly property real tint: Math.max(0, (root.progress - 0.22) / 0.78)

        visible: root.morphing
        clip: true
        width: root.blend(root.anchorShutter.width, panel.width, spread)
        height: root.blend(root.anchorShutter.height, panel.height, spread)
        x: root.blend(root.shutterX, root.panelX + panel.width / 2, root.progress) - width / 2
        y: root.blend(root.shutterY, root.panelY + panel.height / 2, root.progress) - height / 2
        radius: root.blend(root.anchorShutter.radius, ThemeBackend.borderRadius, spread)
        color: Qt.tint(root.anchorShutter.color, Qt.alpha(ThemeBackend.base, tint))
        border.color: Qt.alpha(ThemeBackend.surface1, root.details)
        border.width: root.details > 0 ? 1 : 0

        MouseArea {
            anchors.fill: parent
            enabled: root.opened && root.details > 0.5
            acceptedButtons: Qt.LeftButton | Qt.RightButton
        }

        FocusScope {
            id: panel

            width: Math.min(root.s(344), root.width - root.s(20))
            height: panelContent.implicitHeight + 2 * root.s(15)
            x: root.panelX - surface.x
            y: root.panelY - surface.y
            opacity: root.details
            enabled: root.opened

            Column {
                id: panelContent
                anchors.fill: parent
                anchors.margins: root.s(15)
                spacing: root.s(9)

                Text {
                    text: root.recording ? root.tr("Recording settings", "Réglages vidéo") : root.tr("Screenshot settings", "Réglages de capture")
                    color: ThemeBackend.text
                    font.family: ThemeBackend.fontFamily
                    font.pixelSize: root.s(16)
                    font.weight: Font.DemiBold
                }

                ChoiceRow {
                    id: formatRow
                    width: parent.width
                    label: root.recording ? root.tr("Quality", "Qualité") : "Format"
                    labels: root.recording
                        ? [root.tr("Compact", "Léger"), "Auto", "Ultra", root.tr("Lossless", "Sans perte")]
                        : ["PNG", root.tr("Compact PNG", "PNG compact"), "JPEG"]
                    keys: root.recording ? ["compact", "default", "ultra", "lossless"] : ["default", "compact", "jpeg"]
                    value: root.recording ? root.video : root.photo
                    onPicked: key => Config.setSetting(root.recording ? "addonsV2CaptureVideo" : "addonsV2CapturePhoto", key)
                }

                Text {
                    width: parent.width
                    color: ThemeBackend.subtext1
                    font.family: ThemeBackend.fontFamily
                    font.pixelSize: root.s(11)
                    wrapMode: Text.WordWrap
                    text: {
                        if (root.recording) {
                            if (root.video === "lossless")
                                return root.tr("MKV · WF-Recorder · Large files", "MKV · WF-Recorder · Fichiers volumineux");
                            if (root.video === "compact")
                                return root.tr("MP4 · Smaller files", "MP4 · Fichiers plus légers");
                            if (root.video === "ultra")
                                return root.tr("MP4 · More detail", "MP4 · Plus de détails");
                            return root.tr("MP4 · Recorder defaults", "MP4 · Qualité native du moteur");
                        }
                        if (root.photo === "jpeg")
                            return root.tr("JPEG · Quality 90 · Lossy", "JPEG · Qualité 90 · Avec perte");
                        if (root.photo === "compact")
                            return root.tr("PNG · Same pixels, smaller file", "PNG · Mêmes pixels, fichier plus léger");
                        return root.tr("PNG · Lossless", "PNG · Sans perte");
                    }
                }

                ChoiceRow {
                    width: parent.width
                    visible: root.recording
                    label: root.tr("Frame rate", "Images par seconde")
                    labels: ["Auto", "15", "30", "60"]
                    keys: ["default", "15", "30", "60"]
                    value: root.fps
                    onPicked: key => Config.setSetting("addonsV2CaptureFps", key)
                }
            }
        }
    }

    component ChoiceRow: Column {
        id: choice

        required property string label
        required property var labels
        required property var keys
        required property string value
        readonly property int selectedIndex: Math.max(0, keys.indexOf(value) < 0 ? keys.indexOf("default") : keys.indexOf(value))
        signal picked(string key)

        function focusSelection() {
            const button = buttons.itemAt(selectedIndex);
            if (button) button.forceActiveFocus(Qt.OtherFocusReason);
        }

        spacing: root.s(5)
        Text {
            text: choice.label
            color: ThemeBackend.subtext1
            font.family: ThemeBackend.fontFamily
            font.pixelSize: root.s(11)
        }

        Rectangle {
            width: parent.width
            height: root.s(37)
            radius: Math.min(ThemeBackend.borderRadius, height / 2)
            color: ThemeBackend.surface0

            readonly property real inset: root.s(3)
            readonly property real segment: (width - 2 * inset) / choice.keys.length

            Rectangle {
                x: parent.inset + choice.selectedIndex * parent.segment
                y: parent.inset
                width: parent.segment
                height: parent.height - 2 * parent.inset
                radius: Math.max(0, parent.radius - parent.inset)
                color: root.accent
                Behavior on x {
                    enabled: !root.reducedMotion && root.opened
                    NumberAnimation { duration: 200; easing.type: Easing.OutQuint }
                }
            }

            Row {
                x: parent.inset
                y: parent.inset
                height: parent.height - 2 * parent.inset
                Repeater {
                    id: buttons
                    model: choice.labels

                    Controls.Button {
                        id: option

                        required property int index
                        required property string modelData
                        readonly property bool selected: index === choice.selectedIndex

                        width: choice.width > 0 ? (choice.width - 2 * root.s(3)) / choice.keys.length : 0
                        height: parent.height
                        text: modelData
                        hoverEnabled: true
                        padding: root.s(4)
                        Accessible.name: choice.label + " · " + modelData
                        Accessible.checkable: true
                        Accessible.checked: selected
                        onClicked: choice.picked(choice.keys[index])

                        background: Rectangle {
                            radius: root.s(7)
                            color: option.hovered && !option.selected ? ThemeBackend.surface1 : "transparent"
                            border.width: option.visualFocus ? 1 : 0
                            border.color: option.selected ? ThemeBackend.crust : root.accent
                        }

                        contentItem: Text {
                            text: option.text
                            horizontalAlignment: Text.AlignHCenter
                            verticalAlignment: Text.AlignVCenter
                            elide: Text.ElideRight
                            color: option.selected ? ThemeBackend.crust : ThemeBackend.text
                            font.family: ThemeBackend.fontFamily
                            font.pixelSize: root.s(12)
                            font.weight: option.selected ? Font.DemiBold : Font.Medium
                            scale: option.down && !root.reducedMotion ? 0.94 : 1
                            Behavior on scale { NumberAnimation { duration: 130; easing.type: Easing.OutCubic } }
                        }
                    }
                }
            }
        }
    }
}
