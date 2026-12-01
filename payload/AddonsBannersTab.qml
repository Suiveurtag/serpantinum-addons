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
    Flickable {
        id: addonsViewport
        anchors.fill: parent; anchors.margins: rootObj.s(24); contentWidth: width; contentHeight: settings.implicitHeight; clip: true
        ColumnLayout {
            id: settings; width: parent.width; spacing: rootObj.s(8)
            BannerDivider { label: "ACTIVE" }
            // BEGIN serpantinum-christmas-v2 option
            ChristmasSettings { rootObj: root.rootObj; Layout.bottomMargin: rootObj.s(6) }
            // END serpantinum-christmas-v2 option
            SnowHushCard { rootObj: root.rootObj; Layout.bottomMargin: rootObj.s(6) }
            // BEGIN serpantinum-clawd-v2 option
            ClawdSettings { id: clawdBanner; rootObj: root.rootObj; viewport: addonsViewport; Layout.bottomMargin: rootObj.s(6) }
            // END serpantinum-clawd-v2 option
            BannerDivider { label: "ARCHIVE" }
            // BEGIN serpantinum-night-v2 option
            HalloweenCard { id: nightBanner; rootObj: root.rootObj; Layout.bottomMargin: rootObj.s(6) }
            // END serpantinum-night-v2 option
            // BEGIN serpantinum-capri-v2 option
            CapriSettings { id: capriBanner; rootObj: root.rootObj; viewport: addonsViewport; Layout.bottomMargin: rootObj.s(6) }
            // END serpantinum-capri-v2 option
        }
        // One-time highlight of the banners not seen yet (AddonsWhatsNew.bannerIsNew). Sits over the cards, outside the layout.
        AddonButtonEffect { x: clawdBanner.x; y: clawdBanner.y; width: clawdBanner.width; height: clawdBanner.height
            cornerRadius: ThemeBackend.borderRadius; active: AddonsWhatsNew.bannerIsNew("clawd") }
        AddonButtonEffect { x: nightBanner.x; y: nightBanner.y; width: nightBanner.width; height: nightBanner.height
            cornerRadius: ThemeBackend.borderRadius; active: AddonsWhatsNew.bannerIsNew("night") }
        AddonButtonEffect { x: capriBanner.x; y: capriBanner.y; width: capriBanner.width; height: capriBanner.height
            cornerRadius: ThemeBackend.borderRadius; active: AddonsWhatsNew.bannerIsNew("capri") }
    }
}
