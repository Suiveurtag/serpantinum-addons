import QtQuick
import QtQuick.Effects
import "../"

// The dream "Pirate token" (Fortnite Treasure Hunters, Nov 2026: the Pirate Shop token, 1 chest in 137,500, two weeks of
// free Item Shop). A pure function of t (58 s), hosted by ClawdDream (iris, stars, vignette); the pictures are
// sprites/pirate_*.png (manifest.pirate), Clawd is drawn from his own strips, his "skins" by tint.frag.
// 0-2.2 the season's logo; 2.2-12.5 the grind: Plundarrgh dragged along on a ball and chain, six chests, six
// "YOU FOUND..." popups; 12.5-16 the "LISTEN UP." meme, then "ahh almost... almost"; 16-22.8 Captain's Day: Sir Oscar
// the Second drops in, one-taps a chest, Plundarrgh turns cursed with jealousy and puts up a wanted poster, Oscar's
// own "LISTEN UP."; 22.8-31.9 he watches motivation TikToks (We will succeed / 24 hours no sleep / carry the chests);
// 31.9-37 Treasure Hour, 10x, locked in; 37-42.5 chest #196,880: the token, fireworks, Victory Royale, the crown;
// 42.5-48 he runs all over the screen; 48-54.5 the Item Shop, everything free, new skins; 54.5-58 it all goes grey,
// "YOU FOUND NOTHING!", "...it was a dream." Then the pet wakes him up crying (registry: wake).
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

    readonly property var at: ({ logo: 0.4, grind: 2.2, listen: 12.5, almost: 14.9, captain: 16.0, drop: 17.0, land: 17.6, bonk: 18.45,
        jealous: 19.2, poster: 20.2, listen2: 21.4, tiktok: 22.8, clip1: 23.6, swipe1: 27.0, swipe2: 29.4, phoneOut: 31.4,
        hour: 31.9, chest: 37.0, open: 39.2, run: 42.5, shop: 48.0, owned: 49.0, skins: 51.5, wake: 54.5, nothing: 55.3, end: 58.0 })
    function clamp01(v) { return Math.max(0, Math.min(1, v)); }
    function seg(a, b) { return clamp01((t - a) / (b - a)); }
    function segAt(a, b, tt) { return clamp01((tt - a) / (b - a)); }
    function ease(k) { k = clamp01(k); return k * k * (3 - 2 * k); }
    function smooth(a, b) { return ease(seg(a, b)); }
    function back(k) { k = clamp01(k); const c = 1.70158; return 1 + (c + 1) * Math.pow(k - 1, 3) + c * Math.pow(k - 1, 2); }
    function pop(a, d) { return back(seg(a, a + (d || 0.35))); }
    function inside(a, b) { return t >= a && t < b; }
    function lerp(a, b, k) { return a + (b - a) * k; }
    function hash(n) { const s = Math.sin(n * 127.1 + scene.seed * 5.7) * 43758.5453; return s - Math.floor(s); }
    function fmt(n) { return String(Math.floor(n)).replace(/\B(?=(\d{3})+(?!\d))/g, ","); }
    // keyframes [[t, value]...] read linearly
    function track(keys, tt) {
        if (tt <= keys[0][0]) return keys[0][1];
        for (let i = 1; i < keys.length; i++)
            if (tt < keys[i][0]) return lerp(keys[i - 1][1], keys[i][1], (tt - keys[i - 1][0]) / (keys[i][0] - keys[i - 1][0]));
        return keys[keys.length - 1][1];
    }

    readonly property real sw: width
    readonly property real sh: height
    readonly property real gy: Math.min(floorY, sh) - sh * 0.07          // the dream's ground line
    readonly property int ps: pixel * 3                                   // the dream Clawd is drawn three times his size
    readonly property var anims: manifest ? manifest.animations : null
    readonly property var pics: manifest ? manifest.pirate : null
    readonly property string mono: typeof ThemeBackend !== "undefined" ? ThemeBackend.fontFamily : "monospace"
    readonly property string heavy: "Inter Display"
    readonly property int frame: Math.floor(t * 24)
    readonly property real shakeX: reduced ? 0 : (hash(frame) - 0.5) * 2
    readonly property real shakeY: reduced ? 0 : (hash(frame + 77) - 0.5) * 2

    // ── the chest counter (Typical Gamer's 196,880) ──────────────────────────────────────────────────
    function chests(tt) {
        return Math.floor(track([[2.2, 0], [12.4, 64987], [15.0, 65000], [22.8, 97213], [31.9, 131044], [36.9, 196879], [39.2, 196880]], tt));
    }

    // ── where everyone is: {x: feet centre, y: feet, clip, ft: the clip's clock, flip, ...} ───────────
    readonly property var chestX: [0.16, 0.30, 0.44, 0.58, 0.72, 0.86]
    readonly property real chestFirst: at.grind + 0.7
    readonly property real chestStep: 1.55
    function chestOpenAt(i) { return chestFirst + i * chestStep + 0.3; }
    function grindStand(i) { return sw * chestX[i] - sw * 0.08; }
    function grindPos(tt) {
        if (tt < chestFirst) return { x: lerp(-sw * 0.1, grindStand(0), ease(segAt(at.grind, chestFirst, tt))), clip: "walk", ft: tt * 1.6 };
        const i = Math.min(5, Math.floor((tt - chestFirst) / chestStep)), local = tt - chestFirst - i * chestStep;
        if (i === 5 && local > 1.3) return { x: grindStand(5), clip: "sweat", ft: local };
        if (local < 0.6 || i === 5) return { x: grindStand(i), clip: "search_4", ft: local };
        return { x: lerp(grindStand(i), grindStand(i + 1), ease((local - 0.6) / (chestStep - 0.6))), clip: "walk", ft: tt * 1.6 };
    }
    readonly property real runA0: 0
    function runPos(tt) {
        const u = Math.max(0, tt - at.run), a = u * 1.25;
        const px = sw * (0.5 + 0.38 * Math.sin(a - 0.38)), py = sh * (0.62 - 0.24 * Math.sin(2 * a));
        const k = ease(clamp01(u / 0.5));
        const hop = reduced ? 0 : Math.abs(Math.sin(u * 9)) * sh * 0.035;
        const dx = Math.cos(a - 0.38);
        return { x: lerp(sw * 0.36, px, k), y: lerp(gy, py, k) - hop * k, clip: u > 2.3 && u < 2.9 ? "twirl" : "walk", ft: u > 2.3 && u < 2.9 ? u - 2.3 : tt * 3, flip: dx < 0 };
    }
    readonly property var skins: [
        { name: "GOLD CLAWD", color: "#F2C14E", mode: 4, clip: "dance" },
        { name: "CURSED CLAWD", color: "#3E3150", mode: 0, clip: "breakdance" },
        { name: "FORTUNE CLAWD", color: "#D9364A", mode: 1, clip: "twirl" },
        { name: "GALAXY CLAWD", color: "#5B3FD6", mode: 5, clip: "vibe" }
    ]
    readonly property int skinIndex: t < at.skins ? -1 : Math.min(3, Math.floor((t - at.skins) / 0.75))
    readonly property real pedestalX: sw * 0.19
    readonly property real pedestalY: gy - sh * 0.06
    function clawdAt(tt) {
        const T = at;
        if (tt < T.grind) return { x: -sw, y: gy, clip: "idle", ft: 0 };
        if (tt < T.almost) { const g = grindPos(Math.min(tt, T.listen)); return { x: g.x, y: gy, clip: g.clip, ft: g.ft }; }
        if (tt < T.captain) return { x: sw * 0.40, y: gy, clip: tt < T.almost + 0.3 ? "search_4" : "sad", ft: tt - T.almost - 0.3 };
        if (tt < T.land) return { x: sw * 0.40, y: gy, clip: "look_up", ft: tt - T.captain };
        if (tt < T.jealous) return { x: sw * 0.40, y: gy, clip: "happy", ft: tt - T.land };
        if (tt < T.tiktok) return { x: sw * 0.40, y: gy, clip: "idle", ft: tt };
        if (tt < T.phoneOut) return { x: phoneX - sw * 0.2, y: gy, clip: tt < T.swipe2 + 0.3 ? "sit" : "startled", ft: tt < T.swipe2 + 0.3 ? tt : tt - T.swipe2 - 0.3 };
        if (tt < T.hour) return { x: lerp(phoneX - sw * 0.2, sw * 0.36, ease(segAt(T.phoneOut, T.hour, tt))), y: gy, clip: "hop", ft: tt - T.phoneOut };
        if (tt < T.chest) return { x: sw * 0.36, y: gy, clip: "walk", ft: tt * 2.4, band: true };
        if (tt < T.open) return { x: sw * 0.36, y: gy, clip: "alert", ft: tt, band: true };
        if (tt < T.run) return { x: sw * 0.36, y: gy, clip: "celebrate", ft: (tt - T.open) % 0.8, band: true };
        if (tt < T.shop) { const r = runPos(tt); return { x: r.x, y: r.y, clip: r.clip, ft: r.ft, flip: r.flip, band: true }; }
        if (tt < T.wake) {
            const s = skinIndex >= 0 ? skins[skinIndex] : null;
            return { x: pedestalX, y: pedestalY, clip: s ? s.clip : "idle", ft: s ? tt - T.skins - skinIndex * 0.75 : tt, skin: s ? s.mode : -1, skinColor: s ? s.color : "#D97757" };
        }
        const last = skins[3];
        return { x: pedestalX, y: pedestalY, clip: tt < T.nothing ? "startled" : tt < 56.3 ? "look_around" : "sleep", ft: tt < T.nothing ? tt - T.wake : tt < 56.3 ? tt - T.nothing : tt - 56.3,
            skin: tt < T.nothing ? last.mode : -1, skinColor: last.color };
    }
    readonly property var me: clawdAt(t)
    readonly property bool crowned: t >= 41.9 && t < at.shop

    readonly property real spriteH: sh * 0.2
    function plundAt(tt) {
        const T = at;
        if (tt < T.grind || tt >= T.tiktok && tt < T.run || tt >= T.shop) return { x: -sw, y: gy, pic: "plundarrgh", on: false };
        if (tt < T.almost) {
            const g = grindPos(Math.max(T.grind, Math.min(tt, T.listen) - 0.35)), moving = g.clip === "walk";
            return { x: g.x - sw * 0.125, y: gy - (moving && !reduced ? Math.abs(Math.sin(tt * 9)) * sh * 0.012 : 0), rot: moving ? Math.sin(tt * 9) * 5 : Math.sin(tt * 2) * 2,
                pic: "plundarrgh", on: true, chained: true, sweat: true };
        }
        if (tt < T.jealous) return { x: sw * 0.24, y: gy, rot: Math.sin(tt * 2) * 2, pic: "plundarrgh", on: true, chained: tt < T.bonk - 0.25, sweat: tt < T.captain };
        if (tt < T.tiktok) {
            const fury = segAt(T.jealous, T.jealous + 1.0, tt);
            return { x: sw * 0.13, y: gy, rot: (reduced ? 0 : (hash(Math.floor(tt * 30)) - 0.5) * 8 * fury), pic: "plundarrgh_cursed", cursed: ease(segAt(T.jealous, T.jealous + 0.5, tt)), on: true };
        }
        // the run: forgiven, freed, bouncing in the bottom-left corner
        return { x: sw * 0.1, y: gy - Math.abs(Math.sin((tt - T.run) * 6)) * sh * 0.06, rot: Math.sin(tt * 6) * 8, pic: "plundarrgh", on: true };
    }
    readonly property var plund: plundAt(t)
    function oscarAt(tt) {
        const T = at;
        if (tt < T.drop || tt >= T.tiktok && tt < T.hour || tt >= T.shop) return { x: -sw, y: gy, on: false };
        if (tt < T.land) { const k = segAt(T.drop, T.land, tt); return { x: sw * 0.56, y: lerp(-spriteH, gy, k * k), rot: 0, on: true }; }
        if (tt < T.jealous) {
            const walk = ease(segAt(T.land + 0.2, T.bonk - 0.3, tt));
            const swing = tt < T.bonk - 0.3 ? 0 : tt < T.bonk ? -30 * ease(segAt(T.bonk - 0.3, T.bonk - 0.05, tt)) : -30 + 50 * ease(segAt(T.bonk - 0.05, T.bonk + 0.08, tt)) - 20 * ease(segAt(T.bonk + 0.1, T.bonk + 0.5, tt));
            return { x: lerp(sw * 0.56, sw * 0.62, walk), y: gy - (tt < T.land + 0.25 ? Math.sin(Math.PI * segAt(T.land, T.land + 0.25, tt)) * sh * 0.03 : 0), rot: swing, on: true };
        }
        if (tt < T.tiktok) return { x: sw * 0.62, y: gy, rot: Math.sin(tt * 2.2) * 3, on: true };
        if (tt < T.chest) { const p = ((tt - T.hour) % 0.42) / 0.42; return { x: sw * 0.47, y: gy, rot: -28 + 48 * Math.sin(Math.PI * Math.min(1, p * 1.6)), on: true }; }
        if (tt < T.run) return { x: sw * 0.84, y: gy, rot: Math.sin(tt * 3) * 4, on: true };
        return { x: sw * 0.9, y: gy - Math.abs(Math.sin((tt - T.run) * 6 + 1.4)) * sh * 0.06, rot: -Math.sin(tt * 6) * 8, on: true };
    }
    readonly property var oscar: oscarAt(t)

    // ── building blocks ─────────────────────────────────────────────────────────────────────────────
    // Clawd from one of his strips, feet at (fx, fy); skin >= 0 recolours his body with tint.frag (that mode, skinColor)
    component Dude: Item {
        id: d
        property string clip: "idle"
        property real ft: 0
        property real fx: 0
        property real fy: 0
        property int cell: scene.ps
        property bool flip: false
        property real skin: -1
        property color skinColor: "#D97757"
        readonly property var a: scene.anims ? scene.anims[clip] || scene.anims.idle : null
        readonly property int fw: a && a.w ? a.w : 21
        readonly property int fh: a && a.h ? a.h : 14
        readonly property int index: !a ? 0 : a.loop ? Math.floor(Math.max(0, ft) * a.fps) % a.frames : Math.min(a.frames - 1, Math.floor(Math.max(0, ft) * a.fps))
        width: fw * cell; height: fh * cell
        x: fx - width / 2
        y: fy - height
        Image {
            anchors.fill: parent
            source: d.a ? Qt.resolvedUrl("sprites/" + d.a.file) : ""
            sourceClipRect: Qt.rect(d.index * d.fw, 0, d.fw, d.fh)
            smooth: false
            mirror: d.flip
            layer.enabled: d.skin >= 0
            layer.smooth: false
            layer.effect: ShaderEffect {
                property color uColor: d.skinColor
                property real uMode: d.skin
                property real uTime: scene.t
                property size uGrid: Qt.size(d.fw, d.fh)
                fragmentShader: "shaders/tint.frag.qsb"
            }
        }
    }
    // one of the season's pictures, `size` px tall, centred on (cx, cy)
    component Pic: Image {
        property string name: ""
        property real size: 100
        property real cx: 0
        property real cy: 0
        readonly property var p: scene.pics ? scene.pics[name] : null
        source: p ? Qt.resolvedUrl("sprites/" + p.file) : ""
        height: size
        width: p ? size * p.w / p.h : size
        x: cx - width / 2
        y: cy - height / 2
        smooth: true
        mipmap: true
    }
    // impact-font meme caption
    component Meme: Text {
        color: "white"
        style: Text.Outline
        styleColor: "black"
        font.family: scene.heavy
        font.weight: Font.Black
        horizontalAlignment: Text.AlignHCenter
        wrapMode: Text.WordWrap
    }
    // a speech bubble pointing down at (px, py)
    component Say: Item {
        id: b
        property string text: ""
        property real px: 0
        property real py: 0
        property real k: 0
        visible: k > 0
        width: label.implicitWidth + scene.pixel * 6
        height: label.implicitHeight + scene.pixel * 4
        x: px - width / 2
        y: py - height - scene.pixel * 4
        scale: scene.back(k)
        transformOrigin: Item.Bottom
        Rectangle { anchors.fill: parent; radius: scene.pixel * 2; color: "#FFFDF4"; border.color: "#1B1020"; border.width: Math.max(2, scene.pixel / 2) }
        Rectangle { width: scene.pixel * 3; height: width; rotation: 45; color: "#FFFDF4"; x: b.width / 2 - width / 2; y: b.height - width / 2 - 1 }
        Text { id: label; anchors.centerIn: parent; text: b.text; color: "#1B1020"; font.family: scene.mono; font.bold: true; font.pixelSize: Math.round(scene.sh * 0.026) }
    }

    // ── everything that goes grey when he wakes up ──────────────────────────────────────────────────
    Item {
        id: world
        anchors.fill: parent
        x: scene.inside(scene.at.wake, scene.at.nothing + 0.4) ? scene.shakeX * scene.pixel * 3 : 0
        layer.enabled: scene.t >= scene.at.wake - 0.1
        layer.effect: MultiEffect {

            saturation: -scene.smooth(scene.at.wake, scene.at.nothing)
            brightness: -0.3 * scene.smooth(scene.at.wake, 56.2)
        }

        // the island behind the dream
        Pic {
            name: "beach"
            readonly property real cover: Math.max(scene.sw / (p ? p.w : 1), scene.sh / (p ? p.h : 1))
            size: (p ? p.h : 1) * cover * (1.04 + 0.04 * scene.seg(0, scene.at.end))
            cx: scene.sw / 2; cy: scene.sh / 2
            opacity: 0.78 * scene.smooth(0.2, 1.6)
        }
        Rectangle { anchors.fill: parent; color: "#120A2A"; opacity: 0.25 + 0.5 * scene.smooth(scene.at.tiktok, scene.at.tiktok + 0.6) * (1 - scene.smooth(scene.at.hour, scene.at.hour + 0.5)) }

        // the season's logo
        Pic {
            name: "logo"
            size: scene.sh * 0.17
            cx: scene.sw / 2; cy: scene.sh * 0.3 - scene.sh * 0.03 * scene.seg(scene.at.logo, scene.at.grind)
            opacity: scene.smooth(scene.at.logo, scene.at.logo + 0.6) * (1 - scene.smooth(scene.at.grind - 0.3, scene.at.grind + 0.2))
            scale: 0.9 + 0.1 * scene.back(scene.seg(scene.at.logo, scene.at.logo + 0.6))
        }
        Meme {
            text: "1 CHEST IN 137,500"
            x: scene.sw / 2 - width / 2; y: scene.sh * 0.42
            font.pixelSize: Math.round(scene.sh * 0.035)
            color: "#FFE27A"
            opacity: scene.smooth(1.0, 1.4) * (1 - scene.smooth(scene.at.grind - 0.3, scene.at.grind + 0.2))
        }

        // ── act I: the grind ──
        Repeater {
            model: 6
            delegate: Item {
                required property int index
                readonly property real openAt: scene.chestOpenAt(index)
                readonly property real looted: scene.seg(openAt + 0.9, openAt + 1.3)
                visible: scene.inside(scene.at.grind, scene.at.almost)
                Pic {
                    name: ["chest_silver", "chest_sprite", "chest", "chest_silver", "chest_sprite", "chest"][index]
                    size: scene.sh * 0.15
                    cx: scene.sw * scene.chestX[index]; cy: scene.gy - height / 2
                    opacity: scene.smooth(scene.at.grind + index * 0.08, scene.at.grind + index * 0.08 + 0.4) * (1 - 0.6 * parent.looted)
                    scale: scene.t < parent.openAt ? 1 : 1 + 0.18 * Math.sin(Math.PI * scene.seg(parent.openAt, parent.openAt + 0.25))
                    transformOrigin: Item.Bottom
                }
            }
        }
        // the ball and chain, then Plundarrgh, sweating
        Pic {
            id: ball
            name: "cannonball"
            readonly property real bx: (scene.t < scene.at.listen ? scene.plundAt(scene.t - 0.35).x : scene.plund.x) - scene.sw * 0.075
            visible: !!scene.plund.chained
            size: scene.sh * 0.05
            cx: bx; cy: scene.gy - height / 2
            rotation: -bx * 0.6
        }
        Repeater {
            model: 10
            delegate: Rectangle {
                required property int index
                readonly property real k: (index + 0.5) / 10
                readonly property real x0: scene.plund.x - scene.spriteH * 0.18
                readonly property real y0: scene.gy - scene.spriteH * 0.12
                readonly property real x1: ball.cx + ball.width * 0.3
                readonly property real y1: scene.gy - ball.height * 0.5
                visible: !!scene.plund.chained
                width: Math.max(3, scene.pixel * 1.2); height: width * 0.7
                radius: height / 2
                color: "transparent"
                border.color: index % 2 ? "#9AA0A8" : "#6B7078"
                border.width: Math.max(1, scene.pixel / 3)
                x: lerpX - width / 2
                y: lerpY - height / 2
                readonly property real lerpX: x0 + (x1 - x0) * k
                readonly property real lerpY: y0 + (y1 - y0) * k + Math.sin(Math.PI * k) * scene.sh * 0.012
            }
        }
        Item {
            id: plundarrgh
            visible: scene.plund.on
            width: base.width; height: base.height
            x: scene.plund.x - width / 2; y: scene.plund.y - height
            rotation: scene.plund.rot || 0
            transformOrigin: Item.Bottom
            Pic { id: base; name: "plundarrgh"; size: scene.spriteH; cx: width / 2; cy: height / 2; opacity: 1 - (scene.plund.cursed || 0) }
            Pic { name: "plundarrgh_cursed"; size: scene.spriteH; cx: base.width / 2; cy: base.height / 2; opacity: scene.plund.cursed || 0
                layer.enabled: opacity > 0
                layer.effect: MultiEffect { shadowEnabled: true; shadowColor: "#FF2A1A"; shadowBlur: 1; shadowOpacity: 0.7 + 0.3 * Math.sin(scene.t * 12); shadowHorizontalOffset: 0; shadowVerticalOffset: 0; blurMax: 32; autoPaddingEnabled: true } }
            Repeater {
                model: 3
                delegate: Rectangle {
                    required property int index
                    readonly property real ph: (scene.t * 1.6 + index / 3) % 1
                    visible: !!scene.plund.sweat
                    width: Math.max(3, scene.pixel); height: width * 1.6; radius: width / 2
                    color: "#8FD3FF"
                    x: base.width * (index === 1 ? 0.92 : 0.05 + 0.04 * index) + (index === 1 ? 1 : -1) * ph * scene.pixel * 3
                    y: base.height * 0.12 + ph * base.height * 0.35
                    opacity: 1 - ph
                }
            }
        }
        Text {
            visible: scene.inside(4.2, scene.at.listen)
            text: "UNPAID · HOUR 80"
            x: scene.plund.x - width / 2; y: scene.plund.y - scene.spriteH - height - scene.pixel * 2
            color: "#FFD5D0"; style: Text.Outline; styleColor: "#3A0A0A"
            font.family: scene.mono; font.bold: true; font.pixelSize: Math.round(scene.sh * 0.018)
            opacity: scene.smooth(4.2, 4.6)
        }
        Repeater {
            model: 6
            delegate: Pic {
                required property int index
                readonly property real openAt: scene.chestOpenAt(index)
                readonly property real k: scene.seg(openAt + 0.05, openAt + 1.35)
                name: ["found_nothing", "found_gizmo", "found_nothing", "found_loading", "found_jam", "found_nothing"][index]
                visible: k > 0 && k < 1
                size: scene.sh * 0.2
                cx: scene.sw * scene.chestX[index]
                cy: scene.gy - scene.sh * 0.3 - scene.sh * 0.06 * scene.ease(k)
                scale: scene.back(Math.min(1, k * 5))
                opacity: 1 - scene.seg(openAt + 1.0, openAt + 1.35)
            }
        }
        Say { text: "open. the. chests."; px: scene.me.x; py: scene.gy - scene.ps * 11; k: scene.seg(3.3, 3.5) * (1 - scene.seg(4.9, 5.0)) }
        Say { text: "arrgh... my back..."; px: scene.plund.x; py: scene.plund.y - scene.spriteH - scene.sh * 0.03; k: scene.seg(5.5, 5.7) * (1 - scene.seg(7.0, 7.1)) }
        Say { text: "back to work."; px: scene.me.x; py: scene.gy - scene.ps * 11; k: scene.seg(7.9, 8.1) * (1 - scene.seg(9.3, 9.4)) }
        Say { text: "i haven't seen the sun in 3 weeks"; px: scene.plund.x + scene.sw * 0.04; py: scene.plund.y - scene.spriteH - scene.sh * 0.03; k: scene.seg(9.6, 9.8) * (1 - scene.seg(11.2, 11.3)) }
        Say { text: "dig."; px: scene.me.x; py: scene.gy - scene.ps * 11; k: scene.seg(11.5, 11.65) * (1 - scene.seg(12.4, 12.5)) }

        // ── act II: Captain's Day ──
        Pic {
            name: "chest"
            readonly property real bonked: scene.seg(scene.at.bonk, scene.at.bonk + 0.35)
            visible: scene.inside(scene.at.captain, scene.at.bonk + 0.35)
            size: scene.sh * 0.12
            cx: scene.sw * 0.7; cy: scene.gy - height / 2
            scale: 1 + bonked * 0.6
            opacity: (1 - bonked) * scene.smooth(scene.at.captain, scene.at.captain + 0.3)
        }
        Meme {
            text: "ONE TAP."
            readonly property real k: scene.seg(scene.at.bonk + 0.05, scene.at.bonk + 1.3)
            visible: k > 0 && k < 1
            x: scene.sw * 0.7 - width / 2; y: scene.gy - scene.sh * 0.24 - k * scene.sh * 0.04
            font.pixelSize: Math.round(scene.sh * 0.05)
            color: "#FFE27A"
            scale: scene.back(Math.min(1, k * 5))
            opacity: 1 - scene.seg(scene.at.bonk + 1.0, scene.at.bonk + 1.3)
        }
        // the chain breaks
        Repeater {
            model: 6
            delegate: Rectangle {
                required property int index
                readonly property real k: scene.seg(scene.at.bonk - 0.25, scene.at.bonk + 0.6)
                visible: k > 0 && k < 1
                width: Math.max(3, scene.pixel * 1.2); height: width * 0.7; radius: height / 2
                color: "transparent"; border.color: "#9AA0A8"; border.width: Math.max(1, scene.pixel / 3)
                x: scene.sw * 0.24 - scene.spriteH * 0.2 + (index - 2.5) * scene.pixel * 4 * (1 + k * 3)
                y: scene.gy - scene.spriteH * 0.12 - Math.sin(Math.PI * k) * scene.sh * 0.06 * (1 + scene.hash(index))
                rotation: k * 360 * (index % 2 ? 1 : -1)
                opacity: 1 - k
            }
        }
        Item {
            id: oscarItem
            visible: scene.oscar.on
            width: oscarPic.width; height: oscarPic.height
            x: scene.oscar.x - width / 2; y: scene.oscar.y - height
            rotation: scene.oscar.rot || 0
            transformOrigin: Item.Bottom
            Pic { id: oscarPic; name: "oscar"; size: scene.spriteH; cx: width / 2; cy: height / 2 }
        }
        // the update banner
        Rectangle {
            readonly property real k: scene.smooth(scene.at.captain, scene.at.captain + 0.4) * (1 - scene.smooth(scene.at.drop + 0.6, scene.at.drop + 1.0))
            visible: k > 0
            width: Math.max(banner1.implicitWidth, banner2.implicitWidth) + scene.sw * 0.04; height: scene.sh * 0.13
            x: scene.sw / 2 - width / 2; y: -height + k * (height + scene.sh * 0.06)
            radius: scene.pixel * 2
            gradient: Gradient { GradientStop { position: 0; color: "#FFD45A" } GradientStop { position: 1; color: "#E08A1E" } }
            border.color: "#FFF3C4"; border.width: Math.max(2, scene.pixel / 2)
            Text { id: banner1; text: "CAPTAIN'S DAY UPDATE · NOV 22"; anchors.horizontalCenter: parent.horizontalCenter; y: parent.height * 0.12
                color: "#5A2A00"; font.family: scene.heavy; font.weight: Font.Black; font.pixelSize: Math.round(scene.sh * 0.025) }
            Text { id: banner2; text: "NEW SPRITE: SIR OSCAR THE SECOND"; anchors.horizontalCenter: parent.horizontalCenter; y: parent.height * 0.42
                color: "white"; style: Text.Outline; styleColor: "#7A3A00"; font.family: scene.heavy; font.weight: Font.Black; font.pixelSize: Math.round(scene.sh * 0.045) }
        }
        Meme {
            text: "PLUNDARRGH WATCHING OSCAR\nTAKE HIS JOB:"
            width: scene.sw * 0.8
            x: scene.sw / 2 - width / 2; y: scene.sh * 0.1
            font.pixelSize: Math.round(scene.sh * 0.05)
            opacity: scene.smooth(scene.at.jealous, scene.at.jealous + 0.2) * (1 - scene.smooth(scene.at.poster - 0.1, scene.at.poster + 0.1))
        }
        // Plundarrgh's wanted poster of Oscar
        Item {
            readonly property real k: scene.seg(scene.at.poster, scene.at.poster + 0.45)
            visible: scene.inside(scene.at.poster, scene.at.tiktok)
            width: poster.width; height: poster.height
            x: scene.sw * 0.27 - width / 2; y: scene.sh * 0.14 - (1 - scene.ease(k)) * scene.sh * 0.6
            rotation: -4 + (scene.reduced ? 0 : Math.sin(scene.t * 3) * 1.2)
            opacity: 1 - scene.smooth(scene.at.tiktok - 0.3, scene.at.tiktok)
            Pic { id: poster; name: "wanted"; size: scene.sh * 0.44; cx: width / 2; cy: height / 2 }
            Pic { name: "oscar"; size: poster.height * 0.42; cx: poster.width * 0.5; cy: poster.height * 0.47
                layer.enabled: true
                layer.effect: MultiEffect { saturation: -0.6; colorizationColor: "#8A6A40"; colorization: 0.35 } }
            Text { text: "FOR STEALING\nMY JOB"; anchors.horizontalCenter: parent.horizontalCenter; y: poster.height * 0.5; rotation: -10
                horizontalAlignment: Text.AlignHCenter; color: "#D0141C"; font.family: scene.heavy; font.weight: Font.Black; font.pixelSize: Math.round(poster.height * 0.065)
                opacity: scene.smooth(scene.at.poster + 0.6, scene.at.poster + 0.8); scale: 1.4 - 0.4 * scene.smooth(scene.at.poster + 0.6, scene.at.poster + 0.8) }
        }

        // ── act IV: Treasure Hour, locked in ──
        Repeater {
            model: 14
            delegate: Rectangle {
                required property int index
                readonly property real ph: (scene.t * (1.6 + scene.hash(index) * 1.2) + scene.hash(index + 30)) % 1
                visible: scene.inside(scene.at.hour, scene.at.chest) && !scene.reduced
                width: scene.sw * (0.08 + 0.12 * scene.hash(index + 5)); height: Math.max(2, scene.pixel / 2)
                x: scene.sw * (1.1 - ph * 1.4); y: scene.sh * (0.2 + 0.7 * scene.hash(index + 11))
                color: "white"; opacity: 0.45
            }
        }
        Repeater {
            model: 11
            delegate: Item {
                required property int index
                readonly property real born: scene.at.hour + 0.3 + index * 0.42
                readonly property real travel: 0.9
                readonly property real u: scene.t - born
                readonly property real hit: scene.clamp01((u - travel) / 0.25)
                visible: u > 0 && hit < 1 && scene.t < scene.at.chest
                Pic {
                    name: ["chest", "chest_silver", "chest_sprite"][index % 3]
                    size: scene.sh * 0.11
                    cx: scene.lerp(scene.sw * 1.08, scene.sw * 0.53, Math.min(1, parent.u / parent.travel)); cy: scene.gy - height / 2
                    scale: 1 + parent.hit * 0.5; opacity: 1 - parent.hit
                }
                Meme {
                    text: "NOTHING"
                    visible: parent.hit > 0
                    x: scene.sw * 0.53 - width / 2; y: scene.gy - scene.sh * 0.2 - parent.hit * scene.sh * 0.06
                    color: "#FF6A5A"; font.pixelSize: Math.round(scene.sh * 0.03); opacity: 1 - parent.hit
                }
            }
        }
        Rectangle {
            readonly property real k: scene.smooth(scene.at.hour, scene.at.hour + 0.4) * (1 - scene.smooth(scene.at.chest - 0.3, scene.at.chest))
            visible: k > 0
            width: scene.sw * 0.5; height: scene.sh * 0.12
            x: scene.sw / 2 - width / 2; y: -height + k * (height + scene.sh * 0.05)
            radius: scene.pixel * 2
            gradient: Gradient { GradientStop { position: 0; color: "#3B1F7A" } GradientStop { position: 1; color: "#1A0D3D" } }
            border.color: "#FFD45A"; border.width: Math.max(2, scene.pixel / 2)
            Pic { name: "stopwatch"; size: parent.height * 0.6; cx: parent.height * 0.55; cy: parent.height / 2 }
            Text { text: "TREASURE HOUR · 10x DROP RATE"; x: parent.height * 1.05; y: parent.height * 0.14
                color: "#FFD45A"; font.family: scene.heavy; font.weight: Font.Black; font.pixelSize: Math.round(scene.sh * 0.036) }
            Text { text: "LAST CHANCE BEFORE DEC 5 · LOCK IN"; x: parent.height * 1.05; y: parent.height * 0.56
                color: "white"; font.family: scene.mono; font.bold: true; font.pixelSize: Math.round(scene.sh * 0.022) }
            Text { text: "0:0" + Math.max(0, Math.ceil(scene.at.chest - scene.t)); anchors.right: parent.right; anchors.rightMargin: parent.height * 0.25; anchors.verticalCenter: parent.verticalCenter
                color: scene.frame % 12 < 6 ? "#FF5A4A" : "white"; font.family: scene.mono; font.bold: true; font.pixelSize: Math.round(scene.sh * 0.05) }
        }

        // ── act V: chest #196,880 ──
        Rectangle { anchors.fill: parent; color: "#05020C"; opacity: 0.55 * scene.smooth(scene.at.chest, scene.at.chest + 0.6) * (1 - scene.smooth(scene.at.run, scene.at.run + 0.6)) }
        Item {
            id: rays
            readonly property real power: scene.smooth(scene.at.chest + 0.6, scene.at.open) * 0.5 + (scene.t >= scene.at.open ? 0.5 + 0.5 * (1 - scene.seg(scene.at.open, scene.at.run)) : 0)
            visible: scene.inside(scene.at.chest + 0.6, scene.at.run) && power > 0
            x: scene.sw * 0.6; y: scene.gy - scene.sh * 0.14
            rotation: scene.t * 18
            Repeater {
                model: 12
                delegate: Rectangle {
                    required property int index
                    width: scene.sh * 0.9 * rays.power; height: scene.sh * 0.035
                    x: 0; y: -height / 2
                    transformOrigin: Item.Left
                    rotation: index * 30
                    gradient: Gradient { orientation: Gradient.Horizontal; GradientStop { position: 0; color: "#FFF1B0" } GradientStop { position: 1; color: "transparent" } }
                    opacity: 0.55
                }
            }
        }
        Pic {
            name: "chest"
            readonly property real amp: scene.reduced ? 0 : scene.pixel * 2.5 * scene.seg(scene.at.chest + 0.6, scene.at.open)
            visible: scene.inside(scene.at.chest, scene.at.run)
            size: scene.sh * 0.28
            cx: scene.sw * 0.6 + scene.shakeX * amp; cy: scene.gy - height / 2 + scene.shakeY * amp * 0.4
            opacity: scene.smooth(scene.at.chest, scene.at.chest + 0.3) * (1 - 0.75 * scene.smooth(scene.at.open + 0.9, scene.at.open + 1.3))
            scale: scene.t < scene.at.open ? 1 : 1 + 0.12 * Math.sin(Math.PI * scene.seg(scene.at.open, scene.at.open + 0.3))
            transformOrigin: Item.Bottom
        }
        Meme {
            text: "CHEST #196,880"
            x: scene.sw * 0.6 - width / 2; y: scene.gy - scene.sh * 0.38
            font.pixelSize: Math.round(scene.sh * 0.045)
            color: "#FFF1B0"
            opacity: scene.smooth(scene.at.chest + 0.2, scene.at.chest + 0.5) * (1 - scene.smooth(scene.at.open - 0.2, scene.at.open))
        }
        // the token: out of the chest, spinning, up to the middle of the screen
        Item {
            id: token
            readonly property real rise: scene.ease(scene.seg(scene.at.open + 0.1, scene.at.open + 1.2))
            readonly property real spin: 1440 * (1 - Math.pow(1 - scene.seg(scene.at.open + 0.1, scene.at.open + 1.7), 3))
            visible: scene.inside(scene.at.open + 0.1, scene.at.run + 0.6)
            width: coin.width; height: coin.height
            x: scene.lerp(scene.sw * 0.6, scene.sw * 0.5, rise) - width / 2
            y: scene.lerp(scene.gy - scene.sh * 0.15, scene.sh * 0.35, rise) - height / 2 + (scene.reduced ? 0 : Math.sin(scene.t * 2.4) * scene.sh * 0.01)
            scale: 0.2 + 0.8 * rise
            opacity: 1 - scene.smooth(scene.at.run, scene.at.run + 0.6)
            layer.enabled: visible
            layer.effect: MultiEffect { shadowEnabled: true; shadowColor: "#FFD45A"; shadowBlur: 1; shadowScale: 1.08; shadowOpacity: 0.9; shadowHorizontalOffset: 0; shadowVerticalOffset: 0; blurMax: 48; autoPaddingEnabled: true }
            Pic {
                id: coin
                name: "token"; size: scene.sh * 0.34; cx: width / 2; cy: height / 2
                transform: Scale { origin.x: coin.width / 2; xScale: Math.cos(token.spin * Math.PI / 180) }
            }
        }
        Rectangle { anchors.fill: parent; color: "#FFF3C0"; visible: scene.t >= scene.at.open; opacity: (scene.reduced ? 0.5 : 0.95) * (1 - scene.seg(scene.at.open, scene.at.open + 0.6)) }
        Item {
            readonly property real k: scene.back(scene.seg(40.3, 40.6))
            visible: scene.inside(40.3, scene.at.run + 0.4)
            x: scene.sw / 2; y: scene.sh * 0.62
            rotation: -2
            scale: k
            opacity: 1 - scene.smooth(scene.at.run, scene.at.run + 0.4)
            Rectangle {
                width: Math.max(found1.implicitWidth, found2.implicitWidth) + scene.sw * 0.05; height: scene.sh * 0.15
                x: -width / 2; y: -height / 2
                radius: scene.pixel * 2
                gradient: Gradient { GradientStop { position: 0; color: "#FFB21E" } GradientStop { position: 1; color: "#E0560E" } }
                border.color: "#FFF2A0"; border.width: Math.max(2, scene.pixel)
                Text { id: found1; text: "YOU FOUND"; anchors.horizontalCenter: parent.horizontalCenter; y: parent.height * 0.06; color: "white"
                    style: Text.Outline; styleColor: "#6A2200"; font.family: scene.heavy; font.weight: Font.Black; font.pixelSize: Math.round(scene.sh * 0.045) }
                Text { id: found2; text: "PIRATE SHOP ACCESS!"; anchors.horizontalCenter: parent.horizontalCenter; y: parent.height * 0.42; color: "#FFF15A"
                    style: Text.Outline; styleColor: "#6A2200"; font.family: scene.heavy; font.weight: Font.Black; font.pixelSize: Math.round(scene.sh * 0.065) }
            }
        }
        // the fireworks
        Repeater {
            model: [[40.3, 0.2, 0.25], [40.6, 0.8, 0.2], [40.9, 0.32, 0.12], [41.2, 0.7, 0.32], [41.5, 0.12, 0.45], [41.9, 0.88, 0.14], [44.0, 0.5, 0.12], [45.6, 0.25, 0.2], [46.8, 0.78, 0.22]]
            delegate: Pic {
                required property var modelData
                readonly property real k: scene.seg(modelData[0], modelData[0] + 1.0)
                name: "firework"
                visible: k > 0 && k < 1
                size: scene.sh * 0.32
                cx: scene.sw * modelData[1]; cy: scene.sh * modelData[2] + height * 0.2
                scale: 0.3 + 0.9 * Math.sqrt(k)
                opacity: 1 - k * k
            }
        }
        // confetti
        Repeater {
            model: 48
            delegate: Rectangle {
                required property int index
                readonly property real fall: (scene.t * (0.18 + 0.12 * scene.hash(index + 2)) + scene.hash(index)) % 1
                visible: scene.inside(scene.at.open + 0.2, scene.at.shop) && !scene.reduced
                width: scene.pixel * 2; height: scene.pixel * 1.2
                x: scene.sw * scene.hash(index + 40) + Math.sin(scene.t * 3 + index) * scene.sw * 0.02
                y: -scene.sh * 0.05 + fall * scene.sh * 1.1
                rotation: scene.t * 300 * (scene.hash(index + 9) - 0.5)
                color: ["#FFD45A", "#FF6A8A", "#7AD7FF", "#9BF08A", "#C49BFF", "#FFFFFF"][index % 6]
            }
        }
        Pic {
            name: "victory"
            readonly property real k: scene.smooth(41.0, 41.4) * (1 - scene.smooth(scene.at.run + 1.2, scene.at.run + 1.6))
            visible: k > 0
            size: scene.sh * 0.14
            cx: scene.sw / 2; cy: -height / 2 + k * (height / 2 + scene.sh * 0.11)
        }

        // the HUD: the counter, the stream
        Column {
            visible: scene.t >= scene.at.grind && scene.t < scene.at.shop && !scene.inside(scene.at.tiktok, scene.at.hour)
            opacity: scene.smooth(scene.at.grind, scene.at.grind + 0.5)
            anchors.right: parent.right; anchors.rightMargin: scene.sw * 0.03
            y: scene.sh * 0.05
            spacing: scene.pixel
            Text { anchors.right: parent.right; text: "CHESTS OPENED"; color: "#FFE27A"; style: Text.Outline; styleColor: "black"
                font.family: scene.mono; font.bold: true; font.pixelSize: Math.round(scene.sh * 0.02) }
            Text { anchors.right: parent.right; text: scene.fmt(scene.chests(scene.t)); color: "white"; style: Text.Outline; styleColor: "black"
                font.family: scene.heavy; font.weight: Font.Black; font.pixelSize: Math.round(scene.sh * 0.05) }
            Text { anchors.right: parent.right; text: scene.t < scene.at.open ? "pirate tokens: 0" : "pirate tokens: 1 !!!"; color: scene.t < scene.at.open ? "#D0D0E0" : "#FFD45A"
                style: Text.Outline; styleColor: "black"; font.family: scene.mono; font.bold: true; font.pixelSize: Math.round(scene.sh * 0.02) }
        }
        Row {
            visible: scene.t >= 6.0 && scene.t < scene.at.tiktok
            opacity: scene.smooth(6.0, 6.4)
            x: scene.sw * 0.03; y: scene.sh * 0.05
            spacing: scene.pixel * 2
            Pic { name: "live"; size: scene.sh * 0.04; cy: height / 2 }
            Text { anchors.verticalCenter: parent.verticalCenter; text: "typical clawd · hour " + Math.floor(scene.track([[6, 97], [22.8, 99]], scene.t)) + " · 12.4k watching"
                color: "white"; style: Text.Outline; styleColor: "black"; font.family: scene.mono; font.bold: true; font.pixelSize: Math.round(scene.sh * 0.022) }
        }

        // Oscar's "LISTEN UP."
        Rectangle {
            readonly property real k: scene.seg(scene.at.listen2, scene.at.listen2 + 0.35)
            visible: scene.inside(scene.at.listen2, scene.at.tiktok)
            width: scene.sh * 0.42; height: scene.sh * 0.5
            x: scene.sw * 0.76 - width / 2 + (1 - scene.back(k)) * scene.sw * 0.4; y: scene.sh * 0.12
            rotation: 3
            color: "black"; border.color: "white"; border.width: Math.max(2, scene.pixel / 2)
            opacity: 1 - scene.smooth(scene.at.tiktok - 0.3, scene.at.tiktok)
            Pic { name: "oscar"; size: parent.height * 0.7; cx: parent.width / 2; cy: parent.height * 0.52 }
            Meme { text: "LISTEN UP."; width: parent.width; y: parent.height * 0.03; font.pixelSize: Math.round(parent.height * 0.13) }
            Meme { text: "PLUNDARRGH IS WASHED."; width: parent.width * 0.94; x: parent.width * 0.03; y: parent.height * 0.82; font.pixelSize: Math.round(parent.height * 0.065) }
        }

        // ── act VI: the Item Shop ──
        Item {
            id: shop
            readonly property real k: scene.smooth(scene.at.shop, scene.at.shop + 0.6)
            visible: scene.t >= scene.at.shop
            anchors.fill: parent
            Rectangle {
                anchors.fill: parent
                opacity: 0.94 * shop.k
                gradient: Gradient { GradientStop { position: 0; color: "#120C33" } GradientStop { position: 1; color: "#3A2488" } }
            }
            Item {
                anchors.fill: parent
                y: (1 - shop.k) * scene.sh * 0.4
                opacity: shop.k
                Text { text: "ITEM SHOP"; x: scene.sw * 0.05; y: scene.sh * 0.06; color: "white"; font.italic: true
                    font.family: scene.heavy; font.weight: Font.Black; font.pixelSize: Math.round(scene.sh * 0.085) }
                Rectangle {
                    x: scene.sw * 0.36; y: scene.sh * 0.09; height: scene.sh * 0.055; width: pill.implicitWidth + scene.sw * 0.03; radius: height / 2
                    color: "#FFD45A"
                    Text { id: pill; anchors.centerIn: parent; text: "PIRATE SHOP ACCESS · EVERYTHING FREE · 13d 23h 59m"; color: "#3A1A00"
                        font.family: scene.heavy; font.weight: Font.Black; font.pixelSize: Math.round(scene.sh * 0.024) }
                }
                Text { anchors.right: parent.right; anchors.rightMargin: scene.sw * 0.04; y: scene.sh * 0.1; text: "V-BUCKS: 0 (irrelevant)"; color: "#C9D7FF"
                    font.family: scene.mono; font.bold: true; font.pixelSize: Math.round(scene.sh * 0.022) }
                // the pedestal and the locker caption
                Rectangle { x: scene.pedestalX - width / 2; y: scene.pedestalY - height * 0.3; width: scene.ps * 26; height: scene.ps * 4; radius: height / 2
                    gradient: Gradient { GradientStop { position: 0; color: "#7A5CFF" } GradientStop { position: 1; color: "#2A1870" } } }
                Meme {
                    readonly property var s: scene.skinIndex >= 0 ? scene.skins[scene.skinIndex] : null
                    text: s ? "NEW SKIN:\n" + s.name : "LOCKER"
                    width: scene.sw * 0.3; x: scene.pedestalX - width / 2; y: scene.pedestalY + scene.ps * 2
                    color: s ? "#FFD45A" : "white"
                    font.pixelSize: Math.round(scene.sh * 0.034)
                    scale: s ? 0.8 + 0.2 * scene.back(scene.clamp01((scene.t - scene.at.skins - scene.skinIndex * 0.75) / 0.2)) : 1
                }
                Repeater {
                    model: [["item_leek", "LEEK PICKAXE", "800", "card_teal"], ["item_katanas", "THREE-SWORD STYLE", "2,000", "card_gold"], ["item_fruit", "GUM-GUM FRUIT", "1,500", "card_pink"],
                        ["item_rifle", "PINK STAR RIFLE", "1,200", "card_blue"], ["item_dragoon", "GILDED DRAGOON", "1,500", "card_gold"], ["item_pistol", "FLINT-KNOCK", "800", "card_teal"],
                        ["item_roger", "STRAW HAT BANNER", "500", "card_blue"], ["item_meat", "MEAT ON A STICK", "300", "card_pink"]]
                    delegate: Item {
                        id: card
                        required property var modelData
                        required property int index
                        readonly property real gap: scene.sw * 0.012
                        readonly property real cw: Math.min((scene.sw * 0.58 - 3 * gap) / 4, (scene.sh * 0.66 - gap) / 2 * 196 / 224)
                        readonly property real ch: cw * 224 / 196
                        readonly property real owned: scene.seg(scene.at.owned + index * 0.3, scene.at.owned + index * 0.3 + 0.25)
                        readonly property real fall: Math.max(0, scene.t - scene.at.wake - 0.3 - index * 0.06)
                        width: cw; height: ch
                        x: scene.sw * 0.37 + (index % 4) * (cw + gap)
                        y: scene.sh * 0.21 + Math.floor(index / 4) * (ch + gap) + fall * fall * scene.sh * 1.6
                        rotation: fall * (index % 2 ? 40 : -40)
                        scale: scene.back(scene.seg(scene.at.shop + 0.3 + index * 0.07, scene.at.shop + 0.65 + index * 0.07))
                        Pic { name: card.modelData[3]; size: card.ch; cx: card.cw / 2; cy: card.ch / 2; width: card.cw }
                        Pic { name: card.modelData[0]; size: card.ch * 0.5; cx: card.cw / 2; cy: card.ch * 0.38 }
                        Text { text: card.modelData[1]; width: card.cw; horizontalAlignment: Text.AlignHCenter; y: card.ch * 0.7; color: "white"
                            style: Text.Outline; styleColor: "#10082A"; font.family: scene.heavy; font.weight: Font.Black; font.pixelSize: Math.round(card.ch * 0.07); elide: Text.ElideRight }
                        Row {
                            anchors.horizontalCenter: parent.horizontalCenter; y: card.ch * 0.82; spacing: scene.pixel * 2
                            Text { text: "V " + card.modelData[2]; font.strikeout: true; color: "#B8C0E0"; font.family: scene.mono; font.bold: true; font.pixelSize: Math.round(card.ch * 0.06) }
                            Text { text: "FREE"; color: "#7CFF8A"; font.family: scene.heavy; font.weight: Font.Black; font.pixelSize: Math.round(card.ch * 0.07) }
                        }
                        Rectangle {
                            visible: card.owned > 0
                            anchors.centerIn: parent
                            width: card.cw * 0.86; height: card.ch * 0.2; radius: scene.pixel
                            rotation: -14
                            color: "#1FBF5A"; border.color: "white"; border.width: Math.max(2, scene.pixel / 2)
                            scale: 1.8 - 0.8 * scene.back(card.owned)
                            opacity: card.owned
                            Text { anchors.centerIn: parent; text: "OWNED ✓"; color: "white"; font.family: scene.heavy; font.weight: Font.Black; font.pixelSize: Math.round(card.ch * 0.1) }
                        }
                    }
                }
            }
        }

        // the cast
        Repeater {
            model: 3
            delegate: Dude {
                required property int index
                readonly property var b: scene.clawdAt(scene.t - 0.06 * (index + 1))
                visible: scene.inside(scene.at.run + 0.3, scene.at.shop) && !scene.reduced
                opacity: 0.35 - index * 0.1
                clip: b.clip; ft: b.ft; fx: b.x; fy: b.y; flip: !!b.flip
                skin: 2; skinColor: "#FFFFFF"
            }
        }
        Dude {
            id: hero
            clip: scene.me.clip; ft: scene.me.ft; fx: scene.me.x; fy: scene.me.y; flip: !!scene.me.flip
            skin: scene.me.skin !== undefined ? scene.me.skin : -1
            skinColor: scene.me.skinColor || "#D97757"
            visible: scene.t >= scene.at.grind && !(scene.inside(scene.at.listen, scene.at.almost))
        }
        // locked-in headband
        Rectangle {
            visible: !!scene.me.band && scene.t < scene.at.run && hero.visible
            x: hero.x + 4 * scene.ps; y: hero.y + 5 * scene.ps - scene.ps * (hero.a && hero.a.hat && hero.a.hat[hero.index] ? 4 - hero.a.hat[hero.index][1] : 0)
            width: 13 * scene.ps; height: scene.ps
            color: "#E5484D"
            Rectangle { x: parent.width; y: 0; width: scene.ps * 2; height: scene.ps; color: "#E5484D"; rotation: 20 + Math.sin(scene.t * 14) * 15; transformOrigin: Item.Left }
        }
        // the crown he got with it
        Pic {
            readonly property var hat: hero.a && hero.a.hat ? hero.a.hat[hero.index] : null
            readonly property real drop: scene.ease(scene.seg(41.9, 42.3))
            name: "crown"
            visible: scene.crowned && hero.visible
            size: scene.ps * 6
            cx: hero.x + (hat ? (hero.flip ? 21 - hat[0] : hat[0]) : 10.5) * scene.ps
            cy: hero.y + (hat ? hat[1] : 4) * scene.ps - height * 0.4 - (1 - drop) * scene.sh * 0.3
        }

        // ── the run: everything is free ──
        Repeater {
            model: [[42.8, "IT'S REAL", 0.5, 0.2], [43.9, "14 DAYS. FREE. SHOP.", 0.3, 0.3], [45.0, "MOM GET THE CAMERA", 0.68, 0.24], [46.1, "NEVER TOUCHING GRASS AGAIN", 0.45, 0.16], [47.0, "GG EZ", 0.6, 0.36]]
            delegate: Meme {
                required property var modelData
                required property int index
                readonly property real k: scene.seg(modelData[0], modelData[0] + 1.0)
                visible: k > 0 && k < 1
                text: modelData[1]
                x: scene.sw * modelData[2] - width / 2; y: scene.sh * modelData[3]
                color: ["#FFD45A", "white", "#7AD7FF", "#FF8AB0", "#9BF08A"][index]
                font.pixelSize: Math.round(scene.sh * 0.06)
                scale: scene.back(Math.min(1, k * 4))
                rotation: (scene.hash(index) - 0.5) * 12
                opacity: 1 - scene.seg(modelData[0] + 0.8, modelData[0] + 1.0)
            }
        }

        // the first "LISTEN UP.", and "ahh almost... almost"
        Rectangle { anchors.fill: parent; color: "black"; opacity: 0.75 * scene.smooth(scene.at.listen, scene.at.listen + 0.25) * (1 - scene.smooth(scene.at.almost - 0.2, scene.at.almost)) }
        Rectangle {
            readonly property real k: scene.seg(scene.at.listen, scene.at.listen + 0.35)
            visible: scene.inside(scene.at.listen, scene.at.almost)
            width: scene.sh * 0.62; height: scene.sh * 0.72
            x: scene.sw / 2 - width / 2; y: scene.sh * 0.12 - (scene.smooth(scene.at.almost - 0.35, scene.at.almost)) * scene.sh
            color: "black"; border.color: "white"; border.width: Math.max(2, scene.pixel / 2)
            scale: 0.85 + 0.15 * scene.back(k)
            Pic { name: "plundarrgh"; size: parent.height * (0.66 + 0.06 * scene.seg(scene.at.listen, scene.at.almost)); cx: parent.width / 2; cy: parent.height * 0.52 }
            Meme { text: "LISTEN UP."; width: parent.width; y: parent.height * 0.02; font.pixelSize: Math.round(parent.height * 0.14)
                scale: scene.back(scene.seg(scene.at.listen + 0.3, scene.at.listen + 0.6)) }
            Meme { text: "THE TOKEN IS IN THE NEXT CHEST. TRUST."; width: parent.width * 0.94; x: parent.width * 0.03; y: parent.height * 0.8; font.pixelSize: Math.round(parent.height * 0.065)
                opacity: scene.smooth(scene.at.listen + 0.9, scene.at.listen + 1.1) }
        }
        Pic {
            name: "chest_silver"
            visible: scene.inside(scene.at.almost, scene.at.captain)
            size: scene.sh * 0.12
            cx: scene.sw * 0.5; cy: scene.gy - height / 2
            opacity: 1 - 0.6 * scene.seg(scene.at.almost + 0.6, scene.at.almost + 1.0)
        }
        Pic {
            name: "found_nothing"
            visible: scene.inside(scene.at.almost + 0.3, scene.at.captain)
            size: scene.sh * 0.3
            cx: scene.sw / 2; cy: scene.sh * 0.4
            scale: 1.6 - 0.6 * scene.ease(scene.seg(scene.at.almost + 0.3, scene.at.almost + 0.45))
            opacity: 1 - scene.smooth(scene.at.captain - 0.25, scene.at.captain)
        }
        Rectangle {
            visible: scene.inside(scene.at.almost + 0.45, scene.at.captain)
            width: almost.implicitWidth + scene.sw * 0.02; height: almost.implicitHeight + scene.sh * 0.01
            x: scene.sw / 2 - width / 2; y: scene.sh * 0.58
            color: "#CC000000"
            Text { id: almost; anchors.centerIn: parent; color: "#FFE600"; font.family: scene.heavy; font.weight: Font.Black; font.pixelSize: Math.round(scene.sh * 0.04)
                text: scene.t < scene.at.almost + 0.95 ? "ahh almost..." : "ahh almost... almost..." }
        }

        // ── act III: the phone, the motivation TikToks ──
        Rectangle {
            id: phone
            readonly property real rise: scene.ease(scene.seg(scene.at.tiktok, scene.at.tiktok + 0.6)) - scene.ease(scene.seg(scene.at.phoneOut, scene.at.phoneOut + 0.5))
            readonly property real pos: scene.ease(scene.seg(scene.at.swipe1, scene.at.swipe1 + 0.3)) + scene.ease(scene.seg(scene.at.swipe2, scene.at.swipe2 + 0.3))
            visible: scene.inside(scene.at.tiktok, scene.at.hour)
            height: scene.sh * 0.8; width: height * 9 / 19
            x: scene.phoneX - width / 2; y: scene.sh * 0.08 + (1 - rise) * scene.sh
            radius: width * 0.1
            color: "#0B0B0F"; border.color: "#3A3A44"; border.width: Math.max(2, scene.pixel / 2)
            Item {
                id: screenArea
                anchors.fill: parent; anchors.margins: phone.width * 0.035
                clip: true
                // clip 1: @zqusk, "We will succeed"
                Item {
                    width: screenArea.width; height: screenArea.height; y: -phone.pos * height
                    readonly property real u: scene.t - scene.at.clip1
                    Rectangle { anchors.fill: parent; gradient: Gradient { GradientStop { position: 0; color: "#2A2A2E" } GradientStop { position: 1; color: "#050506" } } }
                    Pic { name: "token"; size: parent.width * 0.7; cx: parent.width / 2; cy: parent.height * 0.42; scale: 1 + Math.max(0, parent.u) * 0.05
                        layer.enabled: true
                        layer.effect: MultiEffect { saturation: -1; brightness: -0.15 } }
                    Repeater {
                        model: 3
                        delegate: Text {
                            required property int index
                            readonly property real ph: (scene.t * 0.35 + index / 3) % 1
                            text: "♪"; color: "white"; opacity: 0.6 * Math.sin(Math.PI * ph)
                            x: screenArea.width * (0.15 + 0.3 * index); y: screenArea.height * (0.7 - 0.4 * ph)
                            font.pixelSize: Math.round(screenArea.height * 0.05)
                        }
                    }
                    Meme {
                        readonly property var words: [[0.2, "THEY SAID"], [0.8, "1 IN\n137,500"], [1.5, "WE"], [1.85, "WILL"], [2.25, "SUCCEED."]]
                        readonly property int w: { let k = -1; for (let i = 0; i < words.length; i++) if (parent.u >= words[i][0]) k = i; return k; }
                        visible: w >= 0
                        text: w >= 0 ? words[w][1] : ""
                        width: parent.width * 0.9; x: parent.width * 0.05; y: parent.height * 0.36
                        font.pixelSize: Math.round(parent.height * 0.075)
                        scale: w >= 0 ? 0.85 + 0.15 * scene.back(scene.clamp01((parent.u - words[w][0]) / 0.15)) : 1
                    }
                }
                // clip 2: 24 hours without sleep
                Item {
                    width: screenArea.width; height: screenArea.height; y: (1 - phone.pos) * height
                    Rectangle { anchors.fill: parent; gradient: Gradient { GradientStop { position: 0; color: "#3A0808" } GradientStop { position: 1; color: "#0E0202" } } }
                    Dude { clip: "exhausted"; ft: scene.t; cell: scene.pixel * 2.5; fx: parent.width / 2 + scene.shakeX * scene.pixel; fy: parent.height * 0.66 }
                    Meme { text: "I HAVEN'T SLEPT FOR 24 HOURS"; width: parent.width * 0.9; x: parent.width * 0.05; y: parent.height * 0.12; font.pixelSize: Math.round(parent.height * 0.042) }
                    Meme { text: "WHERE IS MY TOKEN?"; width: parent.width * 0.9; x: parent.width * 0.05; y: parent.height * 0.3; color: "#FF4A3A"; font.pixelSize: Math.round(parent.height * 0.06)
                        scale: 1 + 0.06 * Math.sin(scene.t * 20) }
                }
                // clip 3: who's gonna carry the chests
                Item {
                    width: screenArea.width; height: screenArea.height; y: (2 - phone.pos) * height
                    readonly property real u: scene.t - scene.at.swipe2 - 0.3
                    Rectangle { anchors.fill: parent; gradient: Gradient { GradientStop { position: 0; color: "#000000" } GradientStop { position: 0.7; color: "#1A0800" } GradientStop { position: 1; color: Qt.rgba(1, 0.35 + 0.15 * scene.hash(scene.frame), 0, 1) } } }
                    Meme {
                        readonly property var words: [[0.0, "WHO'S GONNA"], [0.35, "CARRY THE"], [0.7, "CHESTS?"], [1.15, "LOCK IN."]]
                        readonly property int w: { let k = -1; for (let i = 0; i < words.length; i++) if (parent.u >= words[i][0]) k = i; return k; }
                        visible: w >= 0
                        text: w >= 0 ? words[w][1] : ""
                        color: w === 3 ? "#FF8A1A" : "white"
                        width: parent.width * 0.9; x: parent.width * 0.05; y: parent.height * 0.4
                        font.pixelSize: Math.round(parent.height * (w === 3 ? 0.1 : 0.075))
                    }
                }
                // the app around the video
                Column {
                    anchors.right: parent.right; anchors.rightMargin: screenArea.width * 0.04; y: screenArea.height * 0.45
                    spacing: screenArea.height * 0.03
                    Repeater {
                        model: [["♥", ["558K", "1.1M", "2.3M"]], ["✉", ["12.4K", "41K", "88K"]], ["➦", ["91K", "230K", "410K"]]]
                        delegate: Column {
                            required property var modelData
                            Text { anchors.horizontalCenter: parent.horizontalCenter; text: modelData[0]; color: "white"; font.pixelSize: Math.round(screenArea.height * 0.045) }
                            Text { anchors.horizontalCenter: parent.horizontalCenter; text: modelData[1][Math.min(2, Math.round(phone.pos))]; color: "white"
                                font.family: scene.mono; font.bold: true; font.pixelSize: Math.round(screenArea.height * 0.022) }
                        }
                    }
                }
                Column {
                    x: screenArea.width * 0.05; y: screenArea.height * 0.84; width: screenArea.width * 0.75
                    Text { text: ["@zqusk", "@tw.amnishi.legend", "@stayhard.chests"][Math.min(2, Math.round(phone.pos))]; color: "white"
                        font.family: scene.heavy; font.weight: Font.Black; font.pixelSize: Math.round(screenArea.height * 0.028) }
                    Text { width: parent.width; wrapMode: Text.WordWrap; color: "#E8E8EE"; font.family: scene.heavy; font.pixelSize: Math.round(screenArea.height * 0.022)
                        text: ["We will succeed #piratetoken #fortnite", "day 3 no sleep #piratetoken", "discipline > motivation #lockin"][Math.min(2, Math.round(phone.pos))] }
                }
                Rectangle { x: 0; y: screenArea.height - height; height: Math.max(2, scene.pixel / 2); color: "white"
                    width: screenArea.width * ((scene.t - scene.at.clip1) % 2.2) / 2.2 }
            }
        }
    }
    readonly property real phoneX: sw * 0.5

    // ── act VII: it was a dream (in colour, over the grey) ──
    Pic {
        name: "found_nothing"
        visible: scene.t >= scene.at.nothing
        size: scene.sh * 0.36
        cx: scene.sw / 2; cy: scene.sh * 0.4
        scale: 1.9 - 0.9 * scene.ease(scene.seg(scene.at.nothing, scene.at.nothing + 0.22))
    }
    Text {
        text: "...it was a dream."
        visible: scene.t >= 56.1
        x: scene.sw / 2 - width / 2; y: scene.sh * 0.62
        color: "white"; opacity: scene.smooth(56.1, 56.6)
        font.family: scene.mono; font.italic: true; font.pixelSize: Math.round(scene.sh * 0.035)
    }
    Pic {
        name: "sweet_dreams"
        visible: scene.t >= 55.8
        size: scene.sh * 0.16
        cx: scene.sw * 0.72; cy: scene.sh + height * 0.5 - scene.ease(scene.seg(55.8, 56.4)) * height * 1.1
        rotation: Math.sin(scene.t * 3) * 8
    }
}
