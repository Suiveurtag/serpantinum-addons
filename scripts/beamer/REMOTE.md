# Beamer with Hyprland on a second computer

This integration is experimental; it targets the Beamer **1.5.18 or 1.5.19** user Flatpak and does not modify its settings or pairing. Install the integration on the other machine before testing the transfer. Both computers must use the **Beamer (Serpantinum)** launcher.

From a terminal in the graphical Hyprland session, run from this directory:

```sh
python3 remote_install.py --check
python3 remote_install.py
```

The first check reports missing prerequisites and writes nothing; the second creates the launcher but does not start Beamer. You need the Beamer 1.5.18 user Flatpak, `python-evdev`, read/write access to `/dev/uinput`, `hyprctl`, `wl-paste`, `cc`, `pkg-config`, the Wayland development tools and files, and the ext-data-control protocol. The installer changes no system permissions. Automatic setup requires Hyprland 0.57 or newer with its standard Lua configuration; otherwise it stops without overwriting it.

The installer adds an include for a separate file to `~/.config/hypr/hyprland.lua` and backs up the original. This file disables compositor blur only for the Beamer animation window. The installer reloads the configuration and, if it reports an error, immediately restores the original and keeps nothing.

If copying or creating the launcher fails after the Hyprland change, the installer removes files it created if they have not changed since. Files modified in the meantime are kept and listed explicitly, along with the Hyprland backup path; do not replace them automatically.

For initial tests, launch both instances manually with `BEAMER_CAPTURE_TIMEOUT=30 python3 ~/.local/share/beamer-hyprland-compat/launcher.py`: this releases capture automatically after 30 seconds. A real bidirectional and clipboard test is still required. To remove the launcher and helpers without touching Beamer or modified files: `python3 ~/.local/share/beamer-hyprland-compat/setup.py uninstall`. Remove the directory containing the code manually after checking it.
