pragma Singleton
import QtQuick
import Quickshell
import Quickshell.Io
import "../../"

// "What's new" of the addons, shown once after each addons update. scripts/addons_release.py
// decides what to show (from whatsnew.json and the last seen version) and prints one JSON line.
Item {
    id: root

    readonly property string helper: Quickshell.env("HOME") + "/.local/share/serpantinum-addons-v2/scripts/addons_release.py"

    property var release: null
    property bool ready: false
    property bool preview: false
    // Never on top of Serpantinum's own pop-up or its first launch: ours waits for its turn.
    readonly property bool blocked: (typeof WhatsNew !== "undefined" && WhatsNew.isOpen)
        || (typeof FirstLaunch !== "undefined" && FirstLaunch.isFirstLaunch)
    readonly property bool isOpen: ready && release !== null && !blocked

    function check(force) {
        if (checkProcess.running) return;
        root.preview = force;
        checkProcess.running = true;
    }

    // The Christmas banner is highlighted once after its update: armed here, played the first time the Banners tab shows.
    property bool bannerPending: false
    property bool bannerHighlight: false

    function playBannerHighlight() {
        if (!root.bannerPending) return;
        root.bannerPending = false;
        root.bannerHighlight = true;
        bannerHighlightTimer.restart();
    }

    function dismiss() {
        if (!root.release) return;
        if (!root.preview) {
            Quickshell.execDetached(["python3", root.helper, "seen", String(root.release.current)]);
            if (root.release.theme === "christmas") root.bannerPending = true;
        }
        root.ready = false;
        root.release = null;
    }

    Timer {
        id: bannerHighlightTimer
        interval: 2600
        onTriggered: root.bannerHighlight = false
    }

    function apply(text) {
        let data;
        try { data = JSON.parse(text.trim()); } catch (e) { return; }
        if (!data || data.show !== true || !Array.isArray(data.groups)) return;
        root.release = data;
        if (root.preview) root.ready = true;
        else showTimer.restart();
    }

    // Later than Serpantinum's pop-up (1200 ms), so that one is already up when ours asks.
    Timer {
        id: startupTimer
        interval: 2600
        running: true
        onTriggered: root.check(false)
    }

    Timer {
        id: showTimer
        interval: 400
        onTriggered: root.ready = true
    }

    Process {
        id: checkProcess
        running: false
        command: ["python3", root.helper, "whats-new"].concat(root.preview ? ["--force"] : [])
        stdout: StdioCollector {
            onStreamFinished: root.apply(this.text)
        }
    }

    IpcHandler {
        target: "addonsWhatsNew"

        function preview(): bool {
            root.check(true);
            return true;
        }
    }
}
