import QtQuick
import QtQuick.Shapes
import "../"

// The network panel strung for Christmas: a garland sags from each hub to each of its cards, in place of the shell's
// beams (the hub itself wears the shell's decorations). While connected the bulbs chase from the hub outward, like the
// data does; otherwise the lights only breathe. Follows the cards as they move and never takes input.
Item {
    id: web
    enabled: false
    required property var cores
    required property var nodes
    property bool connected: false
    property int generation: 0          // re-reads the repeaters' items as they come and go
    readonly property real unit: Scaler.s(1)
    Connections {
        target: web.nodes
        function onItemAdded() { web.generation++; }
        function onItemRemoved() { web.generation++; }
    }
    Connections {
        target: web.cores
        function onItemAdded() { web.generation++; }
        function onItemRemoved() { web.generation++; }
    }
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
    Connections { target: Christmas; function onMotionChanged() { web.syncClock(); } }

    // ── garlands from hub to card ────────────────────────────────────────────
    Repeater {
        model: web.nodes ? Math.min(16, web.nodes.count) : 0
        delegate: Item {
            id: strand
            required property int index
            anchors.fill: parent
            readonly property var node: { web.generation; return web.nodes.itemAt(index); }
            readonly property var core: { web.generation; return node && node.myParentIdx >= 0 ? web.cores.itemAt(node.myParentIdx) : web.cores.itemAt(0); }
            readonly property point origin: {
                if (!core) return Qt.point(0, 0);
                core.x + core.y + core.scale;       // follow its pose
                return core.mapToItem(web, core.width / 2, core.height / 2);
            }
            readonly property point destination: {
                if (!node) return Qt.point(0, 0);
                node.x + node.y + node.scale;
                return node.mapToItem(web, node.width / 2, node.height / 2);
            }
            readonly property real dx: destination.x - origin.x
            readonly property real dy: destination.y - origin.y
            readonly property real span: Math.max(1, Math.hypot(dx, dy))
            // from the hub's edge, or past the shell's wreath, to the card's edge
            readonly property real startInset: core ? core.width * core.scale / 2 + web.unit * (Festive.decorations ? 9 : 2) : 0
            readonly property real endInset: node ? Math.min(
                node.width * node.scale / (2 * Math.max(0.01, Math.abs(dx / span))),
                node.height * node.scale / (2 * Math.max(0.01, Math.abs(dy / span)))) + web.unit * 2 : 0
            readonly property point from: Qt.point(origin.x + dx / span * startInset, origin.y + dy / span * startInset)
            readonly property point to: Qt.point(destination.x - dx / span * endInset, destination.y - dy / span * endInset)
            readonly property real run: Math.max(0, span - startInset - endInset)
            readonly property point control: Qt.point((from.x + to.x) / 2, (from.y + to.y) / 2 + Math.min(web.unit * 34, run * 0.22))
            readonly property int bulbs: visible ? Math.max(1, Math.min(14, Math.floor(run / (web.unit * 24)))) : 0
            property real lit: Christmas.motion ? 0 : 1
            NumberAnimation on lit { running: Christmas.motion && strand.visible; from: 0; to: 1; duration: 900 + strand.index * 90; easing.type: Easing.InOutSine }
            visible: !!(node && core && node.isLoaded && core.visible && run > web.unit * 8)
            opacity: node && core ? node.opacity * core.opacity : 0
            Shape {
                anchors.fill: parent
                preferredRendererType: Shape.CurveRenderer
                ShapePath {
                    fillColor: "transparent"
                    strokeColor: Qt.alpha(Christmas.holly, 0.85)
                    strokeWidth: web.unit * 1.6
                    startX: strand.from.x; startY: strand.from.y
                    PathQuad { x: strand.to.x; y: strand.to.y; controlX: strand.control.x; controlY: strand.control.y }
                }
            }
            // the bulbs (shaders/network.frag), drawn in one pass over the strand's bounds
            ShaderEffect {
                readonly property real pad: web.unit * 13
                x: Math.min(strand.from.x, strand.control.x, strand.to.x) - pad
                y: Math.min(strand.from.y, strand.control.y, strand.to.y) - web.unit * 5
                width: Math.max(strand.from.x, strand.control.x, strand.to.x) + pad - x
                height: Math.max(strand.from.y, strand.control.y, strand.to.y) + web.unit * 22 - y
                visible: strand.bulbs > 0 && strand.lit > 0
                readonly property size extent: Qt.size(width, height)
                readonly property point from: Qt.point(strand.from.x - x, strand.from.y - y)
                readonly property point control: Qt.point(strand.control.x - x, strand.control.y - y)
                readonly property point to: Qt.point(strand.to.x - x, strand.to.y - y)
                readonly property real unit: web.unit
                readonly property real count: strand.bulbs
                readonly property real lit: strand.lit
                readonly property real phase: Christmas.phase
                readonly property real mode: !Christmas.motion ? 0 : web.connected ? 1 : 2
                readonly property real strandIndex: strand.index
                readonly property real lights: Christmas.randomLights ? -1 : Christmas.lightsIndex
                readonly property real glow: 0.55
                fragmentShader: Qt.resolvedUrl("shaders/network.frag.qsb")
            }
        }
    }
}
