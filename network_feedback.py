"""Connection feedback on the network panel (wifi, ethernet and bluetooth).

A card being connected shows a shimmer sweep and a pulsing accent outline; a failed one shakes, turns red and shows the reason
(wrong password, timeout, device out of range...). Before this the card was only disabled, then flashed red.
Fail-closed (an anchor must occur exactly once), idempotent (marker present -> unchanged), own MARK.
"""
MARK = 'serpantinum-addons-network-feedback'


def _once(text, anchor, label):
    if text.count(anchor) != 1:
        raise ValueError(f'{label} anchor changed')


def _marked(text):
    return f'// BEGIN {MARK}\n' in text


def _swap(text, old, new, label):
    _once(text, old, label)
    return text.replace(old, new, 1)


REASONS = '''    // BEGIN %s
    property string failedMessage: ""
    function failReasonText(reason) {
        switch (reason) {
        case ConnectionFailReason.NoSecrets: return "Password missing or wrong";
        case ConnectionFailReason.WifiAuthTimeout: return "Authentication timed out, check the password";
        case ConnectionFailReason.WifiClientFailed: return "Could not join the network";
        case ConnectionFailReason.WifiClientDisconnected: return "Disconnected by the access point";
        case ConnectionFailReason.WifiNetworkLost: return "Network out of range";
        default: return "Connection failed";
        }
    }
    // END %s
''' % (MARK, MARK)

TIMEOUT_OLD = 'Timer { id: busyTimeout; interval: 15000; onTriggered: { popupWindowRoot.busyTasks = ({}); popupWindowRoot.disconnectingDevices = ({}); popupWindowRoot.connectingId = ""; } }\n'
TIMEOUT_NEW = '''Timer { id: busyTimeout; interval: 15000; onTriggered: {
        if (popupWindowRoot.connectingId !== "") {
            popupWindowRoot.failedId = popupWindowRoot.connectingId;
            popupWindowRoot.failedMessage = popupWindowRoot.activeMode === "bt" ? "Device did not answer, is it on and in range?" : "Timed out, no answer from the network";
            failClearTimer.restart();
            Sounds.playSfx("network/error.wav");
        }
        popupWindowRoot.busyTasks = ({}); popupWindowRoot.disconnectingDevices = ({}); popupWindowRoot.connectingId = "";
    } }
'''


def patch_popup(text):
    if _marked(text):
        return text
    text = _swap(text, '    property string failedId: ""\n', '    property string failedId: ""\n' + REASONS, 'Popup failedId')
    text = _swap(text, '                        popupWindowRoot.failedId = network.name || "";\n',
                 '                        popupWindowRoot.failedId = network.name || "";\n                        popupWindowRoot.failedMessage = popupWindowRoot.failReasonText(reason);\n', 'Popup wifi failure')
    text = _swap(text, '                popupWindowRoot.failedId = targetId;\n',
                 '                popupWindowRoot.failedId = targetId;\n                popupWindowRoot.failedMessage = "Device did not answer, is it on and in range?";\n', 'Popup bluetooth timer')
    text = _swap(text, '                    popupWindowRoot.failedId = id || "";\n',
                 '                    popupWindowRoot.failedId = id || "";\n                    popupWindowRoot.failedMessage = "Device not found, is it in range?";\n', 'Popup bluetooth missing device')
    text = _swap(text, '        popupWindowRoot.failedId = "";\n        let bt = popupWindowRoot.busyTasks;\n',
                 '        popupWindowRoot.failedId = "";\n        popupWindowRoot.failedMessage = "";\n        let bt = popupWindowRoot.busyTasks;\n', 'Popup connect reset')
    text = _swap(text, TIMEOUT_OLD, TIMEOUT_NEW, 'Popup busy timeout')
    text = _swap(text, 'Timer { id: failClearTimer; interval: 4000;', 'Timer { id: failClearTimer; interval: 6000;', 'Popup fail timer')
    return text


