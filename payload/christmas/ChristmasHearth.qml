import QtQuick
import "../"

// The system panel's battery box as a fireplace: flames burn along its foot as hard as the power profile asks
// (embers on power saver, a steady fire when balanced, a blaze on performance), sparks fly up while charging, and a
// garland with lights lines the mantelpiece. Flickers on the shared clock and never takes input.
Item {
    id: hearth
    enabled: false
    property string profile: "balanced"
    property bool charging: false
    property real cornerRadius: 0
    readonly property real unit: Scaler.s(1)
    property real heat: profile === "performance" ? 1 : profile === "power-saver" ? 0.22 : 0.55
    Behavior on heat { enabled: Christmas.motion; NumberAnimation { duration: 900; easing.type: Easing.InOutCubic } }
    property bool clocked: false
    function syncClock(): void {
        const want = visible && Christmas.motion;
        if (want === clocked) return;
        clocked = want;
        Christmas.requestClock(want);
    }
    onVisibleChanged: syncClock()
    Component.onCompleted: syncClock()
    Component.onDestruction: if (clocked) Christmas.requestClock(false)
    Connections { target: Christmas; function onMotionChanged() { hearth.syncClock(); } }

    // the glow of the fire
    Rectangle {
        anchors.fill: parent
        radius: hearth.cornerRadius
        gradient: Gradient {
            GradientStop { position: 0.72; color: "transparent" }
            GradientStop { position: 1; color: Qt.alpha("#ff7a1f", 0.08 + 0.18 * hearth.heat) }
        }
    }
    // the flames along the foot and, while charging, the sparks: one shader on the shared clock
    ShaderEffect {
        anchors.fill: parent
        visible: hearth.width > 0 && hearth.height > 0
        readonly property size extent: Qt.size(width, height)
        readonly property real unit: hearth.unit
        readonly property real corner: hearth.cornerRadius
        readonly property real heat: hearth.heat
        readonly property real phase: Christmas.phase
        readonly property real sparks: hearth.charging && Christmas.motion ? 1 : 0
        readonly property color sparkColor: Christmas.paleGold
        fragmentShader: Qt.resolvedUrl("shaders/hearth.frag.qsb")
    }
    ChristmasGarland { anchors.fill: parent; cornerRadius: hearth.cornerRadius; seed: 21 }
}
