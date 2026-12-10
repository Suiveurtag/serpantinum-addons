#!/usr/bin/env python3
"""Toggle automatic reconnection for saved NetworkManager Wi-Fi profiles."""

import json
import os
import subprocess
import sys
from pathlib import Path


STATE = Path(os.environ.get("XDG_STATE_HOME", Path.home() / ".local/state")) / "serpantinum-addons-v2/wifi-autoconnect.json"


def run(*args):
    return subprocess.run(["nmcli", *args], check=True, capture_output=True, text=True).stdout


def wifi_profiles():
    profiles = {}
    for line in run("-t", "-f", "UUID,TYPE,AUTOCONNECT", "connection", "show").splitlines():
        parts = line.split(":")
        if len(parts) != 3:
            continue
        uuid, kind, autoconnect = parts
        if kind == "802-11-wireless":
            profiles[uuid] = autoconnect == "yes"
    return profiles


def main(action):
    current = wifi_profiles()
    if action == "disable":
        previous = json.loads(STATE.read_text()) if STATE.exists() else {}
        for uuid, was_enabled in current.items():
            previous.setdefault(uuid, was_enabled)
        STATE.parent.mkdir(parents=True, exist_ok=True)
        STATE.write_text(json.dumps(previous))
        for uuid in current:
            run("connection", "modify", "uuid", uuid, "connection.autoconnect", "no")
    elif action == "enable":
        previous = json.loads(STATE.read_text()) if STATE.exists() else {}
        for uuid, was_enabled in previous.items():
            if uuid in current:
                run("connection", "modify", "uuid", uuid, "connection.autoconnect", "yes" if was_enabled else "no")
        STATE.unlink(missing_ok=True)
    else:
        raise ValueError("Expected 'enable' or 'disable'")


if __name__ == "__main__":
    try:
        main(sys.argv[1])
    except (IndexError, ValueError, OSError, subprocess.CalledProcessError) as error:
        print(f"Wi-Fi auto-connect setting failed: {error}", file=sys.stderr)
        raise SystemExit(1)
