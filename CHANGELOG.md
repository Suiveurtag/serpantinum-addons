# Changelog

All notable changes to this project are documented in this file.
The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/).

## [Unreleased]

### Added
- A "What's new" pop-up after each addons update, in the style of Serpantinum's, with the notes grouped by addon. Its size follows the release: overhaul, major, minor, or the compact `X.Y.Z-N` compatibility fix. Preview with IPC `addonsWhatsNew preview`.

### Changed
- Shell updates no longer break the shell: patches always start from stock files, an addon that no longer fits is skipped instead of stopping the whole install, and the patched shell is compiled in a temporary copy before it replaces anything. If nothing fits, the shell is left stock.

### Added
- The addons are re-applied automatically after a Serpantinum update and at login (`serpantinum-addons-repair` systemd units, `install.py --repair`), with a notification naming anything skipped.
- `addons.py` and `doctor` list the skipped addons.

### Fixed
- Bar, with Serpantinum 2.6: the actions module (launcher, settings and update buttons) loads again; the update icon can be hidden from the menu editor.
- Settings and Christmas, with Serpantinum 2.6.2: the addon tabs and the Christmas preset hook follow the new layout.
- Calendar, with Serpantinum 2.6: the mini calendar of the clock panel has its event dots, day selection and hover effect again, and Esc steps back through the agenda before closing the panel.

### Changed
- Christmas, with Serpantinum 2.6: the banner groups every Christmas effect. It switches the shell’s decorations (moved there from Settings → Theme), Christmas theme (now also a card in the theme grid), bar module styles and notification styles, and carries the shell’s garlands and scenery on its head. The network panel keeps the strings of lights, in place of the beams, around the shell’s own hub decorations. The AI tokens widget wears the shell’s card decorations.

### Removed
- Christmas: the addon’s bar garlands, desktop widget decorations and wrapped notifications, now covered by the shell.

### Added
- Christmas: the theme, module styles and notification styles are restored as they were when the banner is switched off; what is turned off by hand stays off; the shell’s Christmas preset switches the banner on.
- Christmas: the shell’s small garlands now use the addon’s lights (except on notifications); the clock panel no longer has lights along its top.
- Christmas: a new seasonal banner at the top of Addons → Banners. A glass bauble is the switch; it lights a string of C9 bulbs across the banner and opens the last door of an Advent calendar on Viggo Johansen's *Glade jul* (1891, public domain), and a garland drops over every screen. Across the shell: fairy lights in every bar section, lights, holly and bows on desktop widgets, a lit pine arch with a star, bauble sun and countdown on the clock panel, baubles hung under the launcher as you type, garlands and a wreathed hub in the network panel, a fireplace in the system panel, a cracker pulled while holding buttons, lights on the calendar, Santa's sleigh over the full agenda, a toy train on the day stream carrying a present per remaining event, ice plates and icicles on the clock panel below freezing, panels that open like presents (satin ribbons, a bow that pops in gold stars, holly on a corner), frost on hovered settings rows, a candlelight glint and gold stars on buttons (a bell swing on icon buttons, a cracker on hold-to-confirm buttons), lights that run around a window as it takes the focus, and a satin sash on notifications. Four light styles (Classic, Warm white, Candy cane, Nordic), a Twinkle switch and a switch per area. No falling snow. IPC `christmas`; `--without-christmas` removes it.

### Changed
- Snow Hush: Accumulate has separate Widgets, Bar and Shell surfaces switches (the two new ones start with the value Shell surfaces had). The engine rebuilds once.
- Snow Hush: snow follows the shape of round widgets (circle gauges, dials, discs, the round weather pill) and falls through widgets without a background, such as simple lyrics.
- Clawd: while he is off, the banner folds down to its terminal header, one text row at a time behind a front of ASCII static, and unfolds the same way when he wakes. The on/off control is now a large ╔═╗ button at the right of the header (centred underneath on a narrow card).
- Snow Hush: the banner is redesigned. It sits on the shell's own surfaces, font and corner radius, with a title set in Shrikhand and the artwork as a perforated stamp with a turning postmark. A snow globe is the on/off switch (it shakes when pressed, snows inside and across the card while on), and the engine's controls unfold in panels: square weather buttons, staircase gauges for intensity and opacity (opacity now reads low to high), accumulation buttons and the shell's toggles.
- Snow Hush: the banner takes the accent of the active effect (snow, autumn, rain, cherry blossom, Christmas, Halloween), with matching falling particles, stamp tint and globe emblem. Mixed sits apart as a switch over all kinds.
- Snow Hush: Halloween and the New Year switch, now labelled Festive, fold into the Snow tile as two small seals while Snow is not picked, and roll out of it when it is. Pressing Snow again leaves plain snow.
- Snow Hush: weather tiles no longer vanish, leaving only Snow, after the banner has been hidden or the engine republished its menu.
- Snow Hush: building the engine shows its steps (tools, source, patch, crates, compile `n / total`, link, install) with a progress bar, elapsed time and a CPU notice; the compile runs at low priority, and a failed build offers its log. Older cached engine builds are removed after a successful one.

