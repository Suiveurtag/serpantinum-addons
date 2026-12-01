import sys, unittest
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import network_feedback

QS = Path.home()/'.local/share/serpantinum/src/quickshell'


class NetworkFeedbackTest(unittest.TestCase):
    def test_patches_are_idempotent_and_fail_closed(self):
        for path, transform in network_feedback.transformations(QS).items():
            if not path.is_file():
                self.skipTest(f'{path} not installed')
            once = transform(path.read_text())
            self.assertEqual(once, transform(once), path.name)
            self.assertIn(network_feedback.MARK, once)
            with self.assertRaises(ValueError):
                transform('// unrelated\n')


if __name__ == '__main__':
    unittest.main()
