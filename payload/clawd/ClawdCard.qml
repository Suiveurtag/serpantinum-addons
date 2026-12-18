import QtQuick
import QtQuick.Layouts
import Quickshell.Io
import "../"
import "../reusables"

// Claude Code's terminal: a monospace cell grid, box-drawing frames, ">" prompts and controls that invert under the pointer.
Rectangle {
    id: card
    required property var rootObj
    property bool consumerVisible: true
    property real highlight: 0
    readonly property bool animate: visible && consumerVisible && !Clawd.lowMotion && width > 0
        && Window.window !== null && Window.window.visible
    readonly property int px: Math.round(rootObj.s(12))
    readonly property real cw: cell.advanceWidth
    readonly property real lh: metrics.height
    readonly property real rowH: Math.round(lh * 1.6)
    readonly property int cols: Math.max(36, Math.floor(width / cw) - 2)
    readonly property bool compact: cols < 62
    readonly property color accent: ThemeBackend.peach
    readonly property color ink: ThemeBackend.text
    readonly property color dim: ThemeBackend.subtext0
    readonly property color faint: ThemeBackend.overlay1
    readonly property var naps: [1, 2, 3, 5, 10, 15, 20, 30, 45, 60]
    property bool cursorOn: true
    // 0: folded down to the header while he is off; 1: every option unfolded
    property real open: Clawd.enabled ? 1 : 0
    readonly property bool folding: open > 0 && open < 1
    property real effortTime: 0
    Timer { running: card.animate && Clawd.effortColors; interval: 50; repeat: true; onTriggered: card.effortTime = Date.now() / 1000 }
    property int noiseTick: 0
    Behavior on open { enabled: card.animate; NumberAnimation { duration: Clawd.enabled ? 700 : 560; easing.type: Easing.InOutQuad } }
    property bool summoned: false
    property string hookNote: ""
    property bool hookFailed: false
    property var chatSigned: null
    property string chatNote: ""
    property int hookRuns: 0       // hooks.py runs in flight; serialize config writes across providers
    function recheckChat() { chatSigned = null; chatStatus.running = false; chatStatus.running = true; }
    function setScale(value) { Config.setSetting("addonsV2ClawdScale", Math.max(2, Math.min(8, Math.round(value)))); }
    function nap(step) {
        const v = Clawd.sleepMinutes;
        const next = step > 0 ? naps.find(n => n > v) : naps.slice().reverse().find(n => n < v);
        if (next !== undefined) Config.setSetting("addonsV2ClawdSleep", next);
    }
    function summon() {
        Config.setSetting("addonsV2ClawdSummon", (Config.getSetting("addonsV2ClawdSummon", 0) | 0) + 1);
        summoned = true;
        summonedTimer.restart();
    }
    Layout.fillWidth: true
    implicitHeight: body.implicitHeight + lh * 1.5
    radius: ThemeBackend.borderRadius
    color: Qt.tint(ThemeBackend.mantle, Qt.alpha(ThemeBackend.mauve, highlight * 0.12))
    border.width: Math.max(1, Math.round(rootObj.s(1)))
    border.color: Qt.alpha(ThemeBackend.surface1, 0.6)

    TextMetrics { id: cell; text: "─"; font.family: "monospace"; font.pixelSize: card.px }
    FontMetrics { id: metrics; font.family: "monospace"; font.pixelSize: card.px }
    Timer { interval: 530; repeat: true; running: card.animate; onTriggered: card.cursorOn = !card.cursorOn }
    Timer { id: summonedTimer; interval: 2600; onTriggered: card.summoned = false }

    component T: Text {
        font.family: "monospace"
        font.pixelSize: card.px
        color: card.ink
        textFormat: Text.PlainText
    }
    // A ╭─╮ box sized in whole cells; children sit one cell in from the border.
    component Frame: Item {
        id: frame
        property int lines: 1
        property string title: ""
        default property alias content: inside.data
        readonly property int titleCells: title ? title.length + 2 : 0
        width: card.cols * card.cw
        height: (lines + 2) * card.lh
        T { color: card.accent; text: "╭───" + " ".repeat(frame.titleCells) + "─".repeat(Math.max(0, card.cols - 5 - frame.titleCells)) + "╮" }
        T { x: 5 * card.cw; text: frame.title; color: card.ink; font.bold: true }
        T { y: card.lh; color: card.accent; text: "│\n".repeat(frame.lines).trim(); lineHeightMode: Text.FixedHeight; lineHeight: card.lh }
        T { x: (card.cols - 1) * card.cw; y: card.lh; color: card.accent; text: "│\n".repeat(frame.lines).trim(); lineHeightMode: Text.FixedHeight; lineHeight: card.lh }
        T { y: (frame.lines + 1) * card.lh; color: card.accent; text: "╰" + "─".repeat(card.cols - 2) + "╯" }
        Item { id: inside; x: 2 * card.cw; y: card.lh; width: (card.cols - 4) * card.cw; height: frame.lines * card.lh }
    }
    // A one-line text field in the terminal style: underlined, commits on Enter or when it loses focus.
    component Field: Item {
        id: field
        property string value: ""
        property string placeholder: ""
        property bool secret: false
        property int cells: 24
        property alias input: edit
        signal committed(string text)
        implicitWidth: field.cells * card.cw
        implicitHeight: card.lh
        Rectangle { anchors.bottom: parent.bottom; width: parent.width; height: Math.max(1, Math.round(card.rootObj.s(1))); color: edit.activeFocus ? card.accent : card.faint }
        T { visible: !edit.text && !edit.activeFocus; width: parent.width; elide: Text.ElideRight; color: card.faint; text: field.placeholder }
        TextInput {
            id: edit
            anchors.fill: parent
            text: field.value
            clip: true
            font.family: "monospace"
            font.pixelSize: card.px
            color: card.ink
            selectionColor: card.accent
            selectedTextColor: ThemeBackend.base
            echoMode: field.secret ? TextInput.Password : TextInput.Normal
            maximumLength: 300
            selectByMouse: true
            onEditingFinished: field.committed(text.trim())
            Keys.onEscapePressed: { text = field.value; focus = false; }
        }
    }
    Component.onDestruction: Clawd.effortPreview = null

    // A run of terminal text that is a button: inverted on hover, harder inverted while pressed.
    component Key: Item {
        id: key
        property string label
        property string accessibleName: label
        property bool selected: false
        property bool checkable: false
        property bool checked: false
        property bool tabStop: true
        property color idleColor: card.ink
        readonly property bool lit: enabled && (area.containsMouse || area.pressed)
        signal activated()
        implicitWidth: keyText.implicitWidth
        implicitHeight: keyText.implicitHeight
        activeFocusOnTab: enabled && tabStop
        Accessible.role: checkable ? Accessible.CheckBox : Accessible.Button
        Accessible.name: accessibleName
        Accessible.checkable: checkable
        Accessible.checked: checked
        Accessible.onPressAction: if (enabled) activated()
        Keys.onSpacePressed: activated()
        Keys.onReturnPressed: activated()
        Keys.onEnterPressed: activated()
        Rectangle { anchors.fill: parent; visible: key.lit; color: area.pressed ? card.ink : card.accent }
        Rectangle {
            anchors.bottom: parent.bottom; width: parent.width; height: Math.max(1, Math.round(card.rootObj.s(1)))
            visible: key.activeFocus && !key.lit; color: card.accent
        }
        T {
            id: keyText
            text: key.label
            font.bold: key.selected
            color: key.lit ? ThemeBackend.base : !key.enabled ? card.faint : key.selected ? card.accent : key.idleColor
        }
        MouseArea {
            id: area
            anchors.fill: parent; anchors.topMargin: -card.rootObj.s(4); anchors.bottomMargin: -card.rootObj.s(4)
            enabled: key.enabled; hoverEnabled: true; cursorShape: Qt.PointingHandCursor
            onClicked: key.activated()
        }
    }
    // The rows of static at the edge of the fold: sparse at the top, solid where the card closes.
    function noise(rows, tick) {
        const shades = ["·.:'", "+*/<>{}", "░╌┼✻", "▒░#", "▓▒█"];
        let out = [];
        for (let r = 0; r < rows; r++) {
            let row = "";
            for (let c = 0; c < cols; c++) {
                const roll = Math.random(), set = shades[r];
                row += roll < (r + 1) / (rows + 0.5) ? set[(c + tick + Math.floor(roll * 97)) % set.length] : " ";
            }
            out.push(row);
        }
        return out.join("\n");
    }
    // The power switch: a ╔═╗ block in the header, solid while he is off so it is the first thing seen.
    component Power: Item {
        id: power
        readonly property bool lit: area.containsMouse || activeFocus
        readonly property bool solid: !Clawd.enabled
        readonly property int cells: 30
        readonly property color glyphs: solid ? ThemeBackend.base : card.accent
        readonly property string title: Clawd.enabled ? "■  SEND TO SLEEP"
            : card.cursorOn || !card.animate ? "▶  WAKE CLAWD UP  ◀" : "▶   WAKE CLAWD UP   ◀"
        signal activated()
        width: cells * card.cw
        height: 3 * card.lh
        scale: area.pressed ? 0.96 : 1
        activeFocusOnTab: true
        Accessible.role: Accessible.CheckBox
        Accessible.name: "Clawd"
        Accessible.checkable: true
        Accessible.checked: Clawd.enabled
        Accessible.onPressAction: activated()
        Keys.onSpacePressed: activated()
        Keys.onReturnPressed: activated()
        Keys.onEnterPressed: activated()
        Rectangle {
            anchors.fill: parent
            color: power.solid ? (power.lit ? Qt.lighter(card.accent, 1.12) : card.accent) : Qt.alpha(card.accent, power.lit ? 0.22 : 0.08)
        }
        T { color: power.glyphs; text: "╔" + "═".repeat(power.cells - 2) + "╗" }
        T { y: card.lh; color: power.glyphs; text: "║" }
        T { x: (power.cells - 1) * card.cw; y: card.lh; color: power.glyphs; text: "║" }
        T { y: 2 * card.lh; color: power.glyphs; text: "╚" + "═".repeat(power.cells - 2) + "╝" }
        T { anchors.centerIn: parent; color: power.glyphs; font.bold: true; text: power.title }
        Rectangle {
            anchors.fill: parent; anchors.margins: -Math.max(2, Math.round(card.rootObj.s(3)))
            visible: power.activeFocus; color: "transparent"
            border.width: Math.max(1, Math.round(card.rootObj.s(1))); border.color: card.ink
        }
        MouseArea {
            id: area
            anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor
            onClicked: power.activated()
        }
    }
    // "> label   controls…", the prompt lights up with the row under the pointer.
    component Line: Item {
        id: line
        property string label
        default property alias content: controls.data
        width: parent ? parent.width : 0
        implicitHeight: card.rowH
        HoverHandler { id: hover }
        T { anchors.verticalCenter: parent.verticalCenter; text: ">"; color: hover.hovered ? card.accent : card.faint; font.bold: hover.hovered }
        T { x: 2 * card.cw; anchors.verticalCenter: parent.verticalCenter; text: line.label }
        Row { id: controls; x: 13 * card.cw; anchors.verticalCenter: parent.verticalCenter }
    }

    Column {
        id: body
        x: Math.round((card.width - card.cols * card.cw) / 2)
        y: Math.round(card.lh * 0.75)
        width: card.cols * card.cw

        Frame {
            id: header
            readonly property int frameH: Clawd.manifest ? Clawd.manifest.frame.h : 0
            title: "Clawd v1"
            // the button sits at the right of the header; a narrow card puts it underneath, centred
            readonly property bool stacked: card.cols < 84
            lines: stacked ? 9 : 5
            Item {
                id: stage
                y: card.lh
                width: Math.ceil(sprite.width * (card.compact ? 1.5 : 2.4) / card.cw) * card.cw
                height: 3 * card.lh
                ClawdSprite {
                    id: sprite
                    // a little loop of what he does on the desktop; off, he naps in the card
                    readonly property var script: ["idle", "blink", "idle", "walk", "sit", "blink", "idle", "walk"]
                    property int beat: 0
                    readonly property string phase: !Clawd.enabled ? "sleep" : card.animate ? script[beat % script.length] : "idle"
                    anchors.bottom: parent.bottom
                    animation: phase
                    pixelScale: header.frameH > 0 ? Math.max(1, Math.min(4, Math.floor(3 * card.lh / header.frameH))) : 3
                    running: card.animate
                    onFinished: if (phase === "blink") beat++
                    onPhaseChanged: {
                        if (phase !== "walk") return stroll.stop();
                        mirrored = x > (stage.width - width) / 2;
                        stroll.to = mirrored ? 0 : stage.width - width;
                        stroll.duration = Math.max(1, Math.abs(stroll.to - x)) / ({calm: 30, normal: 60, active: 100}[Clawd.speed] || 60) * 1000 * 4 / pixelScale;
                        stroll.restart();
                    }
                    NumberAnimation { id: stroll; target: sprite; property: "x"; onFinished: sprite.beat++ }
                }
                Timer {
                    interval: 2400; repeat: true
                    running: card.animate && Clawd.enabled && !stroll.running
                    onTriggered: sprite.beat++
                }
            }
            Column {
                x: stage.width + 2 * card.cw
                y: card.lh
                width: (header.stacked ? parent.width : power.x - 2 * card.cw) - x
                Row {
                    height: card.lh
                    T { text: "✻ "; color: card.accent; font.bold: true }
                    T { text: "Welcome to Clawd!"; font.bold: true }
                }
                T { width: parent.width; elide: Text.ElideRight; color: card.dim; height: card.lh; text: "Claude Code's cute pal" +(card.compact ? "" : ", on your desktop") }
                T {
                    width: parent.width; elide: Text.ElideRight; height: card.lh
                    color: Clawd.enabled ? ThemeBackend.green : card.faint
                    text: Clawd.enabled ? "● awake · ×" + Clawd.scale + " · " + Clawd.speed + (card.compact ? "" : " · naps after " + Clawd.sleepMinutes + " min")
                        : "○ off · tucked away in this card"
                }
            }
            Power {
                id: power
                objectName: "clawdEnable"
                x: header.stacked ? Math.round((parent.width - width) / 2) : parent.width - width - card.cw
                y: (header.stacked ? 5 : 1) * card.lh
                onActivated: Config.setSetting("addonsV2Clawd", !Clawd.enabled)
            }
        }
        // everything below the header folds away while he is off, one text row at a time
        Item {
            id: fold
            objectName: "clawdOptions"
            width: parent.width
            height: card.open >= 1 ? options.implicitHeight : Math.floor(options.implicitHeight * card.open / card.lh) * card.lh
            visible: card.open > 0
            enabled: Clawd.enabled
            clip: true
            Column {
                id: options
                width: parent.width
                Item { width: 1; height: card.lh * 0.5 }
                Line {
                    label: "scale"
                    Key { objectName: "clawdScaleDown"; label: "◀"; accessibleName: "Smaller"; enabled: Clawd.scale > 2; onActivated: card.setScale(Clawd.scale - 1) }
                    T { text: " ×" + Clawd.scale + " "; font.bold: true }
                    Key { objectName: "clawdScaleUp"; label: "▶"; accessibleName: "Larger"; enabled: Clawd.scale < 8; onActivated: card.setScale(Clawd.scale + 1) }
                    T { text: "   " }
                    Repeater {
                        model: 7
                        Key {
                            required property int index
                            label: index + 2 <= Clawd.scale ? "█" : "░"
                            accessibleName: "×" + (index + 2)
                            selected: index + 2 <= Clawd.scale
                            idleColor: card.faint
                            tabStop: false
                            onActivated: card.setScale(index + 2)
                        }
                    }
                }
                Line {
                    label: "pace"
                    Repeater {
                        model: ["calm", "normal", "active"]
                        Row {
                            required property string modelData
                            required property int index
                            T { visible: index > 0; text: " · "; color: card.faint }
                            Key {
                                objectName: "clawdSpeed_" + modelData
                                label: modelData
                                selected: Clawd.speed === modelData
                                onActivated: Config.setSetting("addonsV2ClawdSpeed", modelData)
                            }
                        }
                    }
                }
                Line {
                    label: "nap after"
                    Key { objectName: "clawdSleepDown"; label: "◀"; accessibleName: "Sooner"; enabled: Clawd.sleepMinutes > 1; onActivated: card.nap(-1) }
                    T { text: " " + Clawd.sleepMinutes + " min "; font.bold: true }
                    Key { objectName: "clawdSleepUp"; label: "▶"; accessibleName: "Later"; enabled: Clawd.sleepMinutes < 60; onActivated: card.nap(1) }
                    T { visible: !card.compact; color: card.dim; text: "   of quiet, then zZ" }
                }
                Line {
                    // windows: perches on them, peeks behind them, reacts to them; follow: goes to the cursor's screen
                    label: "world"
                    Key {
                        objectName: "clawdWorld"
                        label: (Clawd.world ? "[x]" : "[ ]") + " windows"
                        accessibleName: "Windows"
                        checkable: true; checked: Clawd.world
                        onActivated: Config.setSetting("addonsV2ClawdWorld", !Clawd.world)
                    }
                    T { text: " · "; color: card.faint }
                    Key {
                        objectName: "clawdFollow"
                        label: (Clawd.follow ? "[x]" : "[ ]") + " follow"
                        accessibleName: "Follow the cursor"
                        checkable: true; checked: Clawd.follow
                        onActivated: Config.setSetting("addonsV2ClawdFollow", !Clawd.follow)
                    }
                    T { visible: !card.compact; color: card.dim; text: "  ⎿ perches on windows, follows your cursor" }
                }
                Line {
                    label: "accessory"
                    Key {
                        objectName: "clawdCatboy"
                        label: (Clawd.catboy ? "[x]" : "[ ]") + " catboy"
                        accessibleName: "Catboy"
                        checkable: true; checked: Clawd.catboy
                        onActivated: Config.setSetting("addonsV2ClawdCatboy", !Clawd.catboy)
                    }
                    T { visible: !card.compact; color: card.dim; text: "  ⎿ cat ears and whiskers" }
                }
                Line {
                    label: "season"
                    Key {
                        objectName: "clawdChristmas"
                        label: (Clawd.christmas ? "[x]" : "[ ]") + " christmas"
                        accessibleName: "Christmas"
                        checkable: true; checked: Clawd.christmas
                        onActivated: Config.setSetting("addonsV2ClawdChristmas", !Clawd.christmas)
                    }
                    Key {
                        objectName: "clawdSnow"
                        visible: Clawd.christmas
                        label: (Clawd.snowPlay ? "[x]" : "[ ]") + " snow"
                        accessibleName: "Play in the snow"
                        checkable: true; checked: Clawd.snowPlay
                        onActivated: Config.setSetting("addonsV2ClawdSnow", !Clawd.snowPlay)
                    }
                    T { visible: !card.compact; color: card.dim; text: "  ⎿ Santa hat, festive loops, plays in Snow Hush's snow" }
                }
                Line {
                    // his colour (and the spinner's) follows the effort of the session at work
                    label: "effort"
                    Key {
                        objectName: "clawdEffort"
                        label: (Clawd.effortColors ? "[x]" : "[ ]") + " colours"
                        accessibleName: "Effort colours"
                        checkable: true; checked: Clawd.effortColors
                        onActivated: Config.setSetting("addonsV2ClawdEffort", !Clawd.effortColors)
                    }
                    T { visible: !card.compact; color: card.dim; text: "  ⎿ tints him by the effort of the working session" }
                }
                Line {
                    // Effort labels use the same style as Clawd, rendered as a readable miniature.
                    label: "codex"
                    Repeater {
                        model: [
                            { key: "low", name: "Light", palette: ["#FFFFFF"] },
                            { key: "medium", name: "Medium", palette: ["#ACFFD8"] },
                            { key: "high", name: "High", palette: ["#0093FF"] },
                            { key: "xhigh", name: "Extra High", palette: ["#FF6363", "#FFFFFF"], sweep: true },
                            { key: "max", name: "Max", palette: ["#FFD34D", "#FFF2B8"] },
                            { key: "ultra", name: "Ultra", palette: ["#9B7BFF", "#6FB6FF"] },
                            { key: "persistent", name: "Persistent ∞", palette: ["#7AF0FF", "#B48CFF", "#FF8AD8", "#FFE29A"] }
                        ]
                        Row {
                            required property var modelData
                            required property int index
                            T { visible: index > 0; text: " · "; color: card.faint }
                            Item {
                                id: opt
                                objectName: "clawdEffort_codex_" + modelData.key
                                readonly property var fx: modelData
                                readonly property bool on: Config.getSetting("addonsV2ClawdEffort_codex_" + modelData.key, true) !== false
                                readonly property var style: Clawd.previewEffortStyle("codex", modelData.key)
                                implicitWidth: word.width
                                implicitHeight: word.height
                                opacity: Clawd.effortColors ? 1 : 0.4
                                function paint() {
                                    let h = "";
                                    const name = opt.fx.name;
                                    const time = card.animate ? card.effortTime : 0;
                                    for (let i = 0; i < name.length; i++) {
                                        const c = opt.on ? Clawd.effortLabelColor(opt.style, i / Math.max(1, name.length - 1), time) : card.faint;
                                        h += '<font color="' + c + '">' + (name[i] === " " ? "&nbsp;" : name[i]) + "</font>";
                                    }
                                    return h;
                                }
                                T {
                                    id: word
                                    textFormat: Text.RichText
                                    font.bold: true
                                    text: opt.paint()
                                    scale: effortHover.containsMouse && !Clawd.lowMotion ? 1.035 : 1
                                    y: effortHover.containsMouse && !Clawd.lowMotion ? -1 : 0
                                    Behavior on scale { enabled: card.animate; NumberAnimation { duration: 140; easing.type: Easing.OutQuad } }
                                    Behavior on y { enabled: card.animate; NumberAnimation { duration: 140; easing.type: Easing.OutQuad } }
                                }
                                MouseArea {
                                    id: effortHover
                                    anchors.fill: parent
                                    hoverEnabled: true
                                    cursorShape: Qt.PointingHandCursor
                                    onEntered: Clawd.previewEffort("codex", modelData.key)
                                    onExited: Clawd.effortPreview = null
                                    onClicked: Config.setSetting("addonsV2ClawdEffort_codex_" + modelData.key, !opt.on)
                                }
                            }
                        }
                    }
                }
                Line {
                    label: "claude"
                    Repeater {
                        model: [
                            { key: "low", name: "Low", palette: ["#FFC107"] },
                            { key: "medium", name: "Medium", palette: ["#4EBA65"] },
                            { key: "high", name: "High", palette: ["#B1B9F9"] },
                            { key: "xhigh", name: "Xhigh", palette: ["#AF87FF", "#FFFFFF"], sweep: true },
                            { key: "max", name: "Max", palette: ["#FF9E7A", "#FFD966", "#8FE3A0", "#9BD3FF", "#C9B5FF", "#FF9CB0"] },
                            { key: "ultracode", name: "Ultracode subagent", palette: ["#EB83FF", "#FFFFFF"] },
                            { key: "ultracode_workflow", name: "Ultracode Workflow", palette: ["#9BF6FF", "#FFFFFF"] }
                        ]
                        Row {
                            required property var modelData
                            required property int index
                            T { visible: index > 0; text: " · "; color: card.faint }
                            Item {
                                id: opt
                                objectName: "clawdEffort_claude_" + modelData.key
                                readonly property var fx: modelData
                                readonly property bool on: Config.getSetting("addonsV2ClawdEffort_claude_" + modelData.key, true) !== false
                                readonly property var style: Clawd.previewEffortStyle("claude", modelData.key)
                                implicitWidth: word.width
                                implicitHeight: word.height
                                opacity: Clawd.effortColors ? 1 : 0.4
                                function paint() {
                                    let h = "";
                                    const name = opt.fx.name;
                                    const time = card.animate ? card.effortTime : 0;
                                    for (let i = 0; i < name.length; i++) {
                                        const c = opt.on ? Clawd.effortLabelColor(opt.style, i / Math.max(1, name.length - 1), time) : card.faint;
                                        h += '<font color="' + c + '">' + (name[i] === " " ? "&nbsp;" : name[i]) + "</font>";
                                    }
                                    return h;
                                }
                                T {
                                    id: word
                                    textFormat: Text.RichText
                                    font.bold: true
                                    text: opt.paint()
                                    scale: effortHover.containsMouse && !Clawd.lowMotion ? 1.035 : 1
                                    y: effortHover.containsMouse && !Clawd.lowMotion ? -1 : 0
                                    Behavior on scale { enabled: card.animate; NumberAnimation { duration: 140; easing.type: Easing.OutQuad } }
                                    Behavior on y { enabled: card.animate; NumberAnimation { duration: 140; easing.type: Easing.OutQuad } }
                                }
                                MouseArea {
                                    id: effortHover
                                    anchors.fill: parent
                                    hoverEnabled: true
                                    cursorShape: Qt.PointingHandCursor
                                    onEntered: Clawd.previewEffort("claude", modelData.key)
                                    onExited: Clawd.effortPreview = null
                                    onClicked: Config.setSetting("addonsV2ClawdEffort_claude_" + modelData.key, !opt.on)
                                }
                            }
                        }
                    }
                }
                Line {
                    // how much he reacts to the shell: all, quiet (urgent, bubbles, moods), off (urgent only)
                    label: "reacts"
                    Repeater {
                        model: ["all", "quiet", "off"]
                        Row {
                            required property string modelData
                            required property int index
                            T { visible: index > 0; text: " · "; color: card.faint }
                            Key {
                                objectName: "clawdReacts_" + modelData
                                label: modelData
                                selected: Clawd.reactions === modelData
                                onActivated: Config.setSetting("addonsV2ClawdReactions", modelData)
                            }
                        }
                    }
                    T { visible: !card.compact; color: card.dim; text: "  ⎿ music, notifications, volume…" }
                }
                Line {
                    label: "summon"
                    Key {
                        objectName: "clawdSummon"
                        label: "[ summon on this screen ]"
                        enabled: Clawd.enabled
                        onActivated: card.summon()
                    }
                    T {
                        color: card.summoned ? card.accent : card.faint
                        text: card.summoned ? "  ⎿ on his way" : ""
                    }
                }
                Line {
                    label: "shortcut"
                    T { text: "super+shift+l" }
                    T { text: "  " }
                    Key {
                        objectName: "clawdShortcut"
                        visible: typeof card.rootObj.gotoTab === "function"
                        label: "[ keybinds ]"
                        onActivated: card.rootObj.gotoTab("addon_keybinds")
                    }
                    T { visible: !card.compact; color: card.dim; text: "  search “clawd”" }
                }
                Line {
                    label: "hooks"
                    Repeater {
                        // statusline: Claude's status line relays model, context, cost and limits ("stats")
                        model: ["claude", "codex", "opencode", "hermes", "statusline"]
                        Row {
                            id: hook
                            required property string modelData
                            required property int index
                            readonly property string name: ({ claude: "claude", codex: "codex", opencode: "OpenCode", hermes: "Hermes", statusline: "stats" })[modelData]
                            readonly property string agent: ({ claude: "Claude Code", codex: "Codex", opencode: "OpenCode", hermes: "Hermes", statusline: "Claude Code" })[modelData]
                            readonly property string shortName: ({ claude: "Cl", codex: "Co", opencode: "OC", hermes: "He", statusline: "St" })[modelData]
                            readonly property bool abbreviated: card.cols < 76
                            property var info: null    // hooks.py status, or {error}
                            property bool busy: false  // Process.running only flips once the process has started
                            function run(action) { busy = true; card.hookRuns++; proc.command = ["python3", Clawd.scripts + "/hooks.py", action, modelData]; proc.running = true; }
                            Component.onCompleted: run("status")
                            Process {
                                id: proc
                                stdout: StdioCollector {
                                    onStreamFinished: {
                                        let r = null;
                                        try { r = JSON.parse(text); } catch (error) {}
                                        hook.busy = false;
                                        card.hookRuns = Math.max(0, card.hookRuns - 1);
                                        hook.info = r && r.ok ? r.data : { error: r && r.error || "hooks.py failed" };
                                        card.hookFailed = !!hook.info.error;
                                        card.hookNote = hook.info.error ? hook.agent + ": " + hook.info.error : r.data.changed ? (modelData === "hermes" || modelData === "opencode" ? "restart " + hook.agent : "start a new " + hook.agent + " session") : card.hookNote;
                                    }
                                }
                            }
                            T { visible: index > 0; text: hook.abbreviated ? " " : " · "; color: card.faint }
                            Key {
                                objectName: "clawdHook_" + modelData
                                label: hook.abbreviated
                                    ? (hook.busy || !hook.info ? "…" : hook.info.error ? "!" : hook.info.installed ? "●" : "○") + hook.shortName
                                    : (hook.busy || !hook.info ? "[…] " : hook.info.error ? "[!] " : hook.info.installed ? "[x] " : "[ ] ") + hook.name
                                accessibleName: hook.modelData === "statusline" ? "Claude status line stats" : hook.agent + " session hooks"
                                checkable: true; checked: !!hook.info && hook.info.installed === true
                                enabled: !hook.busy && !!hook.info && card.hookRuns === 0
                                onActivated: hook.run(checked ? "uninstall" : "install")
                            }
                        }
                    }
                    T {
                        visible: !card.compact
                        color: card.hookFailed ? ThemeBackend.red : card.dim
                        text: "  ⎿ " + (card.hookNote || "he reacts to your agents")
                    }
                }
                // On a narrow card, abbreviate the provider toggles and put the note below them.
                T {
                    visible: card.compact && card.hookNote !== ""
                    x: 13 * card.cw; width: parent.width - x; height: card.lh; elide: Text.ElideRight
                    color: card.hookFailed ? ThemeBackend.red : card.dim
                    text: "⎿ " + card.hookNote
                }
                Line {
                    label: "thoughts"
                    Repeater {
                        model: ["full", "verbs", "off"]
                        Row {
                            required property string modelData
                            required property int index
                            T { visible: index > 0; text: " · "; color: card.faint }
                            Key {
                                objectName: "clawdThoughts_" + modelData
                                label: modelData
                                selected: Clawd.thoughts === modelData
                                onActivated: Config.setSetting("addonsV2ClawdThoughts", modelData)
                            }
                        }
                    }
                    T { visible: !card.compact; color: card.dim; text: "  ⎿ above his head while claude works" }
                }
                Line {
                    label: "chat"
                    Key {
                        objectName: "clawdChatToggle"
                        label: (Clawd.chat ? "[x]" : "[ ]") + " on"
                        accessibleName: "Chat"
                        checkable: true; checked: Clawd.chat
                        onActivated: Config.setSetting("addonsV2ClawdChat", !Clawd.chat)
                    }
                    Process {
                        id: chatStatus
                        command: ["node", Clawd.scripts + "/brain.js", "status", Clawd.chatProvider, Clawd.chatUrl, Clawd.chatModel]
                        running: true
                        stdout: StdioCollector {
                            onStreamFinished: {
                                try { const r = JSON.parse(text); card.chatSigned = r.ok && r.data ? r.data.signedIn === true : false; card.chatNote = r.ok && r.data && r.data.note ? String(r.data.note) : ""; } catch (error) { card.chatSigned = false; card.chatNote = ""; }
                            }
                        }
                    }
                    Connections {
                        target: Clawd
                        function onChatProviderChanged() { card.recheckChat(); }
                    }
                    T { visible: !card.compact; color: card.dim; text: "  ⎿ " + (Clawd.chatProvider === "codex" ? "ChatGPT via Codex · " + (card.chatSigned === null ? "checking" : card.chatSigned ? "signed in" : "run codex login")
                        : (Clawd.chatProvider === "api" ? "OpenAI-compatible API · " : "local server · ") + (card.chatSigned === null ? "checking" : card.chatSigned ? "ready " + card.chatNote : card.chatNote || "unavailable")) }
                }
                Line {
                    label: "provider"
                    Repeater {
                        model: ["codex", "api", "local"]
                        Row {
                            required property string modelData
                            required property int index
                            T { visible: index > 0; text: " · "; color: card.faint }
                            Key {
                                objectName: "clawdChatProvider_" + modelData
                                label: modelData
                                selected: Clawd.chatProvider === modelData
                                onActivated: Config.setSetting("addonsV2ClawdChatProvider", modelData)
                            }
                        }
                    }

                }
                Line {
                    visible: Clawd.chatProvider !== "codex"
                    label: "model"
                    Field {
                        objectName: "clawdChatModel"
                        value: Clawd.chatModel
                        placeholder: Clawd.chatProvider === "api" ? "gpt-4o-mini" : "llama3.2"
                        onCommitted: text => { Config.setSetting("addonsV2ClawdChatModel", text); card.recheckChat(); }
                    }
                    T { visible: !card.compact; color: card.dim; text: "  ⎿ empty = default" }
                }
                Line {
                    visible: Clawd.chatProvider !== "codex"
                    label: "url"
                    Field {
                        objectName: "clawdChatUrl"
                        cells: 32
                        value: Clawd.chatUrl
                        placeholder: Clawd.chatProvider === "api" ? "https://api.openai.com/v1" : "http://127.0.0.1:11434/v1"
                        onCommitted: text => { Config.setSetting("addonsV2ClawdChatUrl", text); card.recheckChat(); }
                    }
                }
                Line {
                    visible: Clawd.chatProvider === "api"
                    label: "api key"
                    Field {
                        id: keyField
                        objectName: "clawdChatKey"
                        secret: true
                        placeholder: "paste key, Enter"
                        onCommitted: text => {
                            if (!text) return;
                            keyWriter.running = true;
                            keyWriter.write(text + "\n");
                            keyField.input.text = "";
                            keySaved.restart();
                        }
                    }
                    T { color: card.dim; text: keySaved.running ? "  ⎿ saved" : card.compact ? "" : "  ⎿ stored in ~/.config/serpantinum/clawd/api-key" }
                    Timer { id: keySaved; interval: 2500 }
                    Process {
                        id: keyWriter
                        command: ["sh", "-c", "umask 077; d=\"${XDG_CONFIG_HOME:-$HOME/.config}/serpantinum/clawd\"; mkdir -p \"$d\" && head -n1 > \"$d/api-key\""]
                        stdinEnabled: true
                        onExited: card.recheckChat()
                    }
                }
                Item { width: 1; height: card.lh * 0.5 }
                Frame {
                    T { text: ">"; color: card.accent; font.bold: true }
                    Rectangle {
                        x: 2 * card.cw; y: (card.lh - height) / 2
                        width: card.cw; height: Math.round(card.lh * 0.9)
                        color: card.ink
                        visible: card.cursorOn || !card.animate
                    }
                    T {
                        x: 4 * card.cw; width: parent.width - x; elide: Text.ElideRight
                        color: card.faint; text: "try: quickshell -p <Shell.qml> ipc call clawd play sit"
                    }
                }
                T { x: 2 * card.cw; width: parent.width - x; elide: Text.ElideRight; color: card.faint; text: "? drag him anywhere · right-click him for his menu" }
            }
            Rectangle {
                visible: card.folding
                anchors.bottom: parent.bottom
                width: parent.width; height: static_.height
                gradient: Gradient {
                    GradientStop { position: 0; color: Qt.alpha(card.color, 0) }
                    GradientStop { position: 0.8; color: card.color }
                }
            }
            T {
                id: static_
                visible: card.folding
                anchors.bottom: parent.bottom
                height: 5 * card.lh
                lineHeightMode: Text.FixedHeight; lineHeight: card.lh
                color: card.accent
                text: visible ? card.noise(5, card.noiseTick) : ""
            }
            Timer { interval: 45; repeat: true; running: card.folding && card.animate; onTriggered: card.noiseTick++ }
        }
    }
}