### Removed
- Snow Hush: the snowball fight (snowmen in the wallpaper, the "Click a snowman…" hint and online invite rooms).

### Added
- Colour picker: with the Liquid Glass appearance, the expanded disc and its HEX and Back buttons are glass again, refracting the frozen capture.
- Calendar: Google Calendar (read/write) and iCal subscriptions. The clock panel (Super+S) gains a day stream underneath (the schedule strip of the original Imperative Dots, fed by the calendar), event dots in its mini calendar and a next-event countdown under the clock; it morphs into a full agenda (Super+G) with month, week, day and list views, search, drag to move or resize, an event editor (repeat, reminders, Meet link, colour), RSVP, offline edits and reminder notifications. Synced by the `serpantinum-gcal` user service; `--without-calendar` removes it. Super+I also opens the agenda directly. Accounts and preferences live in Settings → Calendar, which also has an *Enable calendar* switch.
- Calendar: advanced repeat options in the event editor. *Custom…* sets an interval and unit, weekdays, days of the month, a weekday of the month ("every 3rd Tuesday", "last Friday"), the last weekday or last day of the month, the months of a yearly series, and an end date or occurrence count; "Weekends" joins the presets. The backend now expands `BYSETPOS`, `WKST`, yearly `BYDAY`/`BYMONTHDAY` and `BYDAY` filters on daily rules, so such series from iCal feeds display correctly too.

- Clawd can be thrown: let go while moving the mouse and he keeps the hand's momentum, leaning into the flight (tumbling on a hard throw), bouncing off screen edges with no screen beyond, then skidding to a stop with a stumble. A very fast throw leaves a smoke trail; landing head first while tumbling bonks his head, bounces him upright and leaves him dizzy; a hard throw off a screen side or top triggers a fighting-game blast KO (a hit freeze, then a cel-shaded pixel blast tinted by his effort colour, with bolts, spikes, shock rings, sparks and lingering smoke while the screen shakes and punches in) and he comes back on the floor of his screen. IPC `play throw` tosses him.
- Clawd can be caught in mid-air: a press while he flies (thrown, dropped or hopping) grabs him on the spot, with a larger hit area while he is airborne. He snaps upright with wide eyes and his arms flung up, his legs swing on with the speed he had before settling into the hand (`drag_catch`), with a puff of dust and a stretch as strong as that speed; let go to drop him or throw him again.

## [2.1.4] - 2026-11-17

### Added
- Niri support for Clawd, Capri, desktop tools, settings and Beamer, alongside Hyprland. Some features require the locally built Niri compositor described in `docs/NIRI.md`; physical multi-monitor sessions and Beamer transfers between computers still need real-world validation.
- Boot intro: the native Serpantinum welcome replayed once per login (wipe, typed time-of-day greeting with your name, the logo filling with colour over "Serpantinum", then the desktop). Addons → General → "Skip intro at login" (off by default, with Preview and a sound switch); IPC `addonBootIntro play|skip|forget`.
- Clawd reacts to being shaken while dragged: he flails with his eyes squeezed shut (`drag_shake`), hangs limp and dizzy with stars circling his head once the shaking stops (`drag_dizzy`), and lands wobbling (`dizzy`) or, after a hard shake, plops on his bottom before getting up (`dizzy_fall`).
- AI Tokens: optional dashboard synchronization for the observed total and per-agent breakdown, with settings for its URL and password; the live indicator follows ongoing dashboard sessions.

