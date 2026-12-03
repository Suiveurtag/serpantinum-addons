#!/usr/bin/env python3
"""Present the upstream incremental updater using its installer progress view."""
import importlib.util
import json
import os
import pty
import re
import select
import signal
import sys
import termios
import time
from pathlib import Path

TREE = (Path(os.environ.get('XDG_DATA_HOME', Path.home() / '.local/share')) / 'serpantinum/current').resolve()
INSTALLER = TREE / 'install/tui.py'
ENGINE = TREE / 'src/scripts/update/engine.py'
STATE = Path(os.environ.get('QS_STATE_DIR', Path(os.environ.get('XDG_STATE_HOME', Path.home() / '.local/state')) / 'serpantinum')) / 'update/status.json'


def load_installer():
    spec = importlib.util.spec_from_file_location('serpantinum_installer_tui', INSTALLER)
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


def read_status():
    try:
        return json.loads(STATE.read_text())
    except (OSError, ValueError):
        return {}


def main():
    if not sys.stdin.isatty() or not sys.stdout.isatty() or not INSTALLER.is_file():
        os.execvp('python3', ['python3', '-I', str(ENGINE), 'cli'])
    ui = load_installer()

    class UpdateUI(ui.InstallerTUI):
        def target_progress(self):
            if self.done:
                return 1.0 if self.returncode == 0 else self.display_progress
            status = read_status()
            progress = status.get('progress')
            if status.get('state') == 'downloading' and isinstance(progress, dict):
                done, total = progress.get('bytes_done', 0), progress.get('bytes_total', 0)
                if total:
                    return max(0, min(0.95, done / total))
            return self.display_progress

        def render_complete_screen(self):
            th = self.theme
            width = max(30, min(self.term.cols - 4, 76))
            title = 'Mise à jour terminée' if self.returncode == 0 else 'Mise à jour interrompue'
            colour = th.c_success if self.returncode == 0 else th.c_danger
            lines = ['  ' + th.style(title, fg=colour, bold=True), '']
            lines += ['  ' + ui.truncate_plain(line, width - 6) for line in list(self.log_lines)[-8:]]
            lines += ['', '  Entrée ou Échap pour fermer']
            return self.render_centered(self.frame_box(lines, width, border_color=colour, title='Serpantinum'))

        def run_update(self):
            self.done = False
            self.returncode = None
            self.run_mode = 'update'
            status = read_status()
            self.state.old_version = status.get('current') or ''
            self.state.target_version = status.get('target') or self.state.old_version
            self.steps = [ui.StepItem('update', 'Téléchargement et installation')]
            self.steps[0].status = 'running'
            self.run_started_at = time.monotonic()
            self.screen = 'progress'
            self.term.enter()
            child, fd = pty.fork()
            if child == 0:
                os.environ['SUDO_PROMPT'] = ui.SUDO_PROMPT_MARKER
                os.execvp('python3', ['python3', '-I', str(ENGINE), 'cli'])
            pending = ''
            last_output = time.monotonic()
            try:
                while not self.done:
                    self.steps[0].duration = time.monotonic() - self.run_started_at
                    self.spinner_idx += 1
                    ready, _, _ = select.select([fd, self.term.in_fd], [], [], 0.08)
                    if fd in ready:
                        try:
                            data = os.read(fd, 8192)
                        except OSError:
                            data = b''
                        if data:
                            last_output = time.monotonic()
                            pending += data.decode('utf-8', 'replace')
                            while '\n' in pending or '\r' in pending:
                                line, pending = re.split(r'[\r\n]', pending, maxsplit=1)
                                if line.strip():
                                    self._append_log(line)
                            if ui.SUDO_PROMPT_MARKER in pending:
                                pending = pending.replace(ui.SUDO_PROMPT_MARKER, '')
                                self.input_masked = True
                                self.waiting_input = True
                                self._append_log(self.t('installer.auth.prompt'))
                    if pending and time.monotonic() - last_output > 0.25 and ui.PROMPT_RE.search(ui.strip_ansi(pending)):
                        if not self.waiting_input:
                            self._append_log(pending)
                            self.input_masked = not bool(termios.tcgetattr(fd)[3] & termios.ECHO)
                            self.waiting_input = True
                            pending = ''
                    while self.term.in_fd in ready or self.term._buf:
                        self._handle_progress_key(self.term.read_key(timeout=0), master_fd=fd)
                        ready = [item for item in ready if item != self.term.in_fd]
                    status = read_status()
                    if status.get('target'):
                        self.state.target_version = status['target']
                    self.steps[0].label = {
                        'checking': 'Vérification de la mise à jour',
                        'downloading': 'Téléchargement des fichiers',
                        'needs_system': 'Installation des composants système',
                        'ready': 'Mise à jour prête',
                        'error': 'Erreur de mise à jour',
                    }.get(status.get('state'), 'Vérification et installation')
                    progress = status.get('progress') or {}
                    if isinstance(progress, dict) and progress.get('bytes_total'):
                        self.steps[0].sub_ratio = min(1, progress.get('bytes_done', 0) / progress['bytes_total'])
                    self.draw()
                    pid, result = os.waitpid(child, os.WNOHANG)
                    if pid:
                        self.returncode = os.waitstatus_to_exitcode(result)
                        self.done = True
                if pending.strip():
                    self._append_log(pending)
                self.steps[0].status = 'done' if self.returncode == 0 else 'failed'
                self.screen = 'complete'
                self.draw()
                while self.term.read_key(timeout=0.1) not in ('ENTER', 'ESC', 'q', 'Q', 'CTRL_C'):
                    pass
            finally:
                if not self.done:
                    os.kill(child, signal.SIGTERM)
                    os.waitpid(child, 0)
                os.close(fd)
                self.term.leave()
            return self.returncode

    state = ui.build_preview_state(str(TREE), 'current', False)
    state.preview = False
    state.log_path = ''
    app = UpdateUI(state, ui.I18n(str(TREE / 'src/assets/languages')))
    app.install_log_file = ''
    return app.run_update()


if __name__ == '__main__':
    sys.exit(main())
