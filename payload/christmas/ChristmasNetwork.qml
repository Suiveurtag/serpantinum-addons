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
            Repeater {
                model: strand.bulbs
                delegate: Item {
                    id: lamp
                    required property int index
                    readonly property real p: (index + 0.5) / Math.max(1, strand.bulbs)
                    readonly property real q: 1 - p
                    readonly property real wave: !Christmas.motion ? 1
                        : web.connected ? Math.pow(0.5 + 0.5 * Math.sin(Christmas.phase * 6 - index * 1.1 + strand.index), 3)
                        : 0.3 + 0.2 * Math.sin(Christmas.phase * 1.4 + index + strand.index * 2)
                    readonly property real power: strand.lit > p ? 0.3 + 0.7 * wave : 0
                    x: q * q * strand.from.x + 2 * q * p * strand.control.x + p * p * strand.to.x
                    y: q * q * strand.from.y + 2 * q * p * strand.control.y + p * p * strand.to.y + web.unit * 3.5
                    ChristmasLights {
                        x: -width / 2
                        y: -web.unit * 3.5
                        width: web.unit * 24
                        height: web.unit * 26
                        spacing: width
                        swag: width
                        sag: 0
                        wireY: 0
                        wireColor: "transparent"
                        bulb: web.unit * 3.5
                        seed: (index + strand.index) / 4
                        instant: true
                        live: false
                        opacity: lamp.power
                    }
                }
            }
        }
    }
}