INDICATORS = '''                // BEGIN %s
                Item {
                    id: feedbackShimmer
                    anchors.fill: parent; anchors.margins: window.s(1)
                    z: 4; clip: true; visible: isMyBusy; opacity: 0.9
                    Rectangle {
                        id: shimmerBar
                        width: parent.width * 0.45; height: parent.height
                        gradient: Gradient {
                            orientation: Gradient.Horizontal
                            GradientStop { position: 0.0; color: "transparent" }
                            GradientStop { position: 0.5; color: Qt.alpha(window.activeColor, 0.35) }
                            GradientStop { position: 1.0; color: "transparent" }
                        }
                        SequentialAnimation on x {
                            loops: Animation.Infinite
                            running: window.visible && isMyBusy
                            NumberAnimation { from: -shimmerBar.width; to: feedbackShimmer.width; duration: 1100; easing.type: Easing.InOutSine }
                            PauseAnimation { duration: 150 }
                        }
                    }
                }
                Rectangle {
                    z: 4; anchors.fill: parent
                    radius: ThemeBackend.borderRadius; color: "transparent"
                    border.width: window.s(1.5)
                    border.color: isFailed ? ThemeBackend.red : window.activeColor
                    opacity: isFailed ? 1.0 : (isMyBusy ? pulse : 0.0)
                    property real pulse: 0.35
                    SequentialAnimation on pulse {
                        loops: Animation.Infinite
                        running: window.visible && isMyBusy
                        NumberAnimation { from: 0.25; to: 0.9; duration: 600; easing.type: Easing.InOutSine }
                        NumberAnimation { from: 0.9; to: 0.25; duration: 600; easing.type: Easing.InOutSine }
                    }
                    Behavior on opacity { enabled: window.visible; NumberAnimation { duration: 200 } }
                }
                Text {
                    z: 5; visible: isFailed && !isMyBusy
                    anchors.right: parent.right; anchors.rightMargin: window.s(10); anchors.verticalCenter: parent.verticalCenter
                    text: "\\uf06a"
                    font.family: ThemeBackend.iconFont; font.pixelSize: window.s(16)
                    color: ThemeBackend.red
                }
                transform: Translate { id: shakeShift }
                onVisibleChanged: if (!visible) shakeShift.x = 0
                Connections {
                    target: floatCardDelegateContainer
                    function onIsFailedChanged() { if (floatCardDelegateContainer.isFailed) shake.restart(); }
                }
                SequentialAnimation {
                    id: shake
                    NumberAnimation { target: shakeShift; property: "x"; to: -window.s(5); duration: 50 }
                    NumberAnimation { target: shakeShift; property: "x"; to: window.s(5); duration: 80 }
                    NumberAnimation { target: shakeShift; property: "x"; to: -window.s(3); duration: 70 }
                    NumberAnimation { target: shakeShift; property: "x"; to: window.s(2); duration: 60 }
                    NumberAnimation { target: shakeShift; property: "x"; to: 0; duration: 50 }
                }
                // END %s
''' % (MARK, MARK)


def patch_cards(text):
    if _marked(text):
        return text
    text = _swap(text, '            property string myButtonText: {\n', '            property string baseButtonText: {\n', 'Card label')
    text = _swap(text, '            property string myButtonIcon: typeof icon !== "undefined" ? icon : ""\n',
                 f'''            // BEGIN {MARK}
            readonly property string feedbackText: isFailed && !isMyBusy ? (window.failedMessage || "Connection failed") : ""
            readonly property bool hasFeedback: isMyBusy || isFailed
            property string myButtonText: feedbackText !== "" ? feedbackText : baseButtonText
            // END {MARK}
            property string myButtonIcon: typeof icon !== "undefined" ? icon : ""\n''', 'Card icon')
    text = _swap(text, 'width: floatCardDelegateContainer.width - window.s(20) - (overlayIcon.visible ? overlayIcon.implicitWidth + window.s(6) : 0)',
                 'width: floatCardDelegateContainer.width - window.s(20) - (overlayIcon.visible ? overlayIcon.implicitWidth + window.s(6) : 0) - (hasFeedback ? window.s(30) : 0)', 'Card marquee')
    return _swap(text, '                Item {\n                    id: filledClipItem\n', INDICATORS + '                Item {\n                    id: filledClipItem\n', 'Card overlay')


def transformations(qs):
    return {qs/'network/NetworkPopup.qml': patch_popup, qs/'network/NetworkCardLayer.qml': patch_cards}
