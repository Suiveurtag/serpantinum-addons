import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import repair


class RepairProcessTests(unittest.TestCase):
    def test_version_symlink_matches_running_shell(self):
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            actual = base / 'versions/2.7.1/src/quickshell'
            actual.mkdir(parents=True)
            (base / 'current').symlink_to(base / 'versions/2.7.1')
            args = b'quickshell\0-p\0' + os.fsencode(actual / 'Shell.qml') + b'\0'
            with mock.patch.object(repair.subprocess, 'run', return_value=mock.Mock(stdout='123\n')):
                with mock.patch.object(Path, 'read_bytes', return_value=args):
                    self.assertEqual(repair.shell_pid(base / 'current/src/quickshell'), 123)

    def test_options_before_the_shell_path_and_ipc_clients(self):
        with tempfile.TemporaryDirectory() as tmp:
            shell = os.fsencode(Path(tmp).resolve() / 'Shell.qml')
            daemon = b'quickshell\0--log-rules\0a.warning=false\0-p\0' + shell + b'\0'
            client = b'quickshell\0-p\0' + shell + b'\0ipc\0call\0main\0forceReload\0'
            for args, expected in ((daemon, 123), (client, None)):
                with mock.patch.object(repair.subprocess, 'run', return_value=mock.Mock(stdout='123\n')):
                    with mock.patch.object(Path, 'read_bytes', return_value=args):
                        self.assertEqual(repair.shell_pid(tmp), expected)

class UpdateTerminalTests(unittest.TestCase):
    def test_password_restart_and_completion(self):
        try:
            import pexpect
        except ImportError:
            self.skipTest('pexpect is not installed')
        installer = Path.home() / '.local/share/serpantinum/current/install'
        if not (installer / 'tui.py').exists():
            self.skipTest('Serpantinum installer is not installed')
        with tempfile.TemporaryDirectory() as tmp:
            tree = Path(tmp) / 'serpantinum/current'
            engine = tree / 'src/scripts/update/engine.py'
            engine.parent.mkdir(parents=True)
            (tree / 'install').symlink_to(installer)
            engine.write_text('''import sys, termios
fd = sys.stdin.fileno()
old = termios.tcgetattr(fd)
new = termios.tcgetattr(fd)
new[3] &= ~termios.ECHO
termios.tcsetattr(fd, termios.TCSANOW, new)
print("[serpantinum-sudo] ", end="", flush=True)
password = input()
termios.tcsetattr(fd, termios.TCSANOW, old)
print("Password accepted" if password == "secret42" else "Password failed", flush=True)
if password != "secret42": sys.exit(3)
answer = input("Restart now? [Y/n] ")
print("Restart declined" if answer == "n" else "unexpected", flush=True)
''')
            env = dict(os.environ, XDG_DATA_HOME=tmp, TERM='xterm-256color')
            script = Path(__file__).resolve().parents[1] / 'scripts/shell-update/tui.py'
            process = pexpect.spawn(sys.executable, [str(script)], env=env, encoding='utf-8', timeout=12, dimensions=(35, 110))
            try:
                process.expect('installer.auth.prompt|[Pp]assword|[Aa]uthent|[Ss]udo|[Pp]asse')
                process.sendline('secret42')
                process.expect('Password accepted')
                self.assertNotIn('secret42', process.before)
                process.expect('Restart now')
                process.sendline('n')
                process.expect('Mise à jour terminée')
                self.assertNotIn('secret42', process.before)
                process.sendline('')
                process.expect(pexpect.EOF)
                process.close()
                self.assertEqual(process.exitstatus, 0)
            finally:
                process.close(force=True)


if __name__ == '__main__':
    unittest.main()