### Changed
- Wallpaper accent controls have been reordered in theme settings.

### Fixed
- Clawd no longer intermittently remains attached to the pointer after a drag is released.
- Bar action panel bindings and the Quick Actions colour picker launch.
- Reinstalling the addons no longer fails on the bar action panel patch.

## [2.1.3] - 2026-11-13

### Changed
- The legacy calendar and its setting have been removed; the native calendar is used.
- The About page links to the Suiveurtag Serpantinum fork.

### Fixed
- Compatibility with Serpantinum 2.5: calendar sizing and seasonal effects, bar outlines, and the AI Tokens settings card.
- AI Tokens number grouping and wallpaper color generation.
- Clawd idle animation sprites and timing.
- A tool installed after login (Codex CLI through `npm install -g`, cargo, bun, nvm...) is now found without rebooting: the manager, `install.py` and the Clawd/Capri Codex chat add the usual per-user bin directories to PATH. Before, the addons reported "Codex CLI not found" until the next login.
- The installer no longer aborts when a system dependency is missing or fails to install (declined sudo, AUR-only or unpackaged tool, no supported package manager): it warns which feature stays off and installs the addons anyway. Node.js is only required when Clawd or Capri is selected, and the addons are chosen before the packages are checked.
- Beamer's package install no longer waits on an invisible sudo password prompt while the manager captures the output; it fails fast with the command to run yourself.

### Added
- Clawd idle fidgets (17 animations), played now and then while he rests: `yawn`, `stretch`, `scratch`, `sneeze`, `look_around`, `tap`, `shake`, `doze`, `bubble` (gum), `butterfly`, `yoyo`, `whistle`, `skip` (rope); seated `sit_sway` and `sit_gaze`; on a window top `perch_kick` and `perch_yawn`. They follow his mood (tired: yawns and nods; rain or snow: sneezes and shakes), favour yawns when his nap is near, never repeat twice in a row and stay off in performance mode.
- Clawd working loops: one more per tool family (`work_6` stacking crates, `edit_4` easel, `read_4` newspaper, `bash_4` rocket launch, `search_4` rummaging through a crate, `web_4` cloud download, `task_4` a mini Clawd on his head, `todo_4` sorting bars), plus `think_3` (light bulb) and `happy_3` (fist pump under a tick).

## [2.1.2] - 2026-11-02

### Added
- Clawd nightmares: "Ouroboros" (a serpent biting its tail, endless nested rings), "Blue screen" (Windows 10) and "Kernel panic" (Linux console, then the blue panic screen with Tux and a QR code).
- The 5-hour limit plays the nuke or a crash screen (a blue screen or a kernel panic), 50/50; `play bsod`, `play panic`, `play crash` and `play limit5` preview them.
- Clawd working loops: a third variant (and more) per tool family (`work_3`…`work_5`, `edit_3`, `read_3`, `bash_3`, `search_3`, `web_3`, `task_3`, `todo_3`), picked at random and never the one already playing.
- AI Tokens: a "Codex account total" setting (Addons → Tokens): the account's lifetime total across devices, or only the tokens run on this PC.

### Changed
- Custom cursor settings page reworked.
- The update error for a modified source checkout now suggests `git stash push -u` (keeps your changes) before the destructive reset.

## [2.1.1] - 2026-11-02

### Fixed
- Wallpaper colours: apply vibrant and vivid palette surfaces correctly.
- Matugen palette generation and the wallpaper accent preview.

## [2.1.0] - 2026-11-02

### Added
- Animated bar outlines (Addons → General, off by default): the bar button whose panel is open gets the v1 flowing outline; classic / button / minimal styles outline the button, other styles the whole module; grouped modules (clock + weather) share one outline around their group; the settings and launcher buttons are outlined while open; the AI tokens bar item is outlined on hover.
- AI Tokens card in Settings → Bar → Modules: a live preview and a toggle per provider (Codex, Claude, OpenCode, llama.cpp) to choose which ones the bar module shows on hover (Codex and Claude by default, at least one stays on).
- AI Tokens: the button that adds the widget in the widgets editor wears the flowing outline until you hover or use it (once per install).
- AI Tokens collector reacts to inotify instead of a 3 s poll: Codex, Claude Code, opencode and Hermes changes reach the widget in about 50 ms; llama.cpp is polled every second.
- Beamer (KVM) integration for Hyprland: launcher, clipboard bridge, click-through crossing effects on two screens; optional (`--without-beamer`).
- Clawd chat provider: choose Codex (default), an OpenAI-compatible API, or a local server (Ollama, llama.cpp, LM Studio) from the Clawd card.
- Clawd session watch: connect OpenCode and Hermes alongside Claude Code and Codex.

