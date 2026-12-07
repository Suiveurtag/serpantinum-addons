import sys
import unittest
from pathlib import Path

from test_changes import ROOT

sys.path.insert(0, str(ROOT))
import lyrics_cyberpunk as lc  # noqa: E402

REGISTRY = '''            variants: {
                "simpleLyrics": { file: "faces/music/MusicFaceLyricsSimple.qml", icon: "4", label: I18n.t("widgets.variants.simpleLyrics", "Simple lyrics") },
                "cover":        { file: "faces/music/MusicFaceCover.qml",        icon: "5", defaultWidth: 300, defaultHeight: 300, label: I18n.t("widgets.variants.cover", "Cover") }
            },
            additionalSettings: [
                {
                    id: "lyricsLines",
                    variants: ["simpleLyrics"],
                    defaultValue: 1,
                },
                {
                    id: "lyricsAlignment",
                    variants: ["lyrics", "simpleLyrics"],
                    defaultValue: "left",
                },
'''
QMLDIR = 'MusicFace 1.0 MusicFace.qml\nMusicFaceLyricsSimple 1.0 MusicFaceLyricsSimple.qml\nMusicFaceCover 1.0 MusicFaceCover.qml\n'


class LyricsCyberpunkTest(unittest.TestCase):
    def test_registry_patch_adds_variant_and_settings(self):
        out = lc.patch_registry(REGISTRY)
        self.assertIn('"cyberpunkLyrics": { file: "faces/music/MusicFaceLyricsCyberpunk.qml"', out)
        self.assertIn('variants: ["simpleLyrics", "cyberpunkLyrics"],', out)
        self.assertIn('variants: ["lyrics", "simpleLyrics", "cyberpunkLyrics"],', out)

    def test_patches_are_idempotent(self):
        once = lc.patch_registry(REGISTRY)
        self.assertEqual(once, lc.patch_registry(once))
        q = lc.patch_qmldir(QMLDIR)
        self.assertEqual(q, lc.patch_qmldir(q))
        self.assertEqual(q.count('MusicFaceLyricsCyberpunk 1.0'), 1)

    def test_remove_restores_original(self):
        self.assertEqual(lc.remove(lc.patch_registry(REGISTRY)), REGISTRY)
        self.assertEqual(lc.remove(lc.patch_qmldir(QMLDIR)), QMLDIR)

    def test_remove_is_noop_on_unrelated_text(self):
        self.assertEqual(lc.remove(QMLDIR), QMLDIR)

    def test_missing_anchor_raises(self):
        with self.assertRaises(ValueError):
            lc.patch_registry('nothing here')

    def test_face_payload_exists(self):
        self.assertTrue((Path(ROOT)/'payload/lyrics-cyberpunk/MusicFaceLyricsCyberpunk.qml').is_file())


if __name__ == '__main__':
    unittest.main()
