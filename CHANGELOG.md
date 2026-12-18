# Changelog

All notable changes to this project are documented in this file.
The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/).

## [Unreleased]

## [2.2.8] - 2026-12-18

Needs Serpantinum 2.7.4.

### Added
- Clawd: eight ways to fly when you throw him: superhero, cannonball, cartwheel, panicked, delighted, swimming, lounging or tumbling, depending on the speed. He flattens against the screen edges, bounces when he is a ball, may panic at the top, and has five new landings.
- Clawd: Christmas, from his card or the Christmas banner. He wears his Santa hat, works on festive things (his letter to Santa, the naughty list, an elf's workshop, presents to wrap, gingerbread to ice…), has Christmas fidgets, decorates a fir and builds a snowman.
- Clawd plays in Snow Hush's snow: he walks on top of it, sinks into deep drifts, gets snow on his hat and shakes it off, throws snowballs at the cursor and at the screen, makes snow angels, dives head first into drifts and digs.

### Changed
- Christmas: the banner's “Clawd's Christmas hat” switch becomes “Christmas Clawd”, which turns on his whole Christmas.
- Calendar: the clock chip scans a list sorted once per change and the day rollover is checked every 30 seconds, only while the calendar is on.

### Known issues
- On Serpantinum 2.7.4 the installer skips frozen screenshots and capture settings, the Claude mode option of Do Not Disturb, SVG button icons, smooth brightness and its keys, network connection feedback, and some Christmas and Snow Hush decorations.

## [2.2.7] - 2026-12-17

Needs Serpantinum 2.7.3.

### Added
- Clawd: throwing him off the screen now sets off a blast that matches his effort, with its own for max, ultracode, ultra and persistent, and a stronger one for xhigh. Each level has its own colour, from the jet to the smoke.
- Clawd: long activities when he is left alone. He cooks, plays a video game, gardens, paints, plays the guitar, works out, stacks cubes, knits, watches a film, stargazes, meditates, sweeps and camps, for about a minute each and never quite the same way.

### Changed
- Clawd: changing to max, ultracode or ultra now charges up and detonates like Persistent, on a smaller scale, each with its own emblem: a rainbow sunburst, a `</>` of lightning, a golden crown, a spiral galaxy. Extra high gets a glint and three comets.
- Clawd: he is busy with an activity about half of his free time, faster or slower with his speed setting, and picks one that suits the hour, the weather and how tired he is.
- Settings open at once on the Banners tab: the banners are built in the background, top first, and fade in.
- Lighter Christmas effects: the fireplace flames and sparks, the network panel’s garland bulbs and the banner’s fairy lights are each drawn by one GPU shader.
- Clawd: his effort shows and auras are lighter on the GPU.

### Fixed
- The lockscreen fingerprint indicator stays visible while the fingerprint reader starts up.
- The Settings window can be dragged again from anywhere on it, over its controls too.
- The addons card in Settings → About shows again on Serpantinum 2.7.3.

### Removed
- Retired the Mullvad DNS option and its obsolete resolver script.

## [2.2.6] - 2026-12-13

Needs Serpantinum 2.7.3.

### Added
- Clawd: an infinity look for Codex’s new Persistent effort, with a galaxy in his body, endless comets and an ∞ halo over his head.
- Clawd: hover an effort level to preview its style.
- Clawd: changing effort now plays a show that grows with the level, with a themed one for max, ultracode and ultra.

### Fixed
- The update button and the addons card show again in Settings on Serpantinum 2.7.3.

### Known issues
- On Serpantinum 2.7.3 the installer skips smooth brightness and its keys, SVG button icons, the Claude mode option of Do Not Disturb, network connection feedback, and some Christmas and Snow Hush decorations.

## [2.2.5] - 2026-12-12

Needs Serpantinum 2.7.3.

### Added
- Adjust Kitty’s background opacity in the theme settings.
- Preview wallpaper colours on theme cards before applying a colour mode.
- Turn automatic connections to saved Wi-Fi networks on or off in Addons settings.

### Changed
- The DNS and Forget controls now animate in the network panel.
- The bar uses the shell’s package icon for addon updates.
- The next Google Calendar event animates into view when the calendar opens.

### Fixed
- The installer now handles the updated drag area and colour picker shortcuts.
- The Christmas decorations switch stays on the banner without appearing twice.
- After a Serpantinum 2.7.3 update, the repair service finds the running shell again and restarts it.

## [2.2.4] - 2026-12-10

Needs Serpantinum 2.7.3.

### Added
- Network panel: forget a saved Wi-Fi network. Hover a saved network and hold the trash button, or hold "Forget" in the bottom left corner for the connected one.
- Clawd: a new dream, "Silent night". Santa Clawd lights a Christmas tree, delivers presents in a sleigh pulled by rubber ducks, crosses the moon, and finds one last present with his name on it.
- Clawd: a new dream, "Pirate token". He hunts the Fortnite Pirate Shop token with Plundarrgh, then with Sir Oscar the Second, watches motivation TikToks, finds it, runs everywhere, empties the Item Shop and tries new skins, then wakes up and understands it was a dream: he cries (new `cry` strip), then he is sad.

### Fixed
- Compatibility with Serpantinum 2.7.3: desktop widgets load again and the settings tabs that changed upstream open correctly.
- Applying a preset no longer keeps Christmas, Halloween or the addon colour mode of the previous one when the preset does not set them.
- Clawd: bubbles, card, chat, journal and menu use a monospace font, so the box drawings stay aligned with any shell font.
- The Clawd and desktop drawing shortcuts follow the active shell after a Serpantinum update.

## [2.2.3-2] - 2026-12-06

Needs Serpantinum 2.7.2.

### Fixed
- Clean development checkouts can now find and install published addon updates.
- Source changes already installed in the shell no longer keep the update action stuck.

## [2.2.3-1] - 2026-12-05

### Fixed
- Weather: restore city name obfuscation on Serpantinum 2.7.2 without changing the new visibility rule.
- Christmas: turn on the banner after the built-in Christmas preset's staged settings have been applied, even when the preset settings are unchanged.

Validation: dry-run and targeted tests on Serpantinum 2.7.1 and 2.7.2. No live Quickshell/Hyprland validation for 2.7.2; the compatibility stamp is unchanged.

## [2.2.3] - 2026-12-03

Needs Serpantinum 2.7.1.

### Added
- Settings → About restores the shell update button when an update is available, with a terminal progress view based on the Serpantinum installer and powered by the incremental updater.

### Fixed
- After a shell update, the addons repair service finds the running versioned shell and restarts it after reapplying patches, so panels can load the newly registered components.
- The update terminal reports a missing terminal application and keeps authentication and restart prompts interactive.

## [2.2.2] - 2026-12-03

Needs Serpantinum 2.7.0.

### Added
- Network panel: a Wi-Fi or Bluetooth card breathes with the accent colour while it connects, and shakes with an error icon and the reason (wrong password, authentication timeout, out of range, no answer) when it fails.

### Changed
- Serpantinum 2.7's Automatic updates (Settings → General) start off: an update is only downloaded when you press the update button. Turning the setting on is kept.

### Fixed
- The installer no longer fails with "Permission denied" on Serpantinum 2.7, which installs its files read-only.
- The installer finds Serpantinum 2.7's versioned install (`versions/<id>`, linked as `current`).

## [2.2.1] - 2026-12-02

### Added
- Christmas: the blizzard lock screen intro (`christmas`) joins the lock intro pool with the banner, and leaves it when the banner is switched off.
- Christmas: Quick Actions and the System Monitor bar module get the addon's garland. Quick Actions' native top garland is replaced while the banner is on.
- A welcome card on the first install explains the addons, and its button opens their options.

### Changed
- Christmas: the update icon of the bar's actions module is a red bauble with a white glyph while the banner is on, for contrast.
- Animated bar outlines: only the clock and weather outline their whole group. Network, volume and battery outline themselves.
- Animated bar outlines: the description no longer mentions the AI Tokens item on hover.
- Banners: each banner is highlighted once, the first time it is unseen (the Banners tab first, then the new cards). An update does not replay the highlight.
- The "Update" outline moves from the bar icon to the "Update" chip of Bar → Modules → Buttons, played once.

## [2.2.0] - 2026-12-01

The Christmas update. Needs Serpantinum 2.6.2.

### Added
- Christmas: a seasonal banner at the top of Addons → Banners groups every Christmas effect. A glass bauble is the switch; it lights a string of C9 bulbs across the banner, opens the last door of an Advent calendar on Viggo Johansen's *Glade jul* (1891, public domain) and drops a garland over every screen.
- Christmas: the banner also switches the shell's own decorations (moved there from Settings → Theme), Christmas theme (now also a card in the theme grid), bar module style and notification style. Switching it off restores the previous ones, what is turned off by hand stays off, and the shell's Christmas preset switches the banner on.
- Christmas: the addon's lights replace the shell's small garlands (notifications keep theirs). A lit pine arch, a toy train on the day stream, ice below freezing and Santa's sleigh dress the clock panel and calendar; the system panel gets a fireplace, the launcher baubles and the network panel strings of lights. Panels open and close like presents, with frost on settings rows, gold stars on buttons, crackers on hold-to-confirm buttons and lights around the focused window. Four light styles, a Twinkle switch, a switch per area and an effect opacity slider. IPC `christmas`; `--without-christmas` removes it.
- Snow Hush: weather over the desktop from Addons → Banners, with snow, autumn leaves, rain and cherry blossom, plus Halloween and Festive variants of the snow. Intensity, opacity and accumulation on widgets, the bar, shell surfaces and the ground; snow follows the shape of round widgets. The first activation builds the engine, showing each step and its progress.
- Calendar: Google Calendar (read/write) and iCal subscriptions. The clock panel (Super+S) gains a day stream underneath (the schedule strip of the original Imperative Dots, fed by the calendar), event dots in its mini calendar and a next-event countdown under the clock; it morphs into a full agenda (Super+G) with month, week, day and list views, search, drag to move or resize, an event editor (repeat, reminders, Meet link, colour), RSVP, offline edits and reminder notifications. Synced by the `serpantinum-gcal` user service; `--without-calendar` removes it. Super+I also opens the agenda directly. Accounts and preferences live in Settings → Calendar, which also has an *Enable calendar* switch.
- Calendar: advanced repeat options in the event editor. *Custom…* sets an interval and unit, weekdays, days of the month, a weekday of the month ("every 3rd Tuesday", "last Friday"), the last weekday or last day of the month, the months of a yearly series, and an end date or occurrence count; "Weekends" joins the presets. The backend now expands `BYSETPOS`, `WKST`, yearly `BYDAY`/`BYMONTHDAY` and `BYDAY` filters on daily rules, so such series from iCal feeds display correctly too.
- Calendar: a setting for when the next-event badge shows under the clock (never, ahead of the event or only while it is ongoing).
- Clawd can be thrown: let go while moving the mouse and he keeps the hand's momentum, leaning into the flight (tumbling on a hard throw), bouncing off screen edges with no screen beyond, then skidding to a stop with a stumble. A very fast throw leaves a smoke trail; landing head first while tumbling bonks his head, bounces him upright and leaves him dizzy; a hard throw off a screen side or top triggers a fighting-game blast KO (a hit freeze, then a cel-shaded pixel blast tinted by his effort colour, with bolts, spikes, shock rings, sparks and lingering smoke while the screen shakes and punches in) and he comes back on the floor of his screen. IPC `play throw` tosses him.
- Clawd can be caught in mid-air: a press while he flies (thrown, dropped or hopping) grabs him on the spot, with a larger hit area while he is airborne. He snaps upright with wide eyes and his arms flung up, his legs swing on with the speed he had before settling into the hand (`drag_catch`), with a puff of dust and a stretch as strong as that speed; let go to drop him or throw him again.
- Capture settings (`Super+Shift+S`, then right-click the capture button): image format, video quality and frame rate.
- Quick Actions: choose the active screen edges for each screen.
- A "What's new" pop-up after each addons update, in the style of Serpantinum's, with the notes grouped by addon. Its size follows the release: overhaul, major, minor, or the compact `X.Y.Z-N` compatibility fix. Preview with IPC `addonsWhatsNew preview`.
- The addons are re-applied automatically after a Serpantinum update and at login (`serpantinum-addons-repair` systemd units, `install.py --repair`), with a notification naming anything skipped.
- `addons.py` and `doctor` list the skipped addons.

### Changed
- Shell updates no longer break the shell: patches always start from stock files, an addon that no longer fits is skipped instead of stopping the whole install, and the patched shell is compiled in a temporary copy before it replaces anything. If nothing fits, the shell is left stock.
- Smoother, lighter animations: several shell animations now follow the display's frame rate, hidden ones stop running, and panels load without blocking the shell.
- Colour picker: the circular picker and its transitions are redesigned, the screenshot tool's colour picker opens it too, and a click outside the disc picks another colour.
- Clawd: while he is off, the banner folds down to its terminal header, one text row at a time behind a front of ASCII static, and unfolds the same way when he wakes. The on/off control is now a large ╔═╗ button at the right of the header (centred underneath on a narrow card).

### Fixed
- Bar, with Serpantinum 2.6: the actions module (launcher, settings and update buttons) loads again; the update icon can be hidden from the menu editor.
- Settings, with Serpantinum 2.6.2: the addon tabs follow the new layout.
- Clawd can be dragged across an empty desktop.
- Desktop zoom, outside Niri: the overlay receives the pointer and the mouse wheel changes the zoom level.
- Keybinds: duplicate shortcuts left unchanged no longer block saving.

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
