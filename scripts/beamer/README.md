# Beamer with Serpantinum: Hyprland and Niri

This integration is included in the menu and installer. It targets the Beamer 1.5.18 and 1.5.19 user Flatpaks and does not modify their files. The Hyprland portal provides InputCapture but not RemoteDesktop; a local `uinput` bridge provides injection and a Wayland client handles the clipboard.

To prepare a test, `./build-clipboard.sh` compiles the helpers into the cache. `python3 launcher.py` then starts the bridge and adapted Flatpak; closing Beamer stops the bridge. The launcher rejects other Beamer versions. The test requires `python-evdev`, access to `/dev/uinput`, `hyprctl`, `wl-paste`, a compiler and the Wayland development tools.

During a capture, holding the physical Escape key for two seconds requests return and releases InputCapture. For a bounded test, setting `BEAMER_CAPTURE_TIMEOUT=30` before launching also releases capture automatically after 30 seconds; accepted values range from 5 to 3600 seconds and no timeout is applied by default. These safeguards depend on Beamer's capture thread; they are the only protections, and no Hyprland emergency shortcut remains.

Run the tests from the repository root with `python3 -m pytest -q scripts/beamer`. The multi-format clipboard and echo prevention were also checked in isolated KWin. On the active Hyprland session, the connection to Jerogold, InputCapture activation and event delivery to Jerogold were observed. Return, real Hyprland injection, keyboard layout locks and changes, and clipboard transfer between machines still need verification before a permanent deployment.

## Niri

The local build described in `../../docs/NIRI.md` provides input capture with an independent one-second expiry and pointer placement. The same Beamer pressure and shortcut engine is retained. Effects use their original engine in native per-screen layer-shell surfaces; `layer-shell-qt`, Qt6Widgets and PySide6 are required. Niri's full socket remains on the host; only the dedicated brokers are accessible to the Flatpak.

Isolated Niri tests exercised capture through real virtual Wayland devices, key input, pointer recovery after expiry, effect surfaces and adapter loading in Beamer 1.5.19. Crossing and clipboard transfer between two computers still need real-world testing.
