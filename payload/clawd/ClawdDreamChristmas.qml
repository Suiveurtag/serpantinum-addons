import QtQuick
import QtQuick.Effects
import "../"

// The dream "Silent night": Santa Clawd. A pure function of t (40 s), hosted by ClawdDream (iris, stars, vignette). The
// scenery is pixel art written below (no pictures of its own), Clawd is drawn from his own strips plus christmas-hat.png.
// 0-3 night, snow, the village rises; 3-11 the tree: the hat drops on his head, the baubles light up one by one, he
// throws the ✻ on top; 11-18 the sleigh takes off, pulled by rubber ducks (the first one with a red nose), a present
// down every chimney; 19.5-26.5 back across a huge moon; 27-30 landing; 30-40 one present is left, with his name on it:
// a thank-you card from his human. He sits by the tree under the snow.
Item {
    id: scene
    property real t: 0
    property var manifest: null
    property int pixel: 4
    property real ox: 0
    property real oy: 0
    property real floorY: height
    property real seed: 0
    property bool reduced: false

    readonly property var at: ({ village: 0.3, tree: 2.6, enter: 3.0, hat: 4.6, lights: 6.0, toss: 9.2, star: 10.0, board: 10.7,
        takeoff: 12.0, back: 19.5, away: 26.5, landing: 27.0, landed: 29.8, walk: 30.2, found: 31.8, open: 33.4, card: 34.0, sit: 37.4, end: 40.0 })
    function clamp01(v) { return Math.max(0, Math.min(1, v)); }
    function seg(a, b) { return clamp01((t - a) / (b - a)); }
    function ease(k) { k = clamp01(k); return k * k * (3 - 2 * k); }
    function smooth(a, b) { return ease(seg(a, b)); }
    function back(k) { k = clamp01(k); const c = 1.70158; return 1 + (c + 1) * Math.pow(k - 1, 3) + c * Math.pow(k - 1, 2); }
    function lerp(a, b, k) { return a + (b - a) * k; }
    function inside(a, b) { return t >= a && t < b; }
    function hash(n) { const s = Math.sin(n * 127.1 + scene.seed * 3.9) * 43758.5453; return s - Math.floor(s); }
    // keyframes [[t, value]...] read linearly
    function track(keys, tt) {
        if (tt <= keys[0][0]) return keys[0][1];
        for (let i = 1; i < keys.length; i++)
            if (tt < keys[i][0]) return lerp(keys[i - 1][1], keys[i][1], (tt - keys[i - 1][0]) / (keys[i][0] - keys[i - 1][0]));
        return keys[keys.length - 1][1];
    }

    readonly property real sw: width
    readonly property real sh: height
    readonly property real gy: Math.min(floorY, sh) - sh * 0.05          // the snow line everyone stands on
    readonly property int ps: pixel * 3                                   // the dream Clawd is drawn three times his size
    readonly property int u: Math.max(1, Math.round(sh / 220))            // one scenery art pixel
    readonly property var anims: manifest ? manifest.animations : null
    readonly property string mono: typeof ThemeBackend !== "undefined" ? ThemeBackend.fontFamily : "monospace"

    // ── pixel art ───────────────────────────────────────────────────────────────────────────────────
    readonly property var palette: ({ g: "#1F6B4A", G: "#2E8F5E", w: "#F7F4FF", k: "#6B4226", y: "#FFD84A", o: "#FF8A2A", r: "#D9364A",
        R: "#8E1F30", q: "#FFC94D", e: "#1B1020", b: "#3C3566", B: "#2A2450", l: "#FFE7A0" })
    readonly property var duckArt: ["......yyy...", ".....yyyyy..", ".....yyeyyoo", ".....yyyyyo.", "y.....yyy...", "yy..yyyyyy..", "yyyyyyyyyyy.", "yyyyqqqyyyy.", ".yyyyqqyyy..", "..yyyyyyy..."]
    readonly property var sleighArt: ["qq....................", "q.q...................", "q.rr..................", "..rrr.............qqq.", "..rrrr...........qrrr.", "..rrrrrrrrrrrrrrrrrrr.", "..rrqqqqqqqqqqqqqqrrr.", "..RrrrrrrrrrrrrrrrrR..", "...RRRRRRRRRRRRRRRR...", ".....q..........q.....", "q....q..........q....q", ".qqqqqqqqqqqqqqqqqqqq."]
    readonly property var houseArt: ["..............kk....", "..........ww..kk....", ".........wwww.kk....", ".......wwwwwwwkk....", ".....wwwwbbwwwww....", "...wwwwbbbbbbwwww...", ".wwwwbbbbbbbbbbwwww.", "wwwbbbbbbbbbbbbbbwww", "..bbbbbbbbbbbbbbbb..", "..bbbbbbbbbbbbbbbb..", "..bbbbbbbbbbbBBBbb..", "..bbbbbbbbbbbBBBbb..", "..bbbbbbbbbbbBBBbb..", "..bbbbbbbbbbbBBBbb.."]
    readonly property var cardArt: [".rr...rr.", "rrrr.rrrr", "rrrrrrrrr", "rrrrrrrrr", ".rrrrrrr.", "..rrrrr..", "...rrr...", "....r...."]

    // one picture as runs of one colour
    component Art: Item {
        id: a
        property var rows: []
        property real cell: scene.u
        property bool flip: false
        readonly property var runs: {
            const out = [];
            for (let y = 0; y < rows.length; y++) {
                let x = 0;
                while (x < rows[y].length) {
                    const c = rows[y][x];
                    let n = 1;
                    while (x + n < rows[y].length && rows[y][x + n] === c) n++;
                    if (c !== ".") out.push([x, y, n, c]);
                    x += n;
                }
            }
            return out;
        }
        width: (rows.length ? rows[0].length : 0) * cell
        height: rows.length * cell
        transform: Scale { origin.x: a.width / 2; xScale: a.flip ? -1 : 1 }
        Repeater {
            model: a.runs
            delegate: Rectangle {
                required property var modelData
                x: modelData[0] * a.cell; y: modelData[1] * a.cell
                width: modelData[2] * a.cell; height: a.cell
                color: scene.palette[modelData[3]]
                antialiasing: false
            }
        }
    }

    // Clawd from one of his strips, feet at (fx, fy), with the Santa hat on his head (hatDrop: 0 worn, 1 far above)
    component Santa: Item {
        id: d
        property string clip: "idle"
        property real ft: 0
        property real fx: 0
        property real fy: 0
        property real cell: scene.ps
        property bool flip: false
        property bool hat: true
        property real hatDrop: 0
        readonly property var a: scene.anims ? scene.anims[clip] || scene.anims.idle : null
        readonly property int index: !a ? 0 : a.loop ? Math.floor(Math.max(0, ft) * a.fps) % a.frames : Math.min(a.frames - 1, Math.floor(Math.max(0, ft) * a.fps))
        readonly property var head: a && a.hat ? a.hat[index] : null
        width: 21 * cell; height: 14 * cell
        x: fx - width / 2
        y: fy - height
        Image {
            anchors.fill: parent
            source: d.a ? Qt.resolvedUrl("sprites/" + d.a.file) : ""
            sourceClipRect: Qt.rect(d.index * 21, 0, 21, 14)
            smooth: false
            mirror: d.flip
        }
        Image {
            visible: d.hat && !!d.head
            source: Qt.resolvedUrl("sprites/christmas-hat.png")
            width: 13 * d.cell; height: 8 * d.cell
            x: d.head ? (d.flip ? 21 - d.head[0] : d.head[0]) * d.cell - width / 2 : 0
            y: (d.head ? (d.head[1] + 1) * d.cell - height : 0) - d.hatDrop * scene.sh * 0.5
            rotation: d.hatDrop * 240
            smooth: false
            mirror: d.flip
        }
    }

    // ── the moon, then the snow hills and the village ───────────────────────────────────────────────
    readonly property real moonX: sw * 0.5
    readonly property real moonY: sh * 0.27
    readonly property real moonR: sh * 0.19
    readonly property real moonUp: smooth(18.0, 19.8) * (1 - smooth(26.4, 28.0))
    Rectangle {
        anchors.fill: parent
        opacity: scene.smooth(0, 1.5)
        gradient: Gradient {
            GradientStop { position: 0; color: "#E60B0A2A" }
            GradientStop { position: 0.7; color: "#CC1E1B52" }
            GradientStop { position: 1; color: "#CC3A2E6E" }
        }
    }
    Rectangle {
        width: scene.moonR * 2; height: width; radius: width / 2
        x: scene.moonX - width / 2; y: scene.moonY - height / 2 + (1 - scene.moonUp) * scene.sh * 0.08
        color: "#FFF3C9"
        opacity: scene.moonUp
        visible: opacity > 0
        layer.enabled: visible
        layer.effect: MultiEffect { shadowEnabled: true; shadowColor: "#FFE9A8"; shadowBlur: 1; shadowScale: 1.08; shadowOpacity: 0.9; shadowHorizontalOffset: 0; shadowVerticalOffset: 0; blurMax: 64; autoPaddingEnabled: true }
        Repeater {
            model: [[0.28, 0.3, 0.16], [0.62, 0.55, 0.22], [0.42, 0.72, 0.1], [0.68, 0.22, 0.09]]
            delegate: Rectangle {
                required property var modelData
                width: parent.width * modelData[2]; height: width; radius: width / 2
                x: parent.width * modelData[0]; y: parent.height * modelData[1]
                color: "#EBDCA6"
            }
        }
    }
    // two rows of rounded snow hills
    Repeater {
        model: [[0.1, 0.5, 0.11, "#6E6AA8"], [0.55, 0.7, 0.14, "#6E6AA8"], [0.95, 0.5, 0.1, "#6E6AA8"], [0.3, 0.8, 0.05, "#E9E8FA"], [0.85, 0.75, 0.06, "#E9E8FA"]]
        delegate: Rectangle {
            required property var modelData
            width: scene.sw * modelData[1]; height: scene.sh * modelData[2] * 2; radius: height / 2
            x: scene.sw * modelData[0] - width / 2
            y: scene.gy - height / 2 + (1 - scene.smooth(scene.at.village, scene.at.village + 1.4)) * scene.sh * 0.3
            color: modelData[3]
        }
    }
    Rectangle { y: scene.gy - scene.u; width: scene.sw; height: scene.sh - y; color: "#F2F1FF"; opacity: scene.smooth(scene.at.village, scene.at.village + 1.4) }

    // five houses: the sleigh drops a present down each chimney, then their window lights up
    readonly property var houseX: [0.30, 0.46, 0.63, 0.79, 0.93]
    readonly property var wishes: ["all tests green", "zero merge conflicts", "docs, up to date", "+1M context", "no more rate limits"]
    function dropAt(i) { return at.takeoff + (houseX[i] - 0.14) / 1.31 * (18.6 - at.takeoff); }
    Repeater {
        model: 5
        delegate: Item {
            id: house
            required property int index
            readonly property real cx: scene.sw * scene.houseX[index]
            readonly property real drop: scene.dropAt(index)
            readonly property real lit: scene.smooth(drop + 0.75, drop + 0.95)
            // they sink away while the tree has the stage, so the ending stays clear
            readonly property real up: scene.smooth(scene.at.takeoff - 1.2 + index * 0.1, scene.at.takeoff + index * 0.1) * (1 - scene.smooth(scene.at.landing, scene.at.landing + 1.0))
            opacity: up
            visible: up > 0
            Art {
                id: walls
                rows: scene.houseArt
                cell: scene.u * 2
                x: house.cx - width / 2
                y: scene.gy - height + (1 - house.up) * height
            }
            Rectangle {
                x: walls.x + walls.cell * 5; y: walls.y + walls.cell * 9; width: walls.cell * 4; height: walls.cell * 3
                color: house.lit > 0 ? "#FFD66B" : "#14102E"
                border.color: "#F7F4FF"; border.width: Math.max(1, scene.u / 2)
                Rectangle { anchors.centerIn: parent; width: parent.width * 2.4; height: parent.height * 2.4; radius: width / 2; color: "#FFD66B"; opacity: 0.18 * house.lit }
            }
            // the present falling from the sleigh into the chimney
            Rectangle {
                readonly property real k: scene.seg(house.drop, house.drop + 0.75)
                visible: k > 0 && k < 1
                width: scene.u * 8; height: width
                x: walls.x + walls.cell * 15 - width / 2
                y: scene.lerp(scene.sh * 0.32, walls.y, k * k)
                rotation: k * 270
                color: ["#D9364A", "#2E8F5E", "#4A7BE0", "#C45BD0", "#E8912A"][house.index]
                Rectangle { anchors.horizontalCenter: parent.horizontalCenter; width: parent.width * 0.22; height: parent.height; color: "#FFD84A" }
                Rectangle { anchors.verticalCenter: parent.verticalCenter; height: parent.height * 0.22; width: parent.width; color: "#FFD84A" }
            }
            Text {
                readonly property real k: scene.seg(house.drop + 0.75, house.drop + 3.0)
                visible: k > 0 && k < 1
                text: "✻ " + scene.wishes[house.index]
                x: Math.min(scene.sw - width, house.cx - width / 2)
                y: walls.y - scene.sh * (0.04 + 0.045 * (house.index % 2)) - k * scene.sh * 0.05
                color: "#FFE7A0"; style: Text.Outline; styleColor: "#1B1020"
                font.family: scene.mono; font.bold: true; font.pixelSize: Math.round(scene.sh * 0.026)
                scale: scene.back(Math.min(1, k * 6))
                opacity: 1 - scene.clamp01((k - 0.75) * 4)
            }
        }
    }

    // ── the tree ────────────────────────────────────────────────────────────────────────────────────
    // gone while the sleigh is out, back for the landing
    readonly property real treeShown: t < at.landing ? 1 - smooth(at.takeoff - 0.8, at.takeoff + 0.2) : smooth(at.landing + 0.4, at.landing + 1.6)
    readonly property real treeX: sw * 0.71
    readonly property real treeH: sh * 0.5
    readonly property real starY: gy - treeH - sh * 0.01
    Item {
        opacity: scene.treeShown
        visible: opacity > 0
        Rectangle { x: scene.treeX - width / 2; y: scene.gy - height; width: scene.treeH * 0.1; height: scene.treeH * 0.13 * scene.smooth(scene.at.tree, scene.at.tree + 0.3); color: "#6B4226" }
        // stepped tiers, each wider than the one above it, popping in from the bottom
        Repeater {
            model: 20
            delegate: Rectangle {
                required property int index                                  // 0 at the top
                readonly property real wide: (0.12 + 0.55 * ((index % 6) / 6) + 0.025 * index) * scene.treeH * 0.72
                readonly property real born: scene.at.tree + 0.2 + (19 - index) * 0.045
                width: wide * scene.back(scene.seg(born, born + 0.35))
                height: Math.ceil(scene.treeH * 0.88 / 20)
                x: scene.treeX - width / 2
                y: scene.gy - scene.treeH + index * scene.treeH * 0.88 / 20
                color: index % 6 === 5 ? "#175238" : index % 2 ? "#1F6B4A" : "#25774F"
                Rectangle { visible: parent.index % 6 === 5; width: parent.width * 0.18; height: scene.u * 2; color: "#E9E8FA" }
                Rectangle { visible: parent.index % 6 === 5; anchors.right: parent.right; width: parent.width * 0.12; height: scene.u * 2; color: "#E9E8FA" }
            }
        }
        // baubles lighting up one by one, then twinkling
        Repeater {
            model: [[-0.19, 0.82], [0.12, 0.8], [0.22, 0.84], [-0.05, 0.74], [0.1, 0.66], [-0.14, 0.6], [0.17, 0.56], [0.0, 0.52], [-0.09, 0.42], [0.11, 0.38], [-0.03, 0.28], [0.05, 0.2], [-0.04, 0.12]]
            delegate: Rectangle {
                id: bauble
                required property var modelData
                required property int index
                readonly property real on: scene.smooth(scene.at.lights + index * 0.22, scene.at.lights + index * 0.22 + 0.2)
                visible: scene.t >= scene.at.tree + 1.3
                readonly property color hue: ["#FF5A6A", "#FFD84A", "#6AD7FF", "#C49BFF", "#9BF08A"][index % 5]
                width: scene.treeH * 0.04; height: width; radius: width / 2
                x: scene.treeX + modelData[0] * scene.treeH - width / 2
                y: scene.gy - scene.treeH + modelData[1] * scene.treeH * 0.88
                color: on > 0 ? hue : "#12402C"
                scale: on > 0 && on < 1 ? 1 + 0.8 * Math.sin(Math.PI * on) : 1
                Rectangle {
                    anchors.centerIn: parent
                    width: parent.width * 3; height: width; radius: width / 2
                    color: bauble.hue
                    opacity: bauble.on * (scene.reduced ? 0.2 : 0.16 + 0.14 * Math.sin(scene.t * 3 + bauble.index * 2.3))
                }
            }
        }
        // the ✻ he throws: from his hands to the top, spinning
        Text {
            id: star
            readonly property real k: scene.seg(scene.at.toss, scene.at.star)
            visible: scene.t >= scene.at.toss
            text: "✻"
            x: scene.lerp(scene.sw * 0.5, scene.treeX, k) - width / 2
            y: scene.lerp(scene.gy - scene.ps * 8, scene.starY, scene.ease(k)) - Math.sin(Math.PI * k) * scene.sh * 0.12 - height / 2
            rotation: scene.t < scene.at.star ? k * 720 : 0
            color: "#FF9A6A"
            font.pixelSize: Math.round(scene.sh * 0.1)
            scale: scene.t < scene.at.star ? 1 : 1 + 0.5 * (1 - scene.smooth(scene.at.star, scene.at.star + 0.6)) + (scene.reduced ? 0 : 0.05 * Math.sin(scene.t * 4))
            layer.enabled: visible
            layer.effect: MultiEffect { shadowEnabled: true; shadowColor: "#FFB070"; shadowBlur: 1; shadowScale: 1.1; shadowOpacity: 1; shadowHorizontalOffset: 0; shadowVerticalOffset: 0; blurMax: 48; autoPaddingEnabled: true }
        }
        // the burst when it lands
        Repeater {
            model: 18
            delegate: Rectangle {
                required property int index
                readonly property real k: scene.seg(scene.at.star, scene.at.star + 0.9)
                readonly property real angle: index / 18 * 2 * Math.PI
                visible: k > 0 && k < 1
                width: scene.u * 3; height: width
                x: scene.treeX + Math.cos(angle) * scene.sh * 0.3 * Math.sqrt(k) - width / 2
                y: scene.starY + Math.sin(angle) * scene.sh * 0.3 * Math.sqrt(k) - height / 2
                color: index % 2 ? "#FFD84A" : "#FFFFFF"
                opacity: 1 - k
            }
        }
    }

    // ── the sleigh and its ducks ────────────────────────────────────────────────────────────────────
    // [x of the sleigh, y of its runners, heading] in screen fractions / px
    function sleighAt(tt) {
        const T = at;
        if (tt < T.back) return { x: sw * track([[T.takeoff, 0.14], [18.6, 1.45]], tt), y: lerp(gy, sh * 0.3, ease((tt - T.takeoff) / 1.4)), dir: 1 };
        if (tt < T.landing) return { x: sw * track([[T.back, 1.15], [T.away, -0.45]], tt), y: moonY + sh * 0.06 + Math.sin(tt * 1.7) * sh * 0.012, dir: -1 };
        const k = ease((tt - T.landing) / (T.landed - T.landing));
        return { x: sw * lerp(-0.45, 0.065, k), y: lerp(sh * 0.25, gy, k), dir: 1 };
    }
    readonly property var sleigh: sleighAt(t)
    readonly property bool aboard: t >= at.board && t < at.walk
    // against the moon everything turns into a silhouette
    readonly property real shade: moonUp * clamp01(1.6 - Math.abs(sleigh.x - sw * 0.1 - moonX) / (moonR * 1.8))
    Item {
        id: team
        anchors.fill: parent
        opacity: scene.smooth(scene.at.board - 0.4, scene.at.board)
        visible: opacity > 0
        layer.enabled: scene.shade > 0
        layer.effect: MultiEffect { brightness: -0.75 * scene.shade; saturation: -scene.shade }

        Repeater {
            model: 5
            delegate: Item {
                id: duck
                required property int index
                readonly property bool lead: index === 4
                readonly property var s: scene.sleighAt(scene.t)
                readonly property bool flying: s.y < scene.gy - scene.u * 4
                readonly property real cx: s.x + s.dir * (scene.u * 40 + index * scene.u * 21)
                readonly property real cy: s.y + (flying && !scene.reduced ? Math.sin(scene.t * 6 - index * 0.9) * scene.u * 6 : 0)
                // the rein back to the duck (or the sleigh) behind
                Rectangle {
                    x: duck.cx - (duck.s.dir > 0 ? width : 0); y: duck.cy - scene.u * 7
                    width: scene.u * 20; height: Math.max(1, scene.u)
                    color: "#C9A25A"
                }
                Art {
                    rows: scene.duckArt
                    cell: scene.u * 2
                    flip: duck.s.dir < 0
                    x: duck.cx - width / 2; y: duck.cy - height
                }
                Rectangle {
                    visible: duck.lead
                    width: scene.u * 5; height: width; radius: width / 2
                    x: duck.cx + duck.s.dir * scene.u * 12 - width / 2; y: duck.cy - scene.u * 15
                    color: "#FF2A3A"
                    Rectangle { anchors.centerIn: parent; width: parent.width * 4; height: width; radius: width / 2; color: "#FF2A3A"; opacity: 0.28 + (scene.reduced ? 0 : 0.14 * Math.sin(scene.t * 8)) }
                }
            }
        }
        Santa {
            visible: scene.aboard
            cell: Math.max(1, scene.u * 3)
            clip: scene.inside(scene.at.away - 4.2, scene.at.away - 1.8) ? "wave" : "idle"
            ft: scene.t - (scene.at.away - 4.2)
            flip: scene.sleigh.dir < 0
            fx: scene.sleigh.x - scene.sleigh.dir * scene.u * 4
            fy: scene.sleigh.y - scene.u * 10
        }
        Art {
            rows: scene.sleighArt
            cell: scene.u * 3
            flip: scene.sleigh.dir < 0
            x: scene.sleigh.x - width / 2; y: scene.sleigh.y - height
        }
    }
    // gold dust behind the runners
    Repeater {
        model: 30
        delegate: Rectangle {
            required property int index
            readonly property real age: ((scene.t * 1.5 + index / 30) % 1) * 0.9
            readonly property var s: scene.sleighAt(scene.t - age)
            visible: scene.inside(scene.at.takeoff + 1, scene.at.landed) && !scene.reduced && s.dir === scene.sleigh.dir
            width: scene.u * (2 + Math.round(scene.hash(index) * 2)); height: width
            x: s.x - s.dir * scene.u * 30
            y: s.y - scene.u * 6 + (scene.hash(index + 7) - 0.5) * scene.u * 20 + age * scene.sh * 0.05
            color: index % 3 ? "#FFD84A" : "#FFFFFF"
            opacity: 1 - age / 0.9
        }
    }
    Text {
        text: "ho ho ho"
        readonly property real k: scene.seg(22.2, 24.8)
        visible: k > 0 && k < 1
        x: scene.moonX - width / 2; y: scene.moonY + scene.moonR + scene.sh * 0.04
        color: "#FFF3C9"; style: Text.Outline; styleColor: "#1B1020"
        font.family: scene.mono; font.bold: true; font.pixelSize: Math.round(scene.sh * 0.055)
        scale: scene.back(Math.min(1, k * 5))
        opacity: 1 - scene.clamp01((k - 0.75) * 4)
    }

    // ── Clawd on the ground: decorating before the flight, the last present after it ─────────────────
    function clawdAt(tt) {
        const T = at;
        if (tt < T.hat - 0.2) return { x: lerp(-sw * 0.08, sw * 0.5, clamp01((tt - T.enter) / 1.4)), clip: "walk", ft: tt * 1.6 };
        if (tt < T.hat + 0.5) return { x: sw * 0.5, clip: "look_up", ft: tt - T.hat };
        if (tt < T.toss - 0.4) return { x: sw * 0.5, clip: tt < T.lights ? "happy" : "vibe", ft: tt - T.hat - 0.5 };
        if (tt < T.star) return { x: sw * 0.5, clip: "hop", ft: tt - T.toss + 0.25 };
        if (tt < T.board) return { x: sw * 0.5, clip: "celebrate", ft: tt - T.star };
        if (tt < T.found) return { x: lerp(sw * 0.12, sw * 0.49, clamp01((tt - T.walk) / (T.found - T.walk))), clip: "walk", ft: tt * 1.6 };
        if (tt < T.open) return { x: sw * 0.49, clip: tt < T.found + 0.8 ? "startled" : "look_around", ft: tt - T.found };
        if (tt < T.card + 0.6) return { x: sw * 0.49, clip: "idle", ft: tt };
        if (tt < T.sit) return { x: sw * 0.49, clip: "happy", ft: (tt - T.card - 0.6) % 1.2 };
        return { x: sw * 0.49, clip: "sit", ft: tt - T.sit };
    }
    readonly property var me: clawdAt(t)
    Santa {
        visible: scene.t >= scene.at.enter && !scene.aboard
        clip: scene.me.clip
        ft: scene.me.ft
        fx: scene.me.x
        fy: scene.gy
        hat: scene.t >= scene.at.hat - 0.7
        hatDrop: 1 - Math.pow(scene.seg(scene.at.hat - 0.7, scene.at.hat), 2)
    }

    // the last present: his name on the tag
    readonly property real giftX: sw * 0.59
    Item {
        visible: scene.t >= scene.at.landing + 1.4
        opacity: scene.smooth(scene.at.landing + 1.4, scene.at.landing + 2.0)
        readonly property real side: scene.sh * 0.1
        readonly property real shake: scene.reduced ? 0 : Math.sin(scene.t * 34) * scene.u * 2 * scene.seg(scene.at.open - 0.8, scene.at.open) * (scene.t < scene.at.open ? 1 : 0)
        Rectangle {
            x: scene.giftX - width / 2 + parent.shake; y: scene.gy - height
            width: parent.side; height: parent.side * 0.8
            color: "#D9364A"
            Rectangle { anchors.horizontalCenter: parent.horizontalCenter; width: parent.width * 0.18; height: parent.height; color: "#FFD84A" }
        }
        // the lid, with its bow: it flies off
        Item {
            readonly property real k: scene.seg(scene.at.open, scene.at.open + 0.9)
            x: scene.giftX + parent.shake + k * scene.sw * 0.07
            y: scene.gy - parent.side * 0.8 - Math.sin(Math.PI * k * 0.85) * scene.sh * 0.2
            rotation: k * 200
            opacity: 1 - scene.clamp01((k - 0.6) * 2.5)
            Rectangle { x: -width / 2; y: -height; width: scene.sh * 0.115; height: scene.sh * 0.024; color: "#B8283C" }
            Rectangle { x: -width; y: -height - scene.sh * 0.022; width: scene.sh * 0.025; height: scene.sh * 0.022; radius: height / 2; color: "#FFD84A" }
            Rectangle { y: -height - scene.sh * 0.022; width: scene.sh * 0.025; height: scene.sh * 0.022; radius: height / 2; color: "#FFD84A" }
        }
    }
    Text {
        readonly property real k: scene.seg(scene.at.found, scene.at.found + 0.3) * (1 - scene.seg(scene.at.open - 0.1, scene.at.open))
        visible: k > 0
        text: "to: clawd ♥"
        x: scene.giftX - width / 2; y: scene.gy - scene.sh * 0.16
        color: "#1B1020"
        font.family: scene.mono; font.bold: true; font.pixelSize: Math.round(scene.sh * 0.024)
        scale: scene.back(k)
        Rectangle { z: -1; anchors.fill: parent; anchors.margins: -scene.u * 4; radius: scene.u * 3; color: "#FFF3C9" }
    }
    // the card rising out of the box
    Rectangle {
        id: card
        readonly property real k: scene.seg(scene.at.card, scene.at.card + 0.8)
        readonly property real gone: scene.smooth(scene.at.sit + 0.6, scene.at.sit + 1.4)
        visible: k > 0 && gone < 1
        width: Math.max(thanks.implicitWidth, from.implicitWidth) + scene.sh * 0.1
        height: scene.sh * 0.25
        x: scene.lerp(scene.giftX, scene.sw * 0.5, scene.ease(k)) - width / 2
        y: scene.lerp(scene.gy - scene.sh * 0.1, scene.sh * 0.22, scene.ease(k))
        scale: 0.15 + 0.85 * scene.back(k)
        rotation: -3
        opacity: 1 - gone
        radius: scene.u * 5
        color: "#FFF8E7"
        border.color: "#D9364A"; border.width: Math.max(2, scene.u * 2)
        Art { rows: scene.cardArt; cell: Math.max(1, scene.u * 3); anchors.horizontalCenter: parent.horizontalCenter; y: card.height * 0.1 }
        Text { id: thanks; anchors.horizontalCenter: parent.horizontalCenter; y: card.height * 0.5; text: "thank you for this year."
            color: "#1B1020"; font.family: scene.mono; font.bold: true; font.pixelSize: Math.round(scene.sh * 0.032) }
        Text { id: from; anchors.horizontalCenter: parent.horizontalCenter; y: card.height * 0.73; text: "— your human"
            color: "#8E1F30"; font.family: scene.mono; font.italic: true; font.pixelSize: Math.round(scene.sh * 0.024) }
    }
    // hearts floating up from him
    Repeater {
        model: 9
        delegate: Text {
            required property int index
            readonly property real born: scene.at.card + 0.7 + index * 0.4
            readonly property real k: scene.seg(born, born + 1.8)
            visible: k > 0 && k < 1
            text: "♥"
            x: scene.me.x + (scene.hash(index) - 0.5) * scene.ps * 18 + Math.sin(k * 7 + index) * scene.u * 6
            y: scene.gy - scene.ps * 9 - k * scene.sh * 0.2
            color: index % 2 ? "#EC5B86" : "#FF8FA8"
            font.pixelSize: Math.round(scene.sh * (0.025 + 0.02 * scene.hash(index + 4)))
            opacity: 1 - k
        }
    }

    // ── titles ──────────────────────────────────────────────────────────────────────────────────────
    Column {
        readonly property real k: scene.smooth(0.8, 1.5) * (1 - scene.smooth(2.6, 3.2))
        visible: k > 0
        opacity: k
        x: scene.sw / 2 - width / 2; y: scene.sh * 0.3
        spacing: scene.u * 4
        Text { anchors.horizontalCenter: parent.horizontalCenter; text: "✻ silent night ✻"; color: "#FFF3C9"; style: Text.Outline; styleColor: "#1B1020"
            font.family: scene.mono; font.bold: true; font.pixelSize: Math.round(scene.sh * 0.07) }
        Text { anchors.horizontalCenter: parent.horizontalCenter; text: "all is calm, all is compiled"; color: "#C9C4F5"
            font.family: scene.mono; font.pixelSize: Math.round(scene.sh * 0.028) }
    }
    Text {
        readonly property real k: scene.smooth(38.0, 38.7)
        visible: k > 0
        opacity: k
        text: "merry christmas"
        x: scene.sw / 2 - width / 2; y: scene.sh * 0.18
        color: "#FFF3C9"; style: Text.Outline; styleColor: "#8E1F30"
        font.family: scene.mono; font.bold: true; font.pixelSize: Math.round(scene.sh * 0.075)
    }

    // ── snow, over everything ───────────────────────────────────────────────────────────────────────
    Repeater {
        model: scene.reduced ? 40 : 110
        delegate: Rectangle {
            required property int index
            readonly property real near: scene.hash(index + 5)
            readonly property real fall: (scene.t * (0.05 + 0.09 * near) + scene.hash(index)) % 1
            width: scene.u * (1 + Math.round(near * 2)); height: width
            x: scene.sw * scene.hash(index + 50) + (scene.reduced ? 0 : Math.sin(scene.t * (0.6 + near) + index) * scene.sw * 0.015)
            y: fall * scene.sh
            color: "#FFFFFF"
            opacity: (0.35 + 0.55 * near) * scene.smooth(0.2, 1.8)
        }
    }
}
