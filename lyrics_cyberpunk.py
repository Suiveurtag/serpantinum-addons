"""Cyberpunk synced-lyrics variant of the Music widget (Serpantinum 2.2.3+ shell).

Adds faces/music/MusicFaceLyricsCyberpunk.qml, registers it in the widget registry and lets the
lyrics settings (lines, alignment) apply to it. Every hook is text-based and idempotent.
"""
import os
import re
import subprocess
import sys
from pathlib import Path

UNIT = 'serpantinum-lyrics-sync.service'

MARK = 'serpantinum-lyrics-cyberpunk-v2'
FACE = 'MusicFaceLyricsCyberpunk.qml'
FACE_DIR = 'widgets/faces/music'
QMLDIR_LINE = f'MusicFaceLyricsCyberpunk 1.0 {FACE}\n'
QMLDIR_ANCHOR = 'MusicFaceLyricsSimple 1.0 MusicFaceLyricsSimple.qml\n'
VARIANT_ANCHOR = '                "simpleLyrics": { file: "faces/music/MusicFaceLyricsSimple.qml", icon: "4", label: I18n.t("widgets.variants.simpleLyrics", "Simple lyrics") },\n'
VARIANT_BLOCK = (f'            // BEGIN {MARK}\n'
                 '                "cyberpunkLyrics": { file: "faces/music/MusicFaceLyricsCyberpunk.qml", icon: "6", label: I18n.t("widgets.variants.cyberpunkLyrics", "Cyberpunk lyrics") },\n'
                 f'            // END {MARK}\n')
LINES_ANCHOR = '                    variants: ["simpleLyrics"],\n                    defaultValue: 1,\n'
ALIGN_ANCHOR = '                    variants: ["lyrics", "simpleLyrics"],\n                    defaultValue: "left",\n'


def patch_qmldir(text):
    if QMLDIR_LINE in text:
        return text
    if text.count(QMLDIR_ANCHOR) != 1:
        raise ValueError('music qmldir anchor changed')
    return text.replace(QMLDIR_ANCHOR, QMLDIR_ANCHOR + QMLDIR_LINE, 1)


def patch_registry(text):
    if f'// BEGIN {MARK}' in text:
        return text
    if text.count(VARIANT_ANCHOR) != 1 or text.count(LINES_ANCHOR) != 1 or text.count(ALIGN_ANCHOR) != 1:
        raise ValueError('widget registry music anchors changed')
    text = text.replace(VARIANT_ANCHOR, VARIANT_ANCHOR + VARIANT_BLOCK, 1)
    text = text.replace(LINES_ANCHOR, LINES_ANCHOR.replace('["simpleLyrics"]', '["simpleLyrics", "cyberpunkLyrics"]'), 1)
    return text.replace(ALIGN_ANCHOR, ALIGN_ANCHOR.replace('["lyrics", "simpleLyrics"]', '["lyrics", "simpleLyrics", "cyberpunkLyrics"]'), 1)


def remove(text):
    """Undo every hook of this addon. Safe on any file: text without the marks is returned unchanged."""
    text = re.sub(r'^[ ]*// BEGIN ' + MARK + r'\n.*?^[ ]*// END ' + MARK + r'\n', '', text, flags=re.S | re.M)
    text = re.sub(r'^MusicFaceLyricsCyberpunk 1\.0 [^\n]*\n', '', text, flags=re.M)
    text = text.replace('variants: ["simpleLyrics", "cyberpunkLyrics"]', 'variants: ["simpleLyrics"]')
    return text.replace('variants: ["lyrics", "simpleLyrics", "cyberpunkLyrics"]', 'variants: ["lyrics", "simpleLyrics"]')


def transformations(qs):
    return {qs/'widgets/WidgetRegistry.qml': patch_registry, qs/FACE_DIR/'qmldir': patch_qmldir}


def resources(payload, qs):
    return [(qs/FACE_DIR/FACE, (payload/FACE).read_bytes())]


def service(deploy, home, remove=False):
    """Install (or remove) the user service that fetches word-timed lyrics for every player (MPRIS).
    Runs from the repo checkout, like the tokens collector. Never fails the shell install."""
    if os.environ.get('SERPANTINUM_ADDONS_NO_SERVICES'):
        return 'lyrics sync service skipped (SERPANTINUM_ADDONS_NO_SERVICES is set)'
    path = home/'.config/systemd/user'/UNIT
    script = deploy/'scripts/lyrics/lyric-sync.py'
    run = lambda *args: subprocess.run(['systemctl', '--user', *args], capture_output=True, text=True, timeout=30)
    try:
        if remove:
            run('disable', '--now', UNIT)
            path.unlink(missing_ok=True)
            run('daemon-reload')
            return 'lyrics sync service removed'
        text = ('[Unit]\nDescription=Serpantinum Cyberpunk lyrics word sync\nAfter=graphical-session.target\n\n'
                f'[Service]\nExecStart={sys.executable} {script}\nRestart=on-failure\n\n'
                '[Install]\nWantedBy=default.target\n')
        path.parent.mkdir(parents=True, exist_ok=True)
        if not path.exists() or path.read_text() != text:
            path.write_text(text)
            run('daemon-reload')
        run('enable', UNIT)
        run('restart', UNIT)
        return 'lyrics sync service ' + run('is-active', UNIT).stdout.strip()
    except (OSError, subprocess.SubprocessError) as error:
        return f'lyrics sync service not managed ({error}); run `python3 {script}` yourself'