### Changed
- AI Tokens: the live dot pulses for Hermes and opencode (and llama.cpp) activity too, not only for Codex and Claude Code.
- The installer now installs missing prerequisites itself: `git`, `curl` and Python 3 (bootstrap script), then the required system packages with `pacman`, `dnf` or `xbps-install` (no confirmation question from the addons; `sudo` and the package manager still prompt). `--yes` no longer refuses to install them.
- The installer runs Serpantinum's official installer when Serpantinum is not installed, instead of stopping.
- Beamer launcher: the installer installs the addon's build tools but no longer fetches the Beamer Flatpak; without it the integration is skipped with a note.
- Addons tab: the Beamer row shows the Beamer logo and no longer lists the removed emergency shortcut (settings rows can now draw an addon's SVG as their icon); new icons for the weather-location and next-screen rows.

### Fixed
- Installer: a customised or commented `Super+Shift+S` screenshot line in the keybinds file no longer stops the install; the colour picker and window switching shortcuts are appended at the end of the file instead.
- AI Tokens digits: a new value arriving while a digit is still rolling no longer leaves the wheel parked between two digits.
- AI Tokens: an opencode session listed in both tables of its database keeps its larger total instead of the first one read.
- Beamer launcher: a stopped input bridge is reported as such, not as "clipboard bridge did not start".

### Removed
- Wallpaper Engine scene backgrounds (scenes, `we-layerd` bridge, installer, docs and tests). The feature will return later.
- Beamer: the `Super+Shift+F12` emergency release bind and its remote rescue shortcut (the block written by an earlier install is removed on the next install); the crossing relies on Beamer's own Escape hold instead.

## [2.0.1] - 2026-11-01

### Added
- AI Tokens: opt-in sources for opencode (read from its session database) and
  llama.cpp (`/metrics`, start `llama-server` with `--metrics`), plus
  today / week / month windows for Codex and Claude.
- AI Tokens: new logos for Claude Code, Codex, opencode and llama.cpp, and a token icon.
- Settings → Bar → Modules → Actions: "Show update icon" toggle.
- Addon badge on the wallpaper accents row, as in Claude mode.

### Changed
- Settings sidebar: addons now sit in their own separate group.
- Clawd journal: a click on a session row follows it, a double click raises its terminal.
- Capri and Clawd card wording updated ("Capricorn", "cute pal").
- Idle option "Codex mode" renamed to "Claude mode" (also in files patched by earlier releases).
- All project URLs now point to the renamed repository.
- README: Discord link, "Seasonal effects" naming, Appearance section removed.

### Fixed
- Shell freeze when switching to the Vibrant palette (circular visibility binding in the palette editor).
- Token digits: alpha is clamped, which stops the `setAlphaF` warnings flooding the log.
- Bar and widget module labels staying as raw translation keys when registered before translations loaded.
- Installer: the latest-release lookup now follows redirects (the repository was renamed).

## [2.0.0] - 2026-11-01

First public release.

### Added
- Clawd: pixel mascot for Claude Code, with hooks, status relay and chat.
- Capri: desktop companion with local (Ollama) and ChatGPT providers.
- Halloween: seasonal effects and night switch.
- AI Tokens: token counter widget with a background collector service.
- Wallpaper Engine backgrounds (scenes) with a dedicated user service.
- Mouse, cursors and trackpad: acceleration, custom cursors, spotlight, trackpad guard.
- Keybinds and keyboard layout settings.
- Monitors settings.
- Desktop tools: zoom, window outline, colour picker, frozen capture.
- Theme and colours generation.
- Appearance: Liquid Glass and classic blur.
- Network (Mullvad DNS) and idle settings.
- Startup applications management.
- Release tooling: one-line installer, in-shell update checks, uninstall,
  doctor and Serpantinum compatibility check (`compat.json`).
