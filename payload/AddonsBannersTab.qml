import QtQuick
import QtQuick.Layouts
import Quickshell
import Quickshell.Io
import "../"
import "../reusables"
import "../reusables/guide"

Item {
    id: root
    required property var rootObj
    required property int tabIndex
    property int subTabIndex: 2
    anchors.fill: parent
    visible: rootObj.currentTab === tabIndex && rootObj.currentSubTab === subTabIndex
    opacity: visible ? 1 : 0
    property real slideY: visible ? 0 : rootObj.s(10)
    Behavior on slideY { NumberAnimation { duration: 250; easing.type: Easing.OutQuart } }
    transform: Translate { y: root.slideY }
    Behavior on opacity { NumberAnimation { duration: 250 } }
    // The Christmas update's one-time highlight plays the first time this tab is shown.
    Component.onCompleted: if (visible) AddonsWhatsNew.playBannerHighlight()
    onVisibleChanged: if (visible) AddonsWhatsNew.playBannerHighlight()
    // Section divider: a small tracked label with a hairline running to the edge.
    component BannerDivider: RowLayout {
        id: divider
        required property string label
        Layout.fillWidth: true
        Layout.topMargin: root.rootObj.s(20)
        Layout.bottomMargin: root.rootObj.s(6)
        spacing: root.rootObj.s(14)
        Rectangle {
            Layout.fillWidth: true; Layout.preferredHeight: root.rootObj.s(2); Layout.alignment: Qt.AlignVCenter
            radius: height / 2
            color: ThemeBackend.mauve; opacity: 0.55
        }
        Text {
            text: divider.label
            color: ThemeBackend.text
            font.family: ThemeBackend.fontFamily; font.pixelSize: root.rootObj.s(14); font.weight: Font.DemiBold; font.italic: true
            font.letterSpacing: root.rootObj.s(4)
            Layout.alignment: Qt.AlignVCenter
        }
        Rectangle {
            Layout.fillWidth: true; Layout.preferredHeight: root.rootObj.s(2); Layout.alignment: Qt.AlignVCenter
            radius: height / 2
            color: ThemeBackend.mauve; opacity: 0.55
        }
    }
    // A banner, built off the critical path. While the tab is on screen the cards are incubated a slice per frame,
    // top first (the engine runs incubators in order), so Settings opens at once and each card fades in when ready.
    // Out of sight, when Settings search loads the tab to index it, they are built at once as before.
    component BannerSlot: Loader {
        id: slot
        property string fresh: ""
        Layout.fillWidth: true
        Layout.bottomMargin: item ? root.rootObj.s(6) : 0
        asynchronous: root.visible
        opacity: status === Loader.Ready ? 1 : 0
        Behavior on opacity { NumberAnimation { duration: 220; easing.type: Easing.OutCubic } }
        // One-time highlight of a banner not seen yet (AddonsWhatsNew.bannerIsNew), over the card.
        AddonButtonEffect {
            anchors.fill: parent; z: 1
            visible: slot.fresh !== ""
            cornerRadius: ThemeBackend.borderRadius; active: slot.fresh !== "" && AddonsWhatsNew.bannerIsNew(slot.fresh)
        }
    }
    Flickable {
        id: addonsViewport
        anchors.fill: parent; anchors.margins: rootObj.s(24); contentWidth: width; contentHeight: settings.implicitHeight; clip: true
        ColumnLayout {
            id: settings; width: parent.width; spacing: rootObj.s(8)
            BannerDivider { label: "ACTIVE" }
            // BEGIN serpantinum-christmas-v2 option
            BannerSlot { sourceComponent: Component { ChristmasSettings { rootObj: root.rootObj } } }
            // END serpantinum-christmas-v2 option
            BannerSlot { sourceComponent: Component { SnowHushCard { rootObj: root.rootObj } } }
            // BEGIN serpantinum-clawd-v2 option
            BannerSlot { id: clawdSlot; fresh: "clawd"; sourceComponent: Component { ClawdSettings { rootObj: root.rootObj; viewport: addonsViewport; viewportY: clawdSlot.y } } }
            // END serpantinum-clawd-v2 option
            BannerDivider { label: "ARCHIVE" }
            // BEGIN serpantinum-night-v2 option
            BannerSlot { fresh: "night"; sourceComponent: Component { HalloweenCard { rootObj: root.rootObj } } }
            // END serpantinum-night-v2 option
            // BEGIN serpantinum-capri-v2 option
            BannerSlot { id: capriSlot; fresh: "capri"; sourceComponent: Component { CapriSettings { rootObj: root.rootObj; viewport: addonsViewport; viewportY: capriSlot.y } } }
            // END serpantinum-capri-v2 option
        }
    }
}
