import sys, unittest
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import network_forget

QS = Path.home()/'.local/share/serpantinum/current/src/quickshell'


class NetworkForgetTest(unittest.TestCase):
    def test_patches_are_idempotent_and_fail_closed(self):
        for path, transform in network_forget.transformations(QS).items():
            if not path.is_file():
                self.skipTest(f'{path} not installed')
            once = transform(path.read_text())
            self.assertEqual(once, transform(once), path.name)
            self.assertIn(network_forget.MARK, once)
            if path.name == 'NetworkPopup.qml':
                self.assertIn('id: connectedForgetButton', once)
                self.assertIn('width: popupWindowRoot.s(expanded ? 112 : 38)', once)
                self.assertIn('Behavior on width', once)
                self.assertIn('Behavior on modeProgress', once)
                self.assertIn('transformOrigin: Item.BottomLeft', once)
            with self.assertRaises(ValueError):
                transform('// unrelated\n')


if __name__ == '__main__':
    unittest.main()
