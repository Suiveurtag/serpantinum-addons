"""Cyberpunk synced-lyrics variant of the Music widget (Serpantinum 2.2.3+ shell).

Adds faces/music/MusicFaceLyricsCyberpunk.qml, registers it in the widget registry and lets the
lyrics settings (lines, alignment) apply to it. Every hook is text-based and idempotent.
"""
import re
from pathlib import Path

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
