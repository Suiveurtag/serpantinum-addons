pragma Singleton
import QtQuick
import Quickshell
import Quickshell.Io
import "../"

// Christmas: switch, light style, the shell areas it decorates and the one twinkle clock every string of lights
// reads. Nothing here draws; every effect loads only while the season is on (and its area is).
Scope {
    id: xmas
    readonly property url themeArtwork: Qt.resolvedUrl("ChristmasTheme.png")

    readonly property bool enabled: Config.getSetting("addonsV2Christmas", false)
    readonly property bool motion: enabled && !Config.getSetting("general.performance", false)
    readonly property string lights: {
        const value = Config.getSetting("addonsV2ChristmasLights", "classic");
        return styles.indexOf(value) >= 0 ? value : "classic";
    }
    readonly property int lightsIndex: styles.indexOf(lights)
    readonly property bool twinkle: Config.getSetting("addonsV2ChristmasTwinkle", true) !== false
    readonly property bool randomLights: Config.getSetting("addonsV2ChristmasRandomLights", false) === true
    readonly property var styles: ["classic", "warm", "candy", "nordic"]
    readonly property var areas: ["system", "network", "launcher", "calendar", "panels", "settings", "buttons", "windows"]

    // The weather now is below freezing, in whatever unit it is reported.
    property bool freezePreview: false      // IPC: see the ice without waiting for the cold
    readonly property bool freezing: {
        if (freezePreview) return true;
        const data = Weather.data;
        if (!data || data.offline || data.current_temp === undefined || data.current_temp === null) return false;
        const point = Weather.unit === "imperial" ? 32 : Weather.unit === "standard" ? 273.15 : 0;
        return Number(data.current_temp) < point;
    }

    // Areas default to on; each can be switched off from the banner. An area stays loaded a moment after the switch
    // goes off (`present`), so its lights can go out instead of vanishing; effects that start something check `enabled`.
    function peek(key: string, fallback: var): var {
        if (typeof Config.peekSetting === "function") return Config.peekSetting(key, fallback);
        return Config.getSetting(key, fallback);
    }
    function area(name: string): bool { return peek("addonsV2ChristmasFx." + name, true) !== false; }
    function setArea(name: string, value: bool): void { Config.setSetting("addonsV2ChristmasFx." + name, value); }
    readonly property bool system: present && area("system")
    readonly property bool network: present && area("network")
    readonly property bool launcher: present && area("launcher")
    readonly property bool calendar: present && area("calendar")
    readonly property bool panels: present && area("panels")
    readonly property bool settings: present && area("settings")
    readonly property bool buttons: present && area("buttons")
    readonly property bool windows: present && area("windows")

    // One opacity, 0.1 .. 1, for the large effects: panel wrapping, window lights, switch-on garland.
    readonly property real effectOpacity: {
        const value = Number(Config.getSetting("addonsV2ChristmasOpacity", 0.7));
        return isNaN(value) ? 0.7 : Math.max(0.1, Math.min(1, value));
    }
    function setEffectOpacity(value: real): void { Config.setSetting("addonsV2ChristmasOpacity", Math.max(0.1, Math.min(1, value))); }

    readonly property bool present: enabled || outro.running
    Timer { id: outro; interval: 900 }
    onEnabledChanged: {
        syncLockIntro();
        if (!enabled) outro.restart();
        else if (armed) { switchedOnAt = Date.now(); introSerial++; lightsOnSerial++; }
    }

    // The blizzard lock intro (intro id "christmas") follows the banner like the other banner effects: it joins the
    // lock intro pool with the banner, and leaves it again with the banner unless it was already in the pool before.
    function syncLockIntro(): void {
        if (!Config.dataReady) return;
        const lock = Config.getSetting("lockscreen", {}) || {};
        const pool = Array.isArray(lock.introPool) ? lock.introPool.slice() : [];
        const added = Config.getSetting("addonsV2ChristmasLockIntro", false) === true;
        if (enabled && pool.indexOf("christmas") === -1) {
            Config.setSetting("addonsV2ChristmasLockIntro", true);
            Config.setSetting("lockscreen.introPool", pool.concat(["christmas"]));
        } else if (!enabled && added) {
            Config.setSetting("addonsV2ChristmasLockIntro", false);
            Config.setSetting("lockscreen.introPool", pool.filter(id => id !== "christmas"));
        }
    }
    // The intro's windows are created by the same switch, after the serial moved: they check this on creation.
    property double switchedOnAt: 0
    // The intro plays when the season is switched on, not at every shell start.
    property bool armed: false
    property int introSerial: 0
    property int lightsOnSerial: 0
    Timer { interval: 2500; running: true; onTriggered: xmas.armed = true }

    // A panel's gift layer reports its close and reopening; the host's layer plays the send-off, which outlives the panel.
    signal panelClosed(string screen, rect frame, string edge, real radius)
    signal panelOpened(string screen)

    // ── The shell's own Christmas ────────────────────────────────────────────
    // Serpantinum ships a preset (theme, bar module styles, notification styles) and a decorations switch. The banner
    // drives them: all on with the banner unless switched off there, all back to what they were with the banner off.
    property var preset: null
    FileView {
        path: Caching.serpantinumDir + "/assets/presets/christmas.json"
        printErrors: false
        onLoaded: { try { xmas.preset = JSON.parse(text()); } catch (e) { xmas.preset = null; } }
    }
    readonly property var shellGroups: ["decorations", "theme", "modules", "notifications"]
    // Each module's own default style, used when there is nothing earlier to go back to.
    readonly property var moduleDefaults: ({ menuStyle: "button", workspacesStyle: "pills", mediaStyle: "classic",
        timeStyle: "classic", weatherStyle: "default", sysmonStyle: "wave", kbStyle: "button", wifiStyle: "button",
        btStyle: "button", volStyle: "button", batStyle: "classic", trayStyle: "default" })

    function shellWanted(group: string): bool { return peek("addonsV2ChristmasShell." + group, true) !== false; }
    // The settings a group owns: key, Christmas value, plain value.
    function shellEntries(group) {
        if (group === "decorations") return [{ key: "theme.christmasDecorations", on: true, off: false }];
        const section = group === "modules" ? "bar" : "notifications";
        const values = preset && preset.settings ? preset.settings[section] || {} : {};
        return Object.keys(values).map(name => ({ key: section + "." + name, on: values[name],
            off: section === "bar" ? moduleDefaults[name] || "classic" : "classic" }));
    }
    function festiveValue(value): bool { return value === true || String(value).indexOf("christmas") === 0; }
    // What the shell shows now, whoever set it.
    function shellOn(group: string): bool {
        if (group === "theme") return peek("theme.activePreset", "") === "Christmas";
        return shellEntries(group).some(entry => festiveValue(peek(entry.key, entry.off)));
    }
    // The settings the banner may drive, with how each stands now and the value that would bring it back.
    function shellState(group) {
        if (group === "theme") {
            const current = peek("theme.activePreset", "Matugen");
            return [{ key: "theme", festive: current === "Christmas", plain: { activePreset: current,
                matugen: peek("theme.matugen", true) !== false, colors: peek("theme.colors", null) } }];
        }
        return shellEntries(group).map(entry => {
            const current = peek(entry.key, entry.off);
            return { key: entry.key, festive: festiveValue(current), plain: current };
        });
    }
    // Memory, kept whether the banner is on or not: `addonsV2ChristmasBefore` holds the last plain value of every
    // setting, so it survives the shell's own preset; `addonsV2ChristmasOff` holds what was taken off by hand while
    // the banner was on, and must not come back with it.
    property var seen: ({})
    property string observedInputs: ""
    function remember(): void {
        const now = {};
        for (const group of shellGroups) for (const item of shellState(group)) now[item.key] = item.festive;
        seen = now;
    }
    // Cheap signature of everything observe() reacts to, so unrelated settings changes do no work.
    function observeInputs(): string {
        const parts = [enabled ? "1" : "0", JSON.stringify(peek("addonsV2ChristmasBefore", {})), JSON.stringify(peek("addonsV2ChristmasOff", {}))];
        for (const group of shellGroups) {
            parts.push(shellWanted(group) ? "1" : "0");
            if (group === "theme") {
                const current = peek("theme.activePreset", "Matugen");
                if (current !== "Christmas") parts.push(current + ":" + (peek("theme.matugen", true) !== false ? "1" : "0") + ":" + JSON.stringify(peek("theme.colors", null)));
            } else {
                for (const entry of shellEntries(group)) {
                    const value = peek(entry.key, entry.off);
                    parts.push(festiveValue(value) ? "F" : "P" + String(value));
                }
            }
        }
        return parts.join("|");
    }
    function observe(): void {
        if (!Config.dataReady || !preset) return;
        const inputs = observeInputs();
        if (inputs === observedInputs) return;
        observedInputs = inputs;
        const stored = peek("addonsV2ChristmasBefore", {}), storedOff = peek("addonsV2ChristmasOff", {});
        const before = Object.assign({}, stored), off = Object.assign({}, storedOff), changes = {};
        for (const group of shellGroups) {
            const items = shellState(group);
            for (const item of items) {
                if (!item.festive) before[item.key] = item.plain;
                if (!enabled || seen[item.key] === undefined || seen[item.key] === item.festive) continue;
                if (!item.festive) { off[item.key] = true; continue; }
                delete off[item.key];
                if (shellWanted(group)) continue;
                // one pick in a group switched off on the banner brings back that one only
                changes["addonsV2ChristmasShell." + group] = true;
                for (const other of items) if (!other.festive) off[other.key] = true;
            }
        }
        remember();
        if (!Config.areEqual(before, stored)) changes["addonsV2ChristmasBefore"] = before;
        if (!Config.areEqual(off, storedOff)) changes["addonsV2ChristmasOff"] = off;
        if (Object.keys(changes).length > 0) {
            Config.updateJsonBulk(changes);
            observedInputs = observeInputs();
        }
    }
    // Deferred: writing from inside the change signal would be overwritten by the write that raised it.
    Connections {
        target: Config
        function onRawSettingsChanged() { Qt.callLater(xmas.observe); }
        function onDataReadyChanged() { Qt.callLater(xmas.observe); }
    }
    onPresetChanged: Qt.callLater(observe)

    // Adds to `changes` what turns a group on or off.
    function collect(group, value, changes, before, off) {
        if (group === "theme") {
            const state = shellState(group)[0];
            if (value && !state.festive && !off.theme && preset) {
                before.theme = state.plain;
                changes["theme.activePreset"] = "Christmas";
                changes["theme.matugen"] = false;
                changes["theme.colors"] = preset.settings.theme.colors;
            } else if (!value && state.festive) {     // a theme picked by hand since stays
                const old = before.theme || { activePreset: "Matugen", matugen: true };
                changes["theme.activePreset"] = old.activePreset;
                changes["theme.matugen"] = old.matugen;
                if (old.colors !== undefined) changes["theme.colors"] = old.colors;   // null clears ours
            }
            return;
        }
        for (const entry of shellEntries(group)) {
            const current = Config.getSetting(entry.key, entry.off);
            const festive = festiveValue(current);
            if (value && !festive && !off[entry.key]) {
                before[entry.key] = current;
                changes[entry.key] = entry.on;
            } else if (!value && festive) {
                changes[entry.key] = before[entry.key] !== undefined ? before[entry.key] : entry.off;
            }
        }
    }
    function commit(changes, before): void {
        changes["addonsV2ChristmasBefore"] = before;
        Config.updateJsonBulk(changes);
        remember();             // our own writes are not choices made by hand
        if (changes["theme.activePreset"] === undefined) return;
        AppTheming.requestColorSchemeSync();
        // A fixed palette is applied by the shell on save; going back to a wallpaper theme needs a new generation.
        if (changes["theme.matugen"] === true) {
            const screen = Quickshell.screens.length > 0 ? Quickshell.screens[0].name : "";
            Matugen._hasGeneratedSuccessfully = false;
            Matugen.generate(Matugen.lastWallpaper || Wallpaper.getWallpaperPath(screen),
                Config.getSetting("theme.mode", "dark"), Config.getSetting("theme.schemeType", ""));
        }
    }
    function setEnabled(value: bool): void {
        if (value === enabled) return;
        const changes = { addonsV2Christmas: value }, before = Config.getSetting("addonsV2ChristmasBefore", {});
        const off = Config.getSetting("addonsV2ChristmasOff", {});
        for (const group of shellGroups) if (!value || shellWanted(group)) collect(group, value, changes, before, off);
        commit(changes, before);
    }
    function setShell(group: string, value: bool): void {
        if (shellGroups.indexOf(group) < 0) return;
        const changes = {}, before = Config.getSetting("addonsV2ChristmasBefore", {});
        const off = Config.getSetting("addonsV2ChristmasOff", {});
        changes["addonsV2ChristmasShell." + group] = value;
        if (value) {
            for (const item of shellState(group)) delete off[item.key];
            changes["addonsV2ChristmasOff"] = off;
        }
        collect(group, value, changes, before, off);
        commit(changes, before);
    }
    // The shell's built-in Christmas preset was applied: it brings the banner on with it. The preset sets every
    // shell style itself; the banner's effects keep the choices made for them.
    function presetApplied(): void {
        const changes = { addonsV2Christmas: true, addonsV2ChristmasOff: {} };
        for (const group of shellGroups) changes["addonsV2ChristmasShell." + group] = true;
        Config.updateJsonBulk(changes);
        remember();
    }

    // Palette shared by the effects and the banner.
    readonly property color gold: "#f2c46d"
    readonly property color paleGold: "#ffe3a6"
    readonly property color cranberry: "#c8344a"
    readonly property color deepRed: "#7d1828"
    readonly property color pine: "#1d4634"
    readonly property color holly: "#2f7c50"
    readonly property color cream: "#f7eedc"
    readonly property color wire: "#16261c"
    readonly property var bulbs: ({
        classic: ["#ff4538", "#ffbd38", "#38d873", "#459eff"],
        warm: ["#ffc773", "#ffd99a", "#ffe8bd"],
        candy: ["#ff3347", "#fff1ec"],
        nordic: ["#99d9ff", "#eaf4ff", "#ffe5ad"]
    })
    readonly property var palette: bulbs[lights]
    function bulb(index: int): color { return palette[((index % palette.length) + palette.length) % palette.length]; }

    // Twinkle clock: one Timer at ~12 Hz for every string on every screen, running only while a string is shown.
    property real phase: 0
    property int clockUsers: 0
    function requestClock(on: bool): void { clockUsers = Math.max(0, clockUsers + (on ? 1 : -1)); }
    Timer {
        interval: 80; repeat: true
        running: xmas.motion && xmas.twinkle && xmas.clockUsers > 0
        onTriggered: xmas.phase = (xmas.phase + 0.08) % 3600
    }

    // Shared rate limit, so a burst of clicks or focus changes never stacks effects.
    property var lastPlayed: ({})
    function allow(kind: string, gap: int): bool {
        if (!motion) return false;
        const now = Date.now();
        if (now - (lastPlayed[kind] || 0) < gap) return false;
        lastPlayed[kind] = now;
        return true;
    }

    // Countdown shown on the banner.
    function countdown(): string {
        const now = new Date();
        const year = now.getMonth() === 0 && now.getDate() <= 6 ? now.getFullYear() - 1 : now.getFullYear();
        const eve = new Date(year, 11, 24), day = new Date(year, 11, 25);
        const today = new Date(now.getFullYear(), now.getMonth(), now.getDate());
        const nights = Math.round((day - today) / 86400000);
        if (today.getTime() === eve.getTime()) return qsTr("Christmas Eve tonight");
        if (today.getTime() === day.getTime()) return qsTr("Merry Christmas");
        if (nights < 0) return qsTr("Happy holidays");
        if (nights === 1) return qsTr("One more sleep until Christmas");
        return nights + qsTr(" sleeps until Christmas");
    }

    IpcHandler {
        target: "christmas"
        function setEnabled(value: bool): void { xmas.setEnabled(value); }
        function toggle(): void { xmas.setEnabled(!xmas.enabled); }
        function setShell(name: string, value: bool): void { xmas.setShell(name, value); }
        function setLights(value: string): void { if (xmas.styles.indexOf(value) >= 0) Config.setSetting("addonsV2ChristmasLights", value); }
        function setArea(name: string, value: bool): void { if (xmas.areas.indexOf(name) >= 0) xmas.setArea(name, value); }
        function setOpacity(percent: int): void { xmas.setEffectOpacity(percent / 100); }
        function intro(): void { if (xmas.enabled) { xmas.introSerial++; xmas.lightsOnSerial++; } }
        function previewFreeze(value: bool): void { xmas.freezePreview = value; }
        function status(): string {
            return JSON.stringify({ enabled: xmas.enabled, motion: xmas.motion, lights: xmas.lights, twinkle: xmas.twinkle, freezing: xmas.freezing,
                areas: xmas.areas.reduce((all, name) => { all[name] = xmas[name]; return all; }, {}),
                shell: xmas.shellGroups.reduce((all, name) => { all[name] = xmas.shellOn(name); return all; }, {}),
                clockUsers: xmas.clockUsers, introSerial: xmas.introSerial });
        }
    }
}
