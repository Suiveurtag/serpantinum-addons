"""Compile every QML file of a staged shell before any of it reaches the real one.

A patch whose anchor still matches can nevertheless produce QML that no longer loads (a property that moved, a type
that disappeared). Only the QML engine can tell, so a throw-away Quickshell instance compiles each component of the
staged copy with Qt.createComponent: nothing is instantiated, no window is shown and no command of the shell runs.
"""
import glob
import json
import os
import re
import shutil
import signal
import subprocess
import tempfile
import threading
from pathlib import Path

ENTRY = '__addons_verify.qml'
DISABLE = 'SERPANTINUM_ADDONS_VERIFY'     # set to 0 to skip the compile check (tests)
TIMEOUT = 120
LOCATION = re.compile(r'(?:qs:@/qs/|file://[^\s|]*?/quickshell/)(?P<file>[^:|]+):(?P<line>\d+)(?::\d+)?:?\s*(?P<message>.*)')

TEMPLATE = '''import QtQuick
import Quickshell

ShellRoot {
    Component.onCompleted: {
        const files = %s;
        for (const file of files) {
            const component = Qt.createComponent(Qt.resolvedUrl(file));
            if (component.status === Component.Error)
                console.warn("VERIFY-FAIL " + file + " :: " + component.errorString().trim().replace(/\\n/g, " | "));
        }
        console.warn("VERIFY-DONE " + files.length);
    }
}
'''


class Unavailable(Exception):
    """The compile check cannot run here (no Quickshell, or it never answered)."""


class Failure:
    """One component that does not compile. `chain` goes from the component to the root cause: (file, line, message)."""
    def __init__(self, target, text):
        self.target, self.text = target, text
        self.chain = []
        for part in text.split(' | '):
            match = LOCATION.search(part)
            if match:
                self.chain.append((match['file'], int(match['line']), match['message'].strip()))

    @property
    def key(self):
        """Identity that survives line shifts, to recognise a failure the stock shell already has."""
        file, _, message = self.chain[-1] if self.chain else (self.target, 0, self.text)
        return self.target, file, message

    def __str__(self):
        if not self.chain:
            return f'{self.target}: {self.text}'
        file, line, message = self.chain[-1]
        return f'{file}:{line}: {message}'


def enabled():
    return os.environ.get(DISABLE) != '0'


def parse(output):
    failures = []
    for line in output.splitlines():
        start = line.find('VERIFY-FAIL ')
        if start >= 0:
            target, _, text = line[start + len('VERIFY-FAIL '):].partition(' :: ')
            failures.append(Failure(target, text.strip()))
    return failures


def wayland_socket():
    runtime = os.environ.get('XDG_RUNTIME_DIR') or f'/run/user/{os.getuid()}'
    named = os.environ.get('WAYLAND_DISPLAY')
    candidates = [os.path.join(runtime, named)] if named else []   # join() keeps an absolute WAYLAND_DISPLAY
    candidates += sorted(p for p in glob.glob(os.path.join(runtime, 'wayland-*')) if not p.endswith('.lock'))
    return next((p for p in candidates if os.path.exists(p)), None)


def _run(binary, entry, sandbox, socket):
    runtime = tempfile.mkdtemp(prefix='qsv-', dir='/tmp')     # short: Quickshell puts a unix socket under it
    env = {k: v for k, v in os.environ.items()
           if k not in ('DBUS_SESSION_BUS_ADDRESS', 'HYPRLAND_INSTANCE_SIGNATURE', 'NIRI_SOCKET', 'DISPLAY', 'WAYLAND_DISPLAY')}
    for name in ('HOME', 'XDG_CONFIG_HOME', 'XDG_CACHE_HOME', 'XDG_DATA_HOME', 'XDG_STATE_HOME'):
        env[name] = str(sandbox/name.lower())
        os.makedirs(env[name], exist_ok=True)
    env['XDG_RUNTIME_DIR'] = runtime
    env['QT_QPA_PLATFORM'] = 'wayland' if socket else 'offscreen'
    if socket:
        env['WAYLAND_DISPLAY'] = socket
    lines, done, process, timer = [], False, None, None
    try:
        process = subprocess.Popen([binary, '--no-color', '-p', str(entry)], env=env, stdout=subprocess.PIPE,
                                   stderr=subprocess.STDOUT, text=True, errors='replace', start_new_session=True)
        timer = threading.Timer(TIMEOUT, _kill, [process])
        timer.start()
        for line in process.stdout:
            lines.append(line)
            if 'VERIFY-DONE ' in line:
                done = True
                break
    except OSError as error:
        raise Unavailable(str(error)) from error
    finally:
        if timer: timer.cancel()
        if process:
            _kill(process)
            process.stdout.close()
            process.wait()
        shutil.rmtree(runtime, ignore_errors=True)
    return done, ''.join(lines)


def _kill(process):
    try: os.killpg(process.pid, signal.SIGKILL)
    except (OSError, ProcessLookupError): pass


def check(qs, sandbox):
    """(failures, partial) for the shell folder `qs`. partial: no Wayland session, window components are not covered."""
    binary = shutil.which('quickshell') or shutil.which('qs')
    if not binary:
        raise Unavailable('quickshell is not installed')
    files = sorted(str(p.relative_to(qs)) for p in qs.rglob('*.qml') if p.name != ENTRY)
    entry = qs/ENTRY
    entry.write_text(TEMPLATE % json.dumps(files), encoding='utf-8')
    try:
        output = ''
        socket = wayland_socket()
        for attempt in ([socket, None] if socket else [None]):
            done, output = _run(binary, entry, Path(sandbox), attempt)
            if done:
                return parse(output), attempt is None
        raise Unavailable('quickshell did not finish the check: ' + ' / '.join(output.strip().splitlines()[-2:])[:300])
    finally:
        entry.unlink(missing_ok=True)


def shell_syntax(path):
    """None, or the bash error of a patched shell script."""
    try:
        result = subprocess.run(['bash', '-n', str(path)], capture_output=True, text=True, timeout=30)
    except (OSError, subprocess.SubprocessError):
        return None
    return None if result.returncode == 0 else result.stderr.strip().splitlines()[0]
