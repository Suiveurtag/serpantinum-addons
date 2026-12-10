"""Forget a saved wifi network from the network panel.

Two places, both hold-to-confirm like the rest of the panel: a trash button that appears when hovering a saved network card,
and a "Forget" button in the bottom left corner of the panel for the connected network.
Fail-closed (an anchor must occur exactly once), idempotent (marker present -> unchanged), own MARK.
"""
MARK = 'serpantinum-addons-network-forget'


def _swap(text, old, new, label):
    if text.count(old) != 1:
        raise ValueError(f'{label} anchor changed')
    return text.replace(old, new, 1)


def _marked(text):
    return f'// BEGIN {MARK}\n' in text


def _block(indent, body):
    return f'{indent}// BEGIN {MARK}\n{body}{indent}// END {MARK}\n'


FUNCTION = _block('    ', '''    function forgetWifi(ssid) {
        if (!popupWindowRoot.wifiDevice || !popupWindowRoot.wifiDevice.networks) return;
        let nets = popupWindowRoot.wifiDevice.networks.values;
        for (let i = 0; i < nets.length; i++) {
            let net = nets[i];
            if (!net || net.name !== ssid || !net.known) continue;
            let bt = popupWindowRoot.busyTasks; delete bt[ssid]; popupWindowRoot.busyTasks = Object.assign({}, bt);
            if (popupWindowRoot.connectingId === ssid) popupWindowRoot.connectingId = "";
            if (popupWindowRoot.failedId === ssid) popupWindowRoot.failedId = "";
            net.forget();
            Sounds.playSfx("network/switch.wav");
            break;
        }
        popupWindowRoot.scheduleWifiRebuild();
    }
''')

CORNER = _block(' ' * 12, '''            FillButton {
                z: 101
                visible: popupWindowRoot.activeMode === "wifi" && popupWindowRoot.currentPower && !!popupWindowRoot.wifiConnected
                anchors.left: parent.left; anchors.bottom: parent.bottom
                anchors.leftMargin: popupWindowRoot.s(24); anchors.bottomMargin: popupWindowRoot.s(18)
                width: popupWindowRoot.s(120); height: popupWindowRoot.s(42)
                cornerRadius: ThemeBackend.borderRadius
                fillDuration: 600
                horizontalPadding: popupWindowRoot.s(12)
                buttonText: I18n.t("network.actions.forget", "Forget")
                buttonIcon: "󰆴"
                textFontSize: popupWindowRoot.s(13)
                iconFontSize: popupWindowRoot.s(16)
                accentColor: ThemeBackend.red
                baseColor: ThemeBackend.surface0
                hoverColor: ThemeBackend.surface1
                textColor: ThemeBackend.red
                onTriggered: popupWindowRoot.forgetWifi(popupWindowRoot.wifiConnected.ssid)
            }
''')


def patch_popup(text):
    if _marked(text):
        return text
    anchor = '    function connectDevice(mode, id, macOrSsid, password) {\n'
    text = _swap(text, anchor, FUNCTION + anchor, 'Popup connect function')
    anchor = '            NetworkControls {\n'
    return _swap(text, anchor, CORNER + anchor, 'Popup controls')


DISPATCH = _block(' ' * 20, '''                    if (currentCmd.indexOf("WIFI_FORGET_") === 0) {
                        window.forgetWifi(currentCmd.substring(12));
                    } else
''')

BUTTON = _block(' ' * 12, '''            readonly property bool canForget: {
                if (window.activeMode !== "wifi" || (typeof isInfoNode !== "undefined" && isInfoNode)) return false;
                if (!window.wifiDevice || !window.wifiDevice.networks) return false;
                let nets = window.wifiDevice.networks.values;
                for (let i = 0; i < nets.length; i++) {
                    if (nets[i] && nets[i].name === itemId) return nets[i].known;
                }
                return false;
            }
            FillButton {
                id: forgetBtn
                z: 6
                visible: floatCardDelegateContainer.canForget && floatCardDelegateContainer.isCardHovered && !isMyBusy
                anchors.right: parent.right; anchors.rightMargin: window.s(8); anchors.verticalCenter: parent.verticalCenter
                width: window.s(32); height: window.s(32)
                cornerRadius: ThemeBackend.borderRadius
                fillDuration: 600
                horizontalPadding: 0
                buttonText: ""
                buttonIcon: "󰆴"
                iconFontSize: window.s(16)
                accentColor: ThemeBackend.red
                baseColor: ThemeBackend.surface0
                hoverColor: ThemeBackend.surface1
                textColor: ThemeBackend.red
                onTriggered: window.forgetWifi(itemId)
            }
''')


def patch_cards(text):
    if _marked(text):
        return text
    anchor = '                    if (currentCmd.indexOf("BT_FORGET_") === 0) {\n'
    text = _swap(text, anchor, DISPATCH + anchor, 'Card command dispatch')
    # Leave room for the button so it never covers the network name.
    anchor = 'id: marqueeClip\n                            width: floatCardDelegateContainer.width - window.s(20)'
    text = _swap(text, anchor, anchor + ' - (forgetBtn.visible ? window.s(36) : 0)', 'Card marquee')
    anchor = '            Item {\n                id: cardContentOverlay\n'
    return _swap(text, anchor, BUTTON + anchor, 'Card content')


def transformations(qs):
    return {qs/'network/NetworkPopup.qml': patch_popup, qs/'network/NetworkCardLayer.qml': patch_cards}
