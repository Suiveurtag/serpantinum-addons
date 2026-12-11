"""Put the addons back, or leave the shell stock, as soon as Serpantinum has updated itself.

A systemd path unit watches the version file the Serpantinum installer writes last; the matching service also runs at
login. Both call `install.py --repair`, which does nothing while the installed shell still matches the last install.
"""
import os
import shutil
import subprocess
import time
from pathlib import Path

import pristine
import verify

PATH_UNIT = 'serpantinum-addons-repair.path'
SERVICE_UNIT = 'serpantinum-addons-repair.service'


def needed(record, state, root):
    """Why the shell no longer matches the last install, or None."""
    if not record:
        return None
    if (record.get('serpantinum_version') != state['version']
            or record.get('serpantinum_commit') != state['commit']):
        return f"Serpantinum is now {state['version']}"
    for relative, entry in (record.get('written') or {}).items():
        try:
            data = (root/relative).read_bytes()
        except OSError:
            return f'{relative} is missing'
        # A file that still carries our blocks was edited by hand: leave it. One without them was replaced.
        if pristine.digest(data) != entry.get('sha') and not pristine.marked(data):
            return f'{relative} was replaced'
    return None


def wait_for_session(timeout=60):
    """At login the compositor may still be starting; the compile check is complete only once it is up."""
    deadline = time.monotonic() + timeout
    while verify.wayland_socket() is None and time.monotonic() < deadline:
        time.sleep(2)


def shell_pid(qs):
    """The Quickshell process running the installed shell, or None (IPC clients carry more arguments)."""
    target = (Path(qs) / 'Shell.qml').resolve()
    result = subprocess.run(['pgrep', '-x', 'quickshell'], capture_output=True, text=True, timeout=10)
    for pid in result.stdout.split():
        try:
            args = Path(f'/proc/{pid}/cmdline').read_bytes().split(b'\0')
            # The command line ends with `-p <Shell.qml>`, whatever options come before it.
            if args[-3:-2] == [b'-p'] and Path(os.fsdecode(args[-2])).resolve() == target:
                return int(pid)
        except (OSError, ValueError):
            continue
    return None


def restart_shell(qs, pid):
    """Stop the shell and start it again as the compositor would. False, with the shell untouched, when that is not possible."""
    environment = dict(item.split('=', 1) for item in
                       Path(f'/proc/{pid}/environ').read_bytes().decode(errors='replace').split('\0') if '=' in item)
    env = dict(os.environ, **{name: environment[name] for name in ('HYPRLAND_INSTANCE_SIGNATURE', 'WAYLAND_DISPLAY', 'XDG_RUNTIME_DIR')
                              if name in environment})
    daemon = shutil.which('serpantinumd')
    if not daemon or 'HYPRLAND_INSTANCE_SIGNATURE' not in environment or not shutil.which('hyprctl'):
        return False
    run = lambda *argv: subprocess.run(argv, env=env, capture_output=True, timeout=30).returncode == 0
    if not run('hyprctl', 'version'):
        return False
    run(daemon, 'stop')
    for start in (['hyprctl', 'eval', 'hl.exec_cmd("serpantinumd start")'],
                  ['systemd-run', '--user', '--collect', '-p', 'KillMode=process', daemon, 'start']):
        run(*start)
        deadline = time.monotonic() + 15
        while time.monotonic() < deadline:
            if shell_pid(qs):
                return True
            time.sleep(1)
    return False


def reload_shell(qs):
    """Make a running shell use the new files; one that is not running reads them when it starts.

    A reload keeps already-compiled components alive, so a changed file can go on showing its old errors: restart
    when the session allows it.
    """
    try:
        pid = shell_pid(qs)
        if pid is None:
            return False
        if restart_shell(qs, pid):
            return True
        return subprocess.run(['quickshell', '-p', f'{qs}/Shell.qml', 'ipc', 'call', 'main', 'forceReload'],
                              capture_output=True, timeout=30).returncode == 0
    except (OSError, ValueError, subprocess.SubprocessError):
        return False


def notify(title, body, urgent=False):
    if os.environ.get('SERPANTINUM_ADDONS_NO_SERVICES') or not shutil.which('notify-send'):
        return
    try:
        subprocess.run(['notify-send', '-a', 'Serpantinum Addons', '-u', 'critical' if urgent else 'normal', title, body],
                       capture_output=True, timeout=10)
    except (OSError, subprocess.SubprocessError):
        pass


def units(source):
    service = ('[Unit]\nDescription=Re-apply Serpantinum addons after a shell update\n\n'
               '[Service]\nType=oneshot\n'
               f'ExecStart=/usr/bin/python3 "{source}/install.py" --repair\n'
               'TimeoutStartSec=600\n\n[Install]\nWantedBy=default.target\n')
    state = os.environ.get('XDG_STATE_HOME') or '%h/.local/state'
    path = ('[Unit]\nDescription=Watch for Serpantinum shell updates\n\n'
            f'[Path]\nPathChanged={state}/serpantinum/version\nUnit={SERVICE_UNIT}\n\n[Install]\nWantedBy=default.target\n')
    return {SERVICE_UNIT: service, PATH_UNIT: path}


def service(source, home, remove=False):
    """Install (or remove) the watcher. Never fails the shell install."""
    if os.environ.get('SERPANTINUM_ADDONS_NO_SERVICES'):
        return 'update watcher skipped (SERPANTINUM_ADDONS_NO_SERVICES is set)'
    folder = home/'.config/systemd/user'
    run = lambda *args: subprocess.run(['systemctl', '--user', *args], capture_output=True, text=True, timeout=30)
    try:
        if remove:
            run('disable', '--now', PATH_UNIT)
            run('disable', SERVICE_UNIT)         # no --now: an uninstall may be running under it
            for name in (PATH_UNIT, SERVICE_UNIT):
                (folder/name).unlink(missing_ok=True)
            run('daemon-reload')
            return 'update watcher removed'
        folder.mkdir(parents=True, exist_ok=True)
        changed = False
        for name, text in units(source).items():
            if not (folder/name).is_file() or (folder/name).read_text() != text:
                (folder/name).write_text(text)
                changed = True
        if changed:
            run('daemon-reload')
        run('enable', SERVICE_UNIT)              # next login; starting it now would repair what was just installed
        run('enable', '--now', PATH_UNIT)
        if changed:
            run('restart', PATH_UNIT)
        return 'update watcher ' + run('is-active', PATH_UNIT).stdout.strip()
    except (OSError, subprocess.SubprocessError) as error:
        return f'update watcher not managed ({error}); run `python3 {source}/install.py --repair` after shell updates'
