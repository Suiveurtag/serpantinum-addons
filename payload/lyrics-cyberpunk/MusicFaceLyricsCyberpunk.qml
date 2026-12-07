import QtQuick
import Quickshell
import Quickshell.Io
import "../../../reusables"
import "../../../"

// Paroles synchronisées, style cyberpunk : les mots de la ligne courante
// apparaissent au moment exact où ils sont chantés, de tailles variées,
// avec un contour noir léger. Toutes les lignes sont déjà placées (préchargées,
// invisibles) : la ligne suivante n'apparaît qu'à son heure.
Item {
    id: root
    anchors.fill: parent
    clip: true

    property bool previewMode: false

    property real minWidth: 240
    property real minHeight: 80
    property real maxWidth: 3000
    property real maxHeight: 1400
    property real minAspect: 1.0
    property real maxAspect: 10.0
    property bool isRound: false

    SubscriptionGate {
        target: Lyrics
        wanted: root.visible
    }

    property int lyricsLines: 2
    property string lyricsAlignment: "center"
    property bool hideText: false

    readonly property color neon: "#00f0ff"
    readonly property string fontFamilyName: (typeof ThemeBackend !== "undefined" && ThemeBackend.fontFamily) ? ThemeBackend.fontFamily : "sans-serif"

    readonly property real refWidth: Scaler.s(420)
    readonly property real refHeight: Scaler.s(160)
    readonly property real effectiveSize: Math.sqrt((root.width / Math.max(1, refWidth)) * (root.height / Math.max(1, refHeight)))
    readonly property real fontScale: Math.pow(Math.max(0.3, effectiveSize), 0.45)

    // ── Source de position ──────────────────────────────────────────────
    // 1) Tidal (tidal-hifi, port de debug 9222) : position réelle de l'élément audio.
    // 2) Repli : horloge locale calée sur MPRIS (Lyrics.polledPosition).
    property real lead: 0.7   // secondes d'avance pour compenser la latence d'affichage
    property bool tidalOk: false
    property bool tidalPlaying: false
    property real tidalPos: 0

    Process {
        id: tidalSource
        running: root.visible
        command: ["node", "/home/nofrag/.local/bin/tidal-position.mjs"]
        stdout: SplitParser {
            onRead: data => {
                let p = data.trim().split(" ");
                if (p.length < 2) {
                    root.tidalOk = false;
                    return;
                }
                root.tidalPos = parseFloat(p[0]);
                root.tidalPlaying = p[1] === "1";
                root.tidalOk = !isNaN(root.tidalPos);
            }
        }
        onExited: root.tidalOk = false
    }

    property real syncBase: 0
    property double syncWall: 0
    property real clockNow: 0

    Connections {
        target: Lyrics
        function onPolledPositionChanged() {
            root.syncBase = Lyrics.polledPosition;
            root.syncWall = Date.now();
            root.clockNow = Lyrics.polledPosition;
        }
    }

    Timer {
        interval: 16
        repeat: true
        running: root.visible && !root.tidalOk && Lyrics.player !== null && Lyrics.player.isPlaying
        onTriggered: root.clockNow = root.syncBase + (Date.now() - root.syncWall) / 1000
    }

    readonly property real livePos: {
        if (root.tidalOk) return root.tidalPlaying ? root.tidalPos + root.lead : root.tidalPos;
        return (Lyrics.player && Lyrics.player.isPlaying) ? root.clockNow + root.lead : Lyrics.currentPosition;
    }

    // ── Alignement local (lyric-sync) : temps mot par mot calés sur le son ──
    // Fichier produit par le démon après la première lecture complète du titre.
    readonly property string alignedPath: "/home/nofrag/.cache/lyric-sync/" + Qt.md5(Lyrics.currentTrackKey) + ".json"
    property var alignedWords: []
    onAlignedPathChanged: alignedWords = []

    FileView {
        id: alignedFile
        path: root.alignedPath
        printErrors: false
        onLoaded: {
            try {
                root.alignedWords = JSON.parse(text());
            } catch (e) {
                root.alignedWords = [];
            }
        }
        onLoadFailed: root.alignedWords = []
    }

    // Tant qu'il n'y a pas d'alignement, on regarde si le démon l'a produit.
    Timer {
        interval: 4000
        repeat: true
        running: root.visible && root.alignedWords.length === 0
        onTriggered: alignedFile.reload()
    }

    // Lignes éligibles = celles que le démon a envoyées à l'aligneur (-1 = ignorée).
    readonly property var eligibleCounts: {
        let ly = Lyrics.lyrics || [];
        let out = [];
        for (let i = 0; i < ly.length; i++) {
            let t = ly[i].text || "";
            out.push((t === "" || t === "♪") ? -1 : t.split(/\s+/).filter(w => w.length > 0).length);
        }
        return out;
    }
    readonly property bool alignedOk: {
        if (root.alignedWords.length === 0) return false;
        let total = 0;
        for (let i = 0; i < eligibleCounts.length; i++)
            if (eligibleCounts[i] > 0) total += eligibleCounts[i];
        return total === root.alignedWords.length;
    }
    // Mots alignés par ligne de paroles (tableau vide pour les lignes sans mots).
    readonly property var alignedLines: {
        let out = [];
        if (!alignedOk) return out;
        let k = 0;
        for (let i = 0; i < eligibleCounts.length; i++) {
            let n = eligibleCounts[i];
            if (n <= 0) { out.push([]); continue; }
            out.push(root.alignedWords.slice(k, k + n));
            k += n;
        }
        return out;
    }

    // ── Mots de chaque ligne (préchargés) ───────────────────────────────
    function wordsFor(i) {
        let ly = Lyrics.lyrics || [];
        if (i < 0 || i >= ly.length) return [];
        if (alignedOk && alignedLines[i].length > 0)
            return alignedLines[i].map(w => ({ text: w.text, time: w.start }));
        let line = ly[i];
        if (line.words && line.words.length > 0)
            return line.words.map(w => ({ text: (w.text || "").trim(), time: w.time })).filter(w => w.text.length > 0);
        // Pas de temps par mot : répartition proportionnelle à la longueur des mots.
        let parts = (line.text || "").split(/\s+/).filter(w => w.length > 0);
        let start = line.time;
        let end = ly[i + 1] ? ly[i + 1].time : start + 4;
        let total = parts.reduce((s, w) => s + w.length, 0);
        let out = [];
        let acc = 0;
        for (let k = 0; k < parts.length; k++) {
            out.push({ text: parts[k], time: start + (end - start) * acc / Math.max(1, total) });
            acc += parts[k].length;
        }
        return out;
    }
    readonly property var linesWords: {
        let out = [];
        let n = (Lyrics.lyrics || []).length;
        for (let i = 0; i < n; i++) out.push(root.wordsFor(i));
        return out;
    }

    // ── Ligne courante, calculée à partir de la position réelle ─────────
    readonly property bool hasLines: Lyrics.isMediaActive && Lyrics.hasLyrics && Lyrics.lyrics && Lyrics.lyrics.length > 0
    // Heure d'entrée de chaque ligne : premier mot si dispo, sinon temps LRC.
    // Croissante : une ligne ne peut pas repasser avant la précédente.
    readonly property var lineTimes: {
        let ly = Lyrics.lyrics || [];
        let out = [];
        let last = -Infinity;
        for (let i = 0; i < ly.length; i++) {
            let t = (linesWords[i] && linesWords[i].length > 0) ? linesWords[i][0].time : ly[i].time;
            if (t < last) t = last;
            last = t;
            out.push(t);
        }
        return out;
    }
    readonly property int lineIndex: {
        if (!hasLines) return -1;
        let idx = -1;
        for (let i = 0; i < lineTimes.length; i++) {
            if (root.livePos >= lineTimes[i]) idx = i;
            else break;
        }
        return idx;
    }
    readonly property bool active: lineIndex >= 0

    // Tailles variées, cycle sur les mots pour un rendu structuré.
    readonly property var sizeSteps: [1.0, 0.62, 1.45, 0.8, 1.2, 0.66, 1.6, 0.9]

    Item {
        id: content
        anchors.centerIn: parent
        width: root.width * 0.92
        height: root.height * 0.92
        clip: true
        visible: root.active && !root.hideText

        Repeater {
            model: root.linesWords

            delegate: Flow {
                id: lineFlow
                required property int index
                required property var modelData

                anchors.centerIn: parent
                width: content.width
                spacing: Scaler.s(6)
                // Ligne courante visible, les autres préchargées en place (opacité 0).
                opacity: index === root.lineIndex ? 1.0 : 0.0
                Behavior on opacity { NumberAnimation { duration: 200; easing.type: Easing.OutQuad } }

                Repeater {
                    model: lineFlow.modelData

                    delegate: Text {
                        id: wordText
                        required property int index
                        required property var modelData

                        readonly property real baseSize: Math.max(Scaler.s(12), Math.min(content.height * 0.2, Scaler.s(44) * root.fontScale))
                        readonly property bool sung: root.livePos >= modelData.time
                        text: modelData.text
                        font.family: root.fontFamilyName
                        font.weight: Font.Black
                        font.pixelSize: baseSize * root.sizeSteps[index % root.sizeSteps.length]
                        color: root.neon
                        // Contour noir léger : faible opacité.
                        style: Text.Outline
                        styleColor: "#4D000000"
                        opacity: sung ? 1.0 : 0.0
                        scale: sung ? 1.0 : 0.6
                        transformOrigin: Item.Center

                        Behavior on opacity { NumberAnimation { duration: 120; easing.type: Easing.OutQuad } }
                        Behavior on scale { NumberAnimation { duration: 150; easing.type: Easing.OutBack } }
                    }
                }
            }
        }
    }

    Text {
        anchors.centerIn: parent
        visible: !root.active && !root.hideText
        text: {
            if (typeof I18n !== "undefined") {
                if (!Lyrics.isMediaActive) return I18n.t("music.nothing_playing");
                if (Lyrics.loading) return I18n.t("music.searching_lyrics");
                return I18n.t("music.no_lyrics");
            }
            if (!Lyrics.isMediaActive) return "NO SIGNAL";
            if (Lyrics.loading) return "SEARCHING LYRICS...";
            return "NO LYRICS";
        }
        font.family: root.fontFamilyName
        font.weight: Font.Bold
        font.letterSpacing: 2
        font.pixelSize: Scaler.s(12)
        color: root.neon
        opacity: 0.7
        style: Text.Outline
        styleColor: "#73000000"
    }
}
