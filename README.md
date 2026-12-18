# Serpantinum — personal addons v2

Addons pack for the [Serpantinum](https://github.com/Suiveurtag) desktop shell: Clawd, Capri, Seasonal effects, AI Tokens, cursors, keybinds, monitors and more.

**Discord:** <https://discord.gg/qwVDZAtJqE>

```sh
bash -c "$(curl -fsSL https://raw.githubusercontent.com/Suiveurtag/serpantinum-addons/main/install/install.sh)"
```

> **Note:** this is a personal project that I use daily. It is shared as is: it may be unstable, and updates and support are best effort. Large chunks of the code was written with vibe coding. Installation backs up every file it touches and can be undone, but review the changes and try them in your own setup before relying on them.

## Contents

1. [Compatibility](#compatibility)
2. [Prerequisites](#prerequisites)
3. [Installation and removal](#installation-and-removal)
4. [Troubleshooting](#troubleshooting)
5. [Releases and changelog](#releases-and-changelog)
6. [Feature list](#feature-list)
   1. [Clawd, coding agent mascot](#1-clawd-coding-agent-mascot)
   2. [Capri, desktop companion](#2-capri-desktop-companion)
   3. [Seasonal effects: Christmas, Snow Hush, Halloween](#3-seasonal-effects-christmas-snow-hush-halloween)
   4. [AI Tokens, token counter](#4-ai-tokens-token-counter)
   5. [Mouse, cursors and trackpad](#5-mouse-cursors-and-trackpad)
   6. [Keybinds and keyboard layout](#6-keybinds-and-keyboard-layout)
   7. [Monitors](#7-monitors)
   8. [Desktop tools](#8-desktop-tools)
   9. [Theme and colours](#9-theme-and-colours)
   10. [Network and idle](#10-network-and-idle)
   11. [Startup](#11-startup)
   12. [General settings (Addons → General)](#12-general-settings-addons--general)
   13. [Beamer (KVM across two PCs)](#13-beamer-kvm-across-two-pcs-on-hyprland)
   14. [Calendar (Google Calendar and iCal)](#14-calendar-google-calendar-and-ical)
7. [Keyboard shortcuts added](#keyboard-shortcuts-added)
8. [IPC commands](#ipc-commands)
9. [Tests and validation](#tests-and-validation)
10. [Development tools](#development-tools)
11. [Detailed documentation](#detailed-documentation)

## Compatibility

Policy: **always the latest Serpantinum release.** Each addons release records the Serpantinum version it was tested on (as `min` and `tested` in [`compat.json`](compat.json)). A newer Serpantinum only gives a warning (see [Shell updates](#shell-updates)); an older one is refused unless you pass `--force`.

| Component | Requirement |
| --- | --- |
| Serpantinum | Always use the newest version |
| Hyprland | 0.55 or newer, with Lua configuration |
| Quickshell | 0.3.0 or newer |

### Shell updates

Update Serpantinum as usual: the addons follow on their own.

- A systemd user watcher (`serpantinum-addons-repair.path`, plus a check at login) runs as soon as the Serpantinum installer has finished. It re-applies the addons, restarts the shell (a reload would keep old components in memory) and sends a notification.
- The Serpantinum updater only replaces the files its release changed, so the shell is briefly a mix of new and patched files. Patches are never applied on top of that: every file is first brought back to stock.
- An addon that no longer fits the new shell is **skipped**; the others are installed. The notification and `addons.py doctor` name it.
- Before anything reaches the installed shell, the result is compiled with Quickshell in a temporary copy. An addon whose QML does not load is skipped too.
- If nothing fits, or the result cannot be checked during an automatic repair, the shell is **left stock**. It is tried again after the next update.

`python3 install.py --repair` does the same by hand; its log is in `journalctl --user -u serpantinum-addons-repair`.

## Prerequisites

| Item | Use |
| --- | --- |
| Serpantinum installed (see [Compatibility](#compatibility)) | Shell modified by the installer |
| Hyprland with Lua configuration | Shortcuts, cursors, trackpad, zoom, outline (the click guard needs Hyprland 0.55+) |
| NetworkManager, `jq`, `matugen` | Network settings and colour generation |
| Python 3 with Pillow | Installer, colours, cursors |
| Node.js | Hooks and chat for Capri and Clawd |
| `grim`, `wl-copy` | Colour picker, frozen capture |
| `udevadm` | Trackpad detection |
| systemd (user session) | AI Tokens collector |
| Codex CLI (`codex login`) | Clawd chat and Capri's ChatGPT provider (subscription) |
| Ollama (optional) | Capri running locally |

You do not have to install these by hand. The installer installs what is missing: `git`, `curl` and Python 3 first, then (from the terminal manager) Serpantinum itself if it is absent, by running its official installer, and finally every required package above with `pacman`, `dnf` or `xbps-install`. `sudo` asks for your password and the package manager asks for its own confirmation. Codex CLI and Ollama are optional and are never installed for you.

## Installation and removal

### Install

```sh
bash -c "$(curl -fsSL https://raw.githubusercontent.com/Suiveurtag/serpantinum-addons/main/install/install.sh)"
```

This opens the terminal manager (`addons.py`). Extra arguments go after `_`, e.g. `... _ update`.

- Missing prerequisites are installed for you (see [Prerequisites](#prerequisites)). If Serpantinum is not installed, its own installer runs first (it is interactive and needs a terminal). `--yes` skips the addons questions, not the prompts of `sudo`, the package manager and the Serpantinum installer.
- Everything is built and compiled in a temporary copy first, then applied. An addon that does not fit your Serpantinum version is skipped and named; if none fits, the shell stays stock.
- Each modified file is backed up (dated) in `~/.local/share/serpantinum-addons-v2/backups/`.
- A second installation changes no file (idempotent).

### Update

- In the shell: the peach **Addons update** button at the bottom of the Settings sidebar (checked about hourly), or the addons card in Settings → About (hold to update).
- In a terminal: `bash -c "$(curl -fsSL https://raw.githubusercontent.com/Suiveurtag/serpantinum-addons/main/install/install.sh)" _ update`

### Reinstall

Shell updates are handled automatically (see [Shell updates](#shell-updates)). Reinstall to repair an installation by hand:

```sh
python3 addons.py reinstall          # from a clone
bash -c "$(curl -fsSL https://raw.githubusercontent.com/Suiveurtag/serpantinum-addons/main/install/install.sh)" _ reinstall
```

To install a specific release (rollback), add `--ref vX.Y.Z`.

### Uninstall

Settings → About → red **hold to uninstall** button (opens the terminal manager on Uninstall), or:

```sh
bash -c "$(curl -fsSL https://raw.githubusercontent.com/Suiveurtag/serpantinum-addons/main/install/install.sh)" _ uninstall
```

Uninstall restores the shell and removes the services, hooks and addon files. Your settings values and data (for example the AI Tokens database, backups) are **kept**; add `--purge` to remove them too.

### Partial removal

The other addons stay in place:

```sh
python3 install.py --without-halloween   # Halloween seasonal effects
python3 install.py --without-christmas   # Christmas lights and decorations
python3 install.py --without-capri       # Capri
python3 install.py --without-clawd       # Clawd (also removes its agent hooks and the status relay)
python3 install.py --without-tokens      # AI Tokens widget and its service (the database stays)
python3 install.py --without-calendar    # Calendar: clock panel hooks, agenda, Super+G and its sync service (account and cache stay)
python3 install.py --without-beamer      # Beamer integration (launcher, overlay rule)
serpantinum reload
```

Setting values stay in the configuration, dormant, and come back when you reinstall.

### Developer mode

```sh
git clone https://github.com/Suiveurtag/serpantinum-addons
cd serpantinum-addons-v2
python3 install.py && serpantinum reload
```

`python3 install.py --check` reports the changes and the skipped addons without touching the shell (`--json` for machines; exit 0 ok, even with skipped addons, 2 nothing can be installed, 3 another install is running). `SERPANTINUM_ADDONS_VERIFY=0` turns off the Quickshell compile check.

Patches always start from stock files, so they do not need to cope with earlier addon versions. To add a hook that may break independently, give it its own `run(...)` feature in `build_plan()` (`install.py`).

## Troubleshooting

- Run `python3 addons.py doctor --report`: it checks the installation and prints a report you can paste into an issue.
- Logs: `~/.local/state/serpantinum-addons-v2/logs/`.
- Quickshell shows a ghost or old shell after installing: run `serpantinum reload`.
- Open an issue on [GitHub](https://github.com/Suiveurtag/serpantinum-addons/issues) with the doctor report, your Serpantinum version and what you expected.

## Releases and changelog

See [`CHANGELOG.md`](CHANGELOG.md) and the [GitHub Releases](https://github.com/Suiveurtag/serpantinum-addons/releases). Maintainers: [`docs/releasing.md`](docs/releasing.md).

After each addons update, a "What's new" pop-up lists the changes per addon, once.

---

## Feature list

Ordered from the largest features to the smallest.

### 1. Clawd, coding agent mascot

Pixel companion for Claude Code, Codex, OpenCode and Hermes: a flat orange (`#D97757`) figure, drawn as PNG strips at whole-number scale without smoothing.

**Activation and settings (the "terminal" card in Addons → General)**
- Enable (off by default); scale from 2× to 8× (4× by default); walking speed (calm, normal, active); sleep delay from 1 to 60 minutes (5 by default); "Summon on this screen".
- `Super+Shift+L` toggles Clawd.
- When disabled: windows, timers and sockets are unloaded; only the hook socket stays.

**Interactions**
- Drag: he follows the pointer, including across screens; on release he falls onto whatever is under the drop point (top of a window or the bottom of the screen).
- Left click: small reaction; wakes him; opens or closes the session log (after 250 ms, so a double-click does not open the log).
- Double-click: opens the chat.
- Middle click: petting (petpet) with a hand for about 3 s, then hearts on the next click; during work he jumps, then carries on.
- Right click: ASCII menu — `> sleep` / `> wake`, `> revive`, `> dreams`, `> talk`, `> hide`, `> settings`; Escape or a click outside closes it.

**Autonomous life**
- Walks along the bottom of his screen (above the bar), blinks, watches the pointer, sits down, falls asleep after the configured delay.
- Idle fidgets (17): yawns, stretches, scratches his head, sneezes, taps his foot, shakes himself, nods off; blows a bubble of gum, plays with a yo-yo, skips rope, whistles, a butterfly lands on his head; seated he sways or watches a star; on a window he swings his legs. They follow his mood (tired: yawns; rain or snow: sneezes and shakes) and stop in performance mode.
- Performance mode: no exploring, no following, reduced window refresh.

**Windows and screens** (`world` switch, `windows`)
- Perches on top of floating windows, follows them when they move, walks along their visible edge, hesitates at the end of the run, jumps or comes back.
- When the window disappears, moves to another workspace, is covered, maximised or moved away: he falls and lands with `oops`.
- A quarter of his walks explore: jump onto a nearby window, watch from a window edge (`peek`), or walk toward the cursor.
- Window reactions: a window opens on his screen → he looks at it; a window closes near him → `startled`; focus changes → a glance; workspace change → he trips.
- Follows the cursor to another screen (`follow` switch) when he is free.

**Session watch**
- The card's `hooks` line connects Claude Code, Codex, OpenCode and Hermes; `stats` is Claude's status relay. Nothing changes until you click.
- Terminal command: `python3 scripts/clawd/hooks.py <status|install|uninstall> <claude|codex|opencode|hermes|statusline>`.
- Claude Code and Codex use their native hooks files. OpenCode installs a global plugin; Hermes installs and enables a plugin without tool overrides. Existing Clawd-owned files are dated backups before updates or removal.
- Each connector sends local session events (agent, event, session id, tool, directory name, terminal ancestor PIDs, short action target and model) to the shell socket. Start OpenCode and Hermes again after connecting or disconnecting.
- Privacy: prompts, answers and full tool inputs stay in the agent. The target is a short name (file name, program name, search pattern or URL host); it is never written to disk.

**What he shows for each event**

| Event | Clawd |
| --- | --- |
| Prompt submitted | `think` (three variants), then his work loop; new spinner verb |
| Tool failure | `oops`, then recovers |
| Permission request | `alert` + `⚠ permission · <folder>` |
| Waiting for an answer | `… waiting · <folder>` for 8 s |
| Turn finished | `happy` (three variants) + `✓ done · <folder>`; `celebrate` (confetti) after 3 min |
| Turn error (API, limit) | `sad` + `✗ error · <folder>` |
| Session start | `wave` (except after a compaction) |
| Compaction | `compact` |
| Cost crossing a 5 $ step | `coin` |
| 5 h or 7 d limit at 100 % | scene (see below) |

**Work loops by tool**

| Tool | Loops (picked at random, another one every 8–12 s) |
| --- | --- |
| `Read`, `NotebookRead`, `view_image` | reading (book / scroll / flying pages / newspaper) |
| `Edit`, `Write`, `MultiEdit`, `NotebookEdit`, `apply_patch` | writing (pencil / sheet with a diff / hammer and chisel / painting on an easel) |
| `Bash`, `exec_command`, `shell`… | terminal / scrolling output / progress bar / rocket launch |
| `Grep`, `Glob`, `LS`, `ToolSearch` | magnifier / sweeping the ground / binoculars / rummaging through a crate |
| `WebFetch`, `WebSearch` | globe / radio antenna / paper planes / cloud download |
| `Task`, `Agent`, `spawn_agent` | mini-Clawd / two mini-Clawds / megaphone / a mini-Clawd on his head |
| `TodoWrite`, `update_plan` | task list / ticked boxes / kanban / sorting bars |
| Others (MCP…) | keyboard / fast typing / juggling / coffee / gears / stacking crates |

- Events from a sub-agent do not replace the main thread's tool; after 5 s of calm on the main thread, he plays the sub-agent's tool.
- Typing speed depends on effort: low ×0.75, medium ×1, high ×1.25, xhigh, max and persistent ×1.5.
- Very full context (≥ 80 %) or 5 h limit ≥ 90 %: sometimes a `sweat` pause.

**Effort colours** (`colours` switch, shader recolouring of the body pixels only)

| Claude | Colour | Codex | Colour |
| --- | --- | --- | --- |
| low | yellow `#FFC107` | light | white |
| medium | green `#4EBA65` | medium | mint `#ACFFD8` |
| high | pale blue `#B1B9F9` | high | OpenAI blue `#0093FF` |
| xhigh | violet `#AF87FF` + white glint | extra high | red `#FF6363` |
| max | Claude Code colours scrolling | max | gold, glints, golden dust |
| ultracode | sky blue `#9BF6FF`, lightning | ultra | nebula and shooting stars |
| 2 sub-agents or more | "fake ultracode" in `#EB83FF` | persistent | infinity: galaxy, ∞ halo, endless comets |

Thrown hard off a screen edge, he explodes in the style and colour of his current effort: a bigger fire jet at xhigh, rainbow and confetti (Claude max), lightning (ultracode), gold coins (Codex max), a warp jump (ultra), a giant ∞ (persistent).

The effort settings are per level and per agent, in the **effort** line of the card. Each level name is drawn letter by letter, cycling through its colours like a terminal.

**Thoughts (bubble above his head)**
- `✻ Pondering… 1m 05s`: the glyph turns orange, the verb comes from the spinner verbs of the installed Claude Code (or a generic list), and the elapsed time since the prompt is shown.
- `full` mode: also shows, for 2.5 s, the action that just started (`Edit main.py`, `Bash npm`), and every 14 s the model, effort, context, cost and limits (alert colours in peach).
- `verbs` mode (verbs and time only) or `off`.
- Count of running sub-agents (`2 sub-agents · Haiku 5.5 · ctx 31%`); a `[n]` counter when several sessions are working.

**Session log** (left click on Clawd)
- List of Claude Code, Codex, OpenCode and Hermes sessions, most recent first, with state (●/○), alert/working/done, folder, role, tool, time and context.
- Clicking the circle follows a session or a sub-agent; clicking the rest of the row brings the terminal to the front.
- `☾ dreams` tab: the dream collection.

**Bubbles**: permission > error > done/waiting > notification/music; a lower-ranked bubble never replaces a higher one. Clicking a bubble brings the session's terminal forward. Terminals behind tmux or screen are not found.

**Statistics (`stats` line)**
- Makes Claude Code's status bar run the `clawd-status.js` relay, which sends model, effort, context (%, window size), cost, and 5 h and 7 d usage.
- If a status bar already existed, it is wrapped and keeps displaying; disconnecting restores it exactly.

**Shell integration** (`ClawdEvents.qml`)
- Current track title (`♪ <title>`, 28 characters at most).
- Spotify music above 90 % volume: dancing (`dance`, `vibe` with headphones, `twirl`, `wiggle`, `breakdance`) to the beat detected in the bass; registers as a Cava consumer.
- Notifications: he walks under the popups, looks up and reads; critical alerts and timers trigger an alert; Do Not Disturb only lets critical ones through.
- Low battery: tired; very low: urgent reaction; charging: applauds.
- Brightness ≤ 15 %: drowsy; muted sound: shh; launcher, clipboard and menus: he looks up.
- Clock on the hour: jumps to a clock widget and rings; rain or snow: `rain` mood (umbrella) or `snow` mood (shivers); active timer: a glance at the bar.
- He also walks on desktop widgets, which act as platforms like window tops.

**Chat** (`> talk`, double-click)
- Terminal beside him; Enter sends, Escape closes (history stays), a click outside also closes.
- `[look]` or `/look …` attaches a capture of the screen (JPEG 1280 px, on request, deleted after use). `[clear]` clears the conversation.
- Each message gets the shell context (active sessions, tool, cleaned target, quotas, time, mood), never commands or paths.
- Answers come from Codex CLI (ChatGPT subscription, low effort), isolated (read-only sandbox, tools and browser disabled, filtered environment, temporary directory deleted). History: 60 messages kept, 20 sent. 85 s budget, retry after 1.5 s if Codex is busy.
- He answers in the user's language; the interface stays in English.
- Setup: `codex login` once; the card shows `ChatGPT via Codex · signed in` or `run codex login`.

**Sleep and dreams**
- He falls asleep after the delay, in the classic way or (every other time) under a blanket (`sleep_blanket`).
- While asleep, events can happen: turning over, dreaming (a cloud above his head, clickable), talking in his sleep (a sentence in the thought bubble), sleepwalking on the ground.
- Dreams: "Rainbow surf" (surfing a wave of rainbow tokens) "Gemini" and "Ouroboros" (nightmares, startled at the end).
- The collection (`addonsV2ClawdDreams`) keeps the last 40 dreams; dreams never had appear as `? ???`.
- Waking after 15 min or more: groggy (`wake_groggy`).

**Quota scenes**
- 5 h limit at 100 %: nuclear scene (≈ 20 s), then he dies.
- 7 d limit at 100 %: singularity (≈ 37 s, he dies) or surge (≈ 41 s, he survives and recharges the week), chosen at random.
- Not triggered on the first reading (no explosion for a state already reached); once per window.
- Recharge (`recharge`) at the end of the 5 h window; silent 7 d reset.
- Codex: `scripts/clawd/codex_limits.py` reads the local logs every 30 s; `codex-resets.com` is queried every 60 s (announcements, scheduled resets, banked resets).
- Several close sources (less than 30 min apart) produce only one scene.

**Death and revival**
- After a scene: grey, on his back, crosses in his eyes, smoke. He no longer reacts to anything; his bubbles stay visible.
- Revives with `> revive`, when a new Claude Code, Codex, OpenCode or Hermes session starts (except after a compaction), or when the shell starts / is activated 3 h or more after his death. Revival takes about 9 s with a halo of light.

**Shaking**: shake him while dragging (quick back-and-forth) and he flails, eyes squeezed shut; stop and he hangs limp with rolling eyes and stars circling his head; drop him and he lands dizzy, wobbling (shaken hard: he plops on his bottom before getting up).

**Activities**: left alone, he spends about half of his time on little stories of 35 to 95 s that vary each time: he cooks and eats his soup, plays a video game until he beats the boss, grows a flower, paints, plays the guitar, lifts weights, stacks cubes, knits a scarf, watches a 3D film, stargazes (at night), meditates, sweeps, camps; at Christmas he also decorates a fir and builds a snowman. Shorter ones in between: book, cheering, bike, carrying, broom, rowing, fishing, campfire, binoculars, photo, nap. Not the last ones again, indoors when it rains, quiet ones when he is tired.

**Christmas** (card row `season`, or **Christmas Clawd** in the Christmas banner): his Santa hat (the cat ears poke out under it in catboy mode), festive work (a letter to Santa, the naughty list, an elf's workshop, Santa's sack, a snow globe, presents to wrap, gingerbread to ice, a list checked twice), festive fidgets (a bell, cocoa, a candy cane, a carol, a present to shake, a gingerbread man, a snowflake on his tongue), a fir to decorate and a snowman to build. Where Snow Hush's snow lies on his screen he walks on top of it, sinks into deep drifts, slows down in them, makes craters when he lands, gets snow on his hat and shakes it off, and plays: snowballs at the cursor and the screen, snow angels, head first into drifts, digging (row `snow`).

**Animations**: 170 strips (17 of them idle fidgets, 34 working loops, 4 for being shaken, 14 for being thrown, 27 for Christmas) plus 159 for his activities.

**IPC**
- `clawd toggle`, `appear`, `hide`, `play <name>` (animations, scenes, dreams), `state` (debug JSON).

**Documentation**: [`docs/clawd.md`](docs/clawd.md).

### 2. Capri, desktop companion

A small animated companion installed on the desktop, with an illustrated card in Addons → General.

**Activation and display**
- Switch in Settings; `Super+Shift+K` toggles the same option.
- `Ctrl+Alt+C` tucks her into her biochip (bottom-left corner) or brings her back out.
- Disabled: windows, timers, engine and Node helper are unloaded; the card stays a still image.
- Size: small (0.45), medium (0.6), large (0.8), applied immediately.
- On another screen: move, or follow the pointer between screens.
- Wandering, perching on windows and possessing windows (switch "wander / window effects").
- Independent reactions: jealousy of assistants and system reactions ("PC reactions").
- Resting place: a corner or the taskbar.
- Animations: automatic (follows the shell's performance mode), full, or reduced.
- Language: shell language, English, French, Spanish, Portuguese or Russian; falls back to English.
- Watched assistant: Codex, Claude Code, Antigravity or none (separate from the chat provider).
- Do Not Disturb (DND) mode: she no longer makes spontaneous reactions, but keeps counting hook events.

**Agent hooks (on request only)**
- Explicit connection to Claude Code, Codex and Antigravity, each with "Connect", "Disconnect" and "Check again".
- Only adds Capri's commands, backs up the file before changing it (`*.capri-backup-*`), respects `CLAUDE_CONFIG_DIR`, `CODEX_HOME` and `AGY_CONFIG_DIR`.
- Nothing is installed when the settings open, when Capri is activated, or at installation.
- The bridge listens only on `127.0.0.1:47823` and rejects requests coming from a browser.

**Menu (right click)**
- Teleport, satellite, demo, "How does it work?", talk, "Look at my screen", AI model choice, "Make her yours", report, reminders, tuck away, size, screen, sound, wander/possess/jealousy/PC, "Look at my screen from time to time", resting place, animations, monitoring, hooks, language, quit.
- "How does it work?": she points with her arm to "Where is Claude?" (the window of the last prompt), "Claude folder" (opens `~/.claude`, `~/.codex` or `~/.gemini/config` and selects the hooks file), "Where is my icon?" (no bar icon on this shell), "Plug me in", talk, customise.
- Welcome: first run or missing hooks, she offers to connect; otherwise "Capri online".

**Chat setup ("Set her up with her")**
- Locally with Ollama: starts `ollama serve` if needed, downloads a model with a progress bar (gemma3:4b or llama3.2, the bigger one first if the machine allows it), Ollama cloud models if signed in.
- Online without an account: Pollinations.
- Pasted API key: masked while typing, verified, kept in the helper state (0600).
- "Free with Ollama": opens a terminal (`$TERMINAL`, xdg-terminal-exec, kitty, foot…) that runs `ollama launch claude|codex`, after its hooks.
- Without Ollama installed: she opens the download page.

**Providers**
- Ollama, LM Studio, llama.cpp / vLLM, Pollinations, OpenRouter, OpenAI, Groq, Gemini, DeepSeek, Mistral, any compatible HTTP server, Claude Code, ChatGPT / Codex.
- Keyed services ask for their own credentials. An online provider receives the conversation; the chat says so ("local" or "online").
- ChatGPT / Codex: `codex login`, then choose **ChatGPT**; Capri checks the connection, with no credentials form. Isolated calls (empty temporary directory, read-only sandbox, user configuration ignored, hooks, memories, plugins, execution tools and browser disabled).
- Saving is verified; the previous configuration is restored if it fails.

**Looking at the screen**
- "Look at my screen" menu entry, or "look at my screen" in her chat.
- First time: she asks where to send the image (local AI or an online service).
- Capture with `grim` on her screen, 1280 px wide at most, JPEG kept in memory for two minutes at most, never on disk; with ChatGPT, passed to `codex exec -i` from a temporary directory that is deleted afterwards.
- "From time to time" option: every 8 to 15 minutes when you are present and on another window.
- Needs a vision-capable model (gemma3, ChatGPT, Gemini, OpenAI); otherwise she says so and stops.

**Chat and memory**
- History and remembered facts are stored in `~/.local/state/serpantinum/capri/{chat,memory}.json` (folder 0700, files 0600).
- "Forget our conversations" clears the history and the Claude session; facts stay editable separately.
- "Make her yours": name, persona, remembered facts and custom lines; the menu also offers the guided version.

**Sounds**
- 18 signals (teleport, done, alert, error, hello, voice blips, tic, star, landing, takeoff, lightning, charge, possession, launch, fall, reminder, jealousy) synthesised as WAV by `scripts/build-capri-sounds.py`, played with QtMultimedia.
- Replace them with your own files (`done.mp3`, `alert.wav`, `.ogg`, `.m4a`…) in `~/.config/serpantinum/capri/sounds/`; the folder opens from the Sound menu.
- Muted from the menu (`addonsV2CapriMuted`).

**Known limits**: a full-screen app can cover the companion or its editor; leaving full screen or choosing another screen makes her visible again.

**Documentation**: [`docs/capri.md`](docs/capri.md).

### 3. Seasonal effects: Christmas, Snow Hush, Halloween

#### Christmas

Christmas lives at the top of **Addons → Banners**. Every Christmas effect is grouped there. Press the glass bauble: it swings, the garlands and scenery on the banner head light up, and the last door of an Advent calendar swings open on Viggo Johansen’s *Glade jul* (1891, public domain). The same moment drops a long garland over the top of every screen for about three seconds. Nothing falls from the sky: Snow Hush already does that.

Once on, the banner unfolds three panels:

- **Shell**: Serpantinum’s own Christmas (decorations, theme, bar module style, notification style), all on with the banner and each switchable. The theme can still be changed in Settings → Theme.
- **Lights**: Classic (red, gold, green, blue C9 bulbs), Warm white, Candy cane and Nordic, plus **Twinkle** (bulbs breathe and one sparkles now and then; off keeps them steady).
- **Decorations** (the addon’s own effects), each switchable:
  - **Christmas Clawd** (with Clawd installed): his Santa hat, festive animations and games in Snow Hush's snow (the same setting as his card's `season` row).
  - **Fireside system panel**: flames in the battery box follow the power profile, with sparks while charging. Holding a hold-to-confirm button lights bulbs along it and pulls a cracker apart until it snaps.
  - **Network garlands**: in the network panel, strings of lights replace the beams from the hub to each device (the hub wears the shell’s decorations).
  - **Launcher baubles**: every letter you type hangs a bauble under the launcher, erasing one drops and bursts it, and stars spill when the results collapse.
  - **Festive clock & calendar**: Santa's sleigh swoops over the full calendar as it opens and as you move through the months; a toy train travels from event to event on the day stream under the clock, its signal posts turning green as it arrives, with a present for each event still to come (press the engine to whistle). It changes over when you pick another day, loads up under a departure sign before the first event, and naps beside a snowman on free days; in the clock panel the sun arc becomes a pine arch lit up to a star, the sun a bauble, with a countdown under the date; the lights ripple every minute and the star bursts on the hour or when pressed. The calendar gets lights, holly and stars on 24 and 25 December. Below 0 °C the panel freezes over, with ice crystallising from its corners and icicles.
  - **Gift-wrapped panels**: every panel (network, clock, system, settings, music, launcher…; not the wallpaper picker) opens like a present. Two satin ribbons cross it, the bow pops in a puff of gold stars, the ribbons are pulled off the edges and more often than not a sprig of holly settles on a corner away from the bar, picked at random (Settings always gets one, top left).
  - **Frosted settings**: frost crystals grow across the settings row under the pointer and melt when it leaves.
  - **Sparkling buttons**: a glint of candlelight runs across a button on hover; a press bursts gold stars from under the pointer, an icon button rings once like a bell, and a hold-to-confirm button pulls a cracker (stars and paper confetti).
  - **Lit windows** (Hyprland): when a window takes the focus, lights run along its top from the middle, down both sides and meet again at the bottom, then fade.

Lights twinkle on one shared clock at about 12 Hz that only runs while a string is on screen, and every other effect is loaded only for the moment it plays; the performance mode of Settings → General keeps the decorations but stills them. `--without-christmas` removes the layer.

#### Snow Hush

Snow Hush lives in **Addons → Banners**. Press the snow globe to start the weather, then pick Snow, Autumn leaves, Rain or Cherry Blossom from the tiles below it. With Snow picked, Halloween and Festive unfold from its tile, and the emblem inside the globe follows the active effect. Festive brings the decorated fir and fireworks even outside the holidays. The banner expands when enabled and exposes Snowhush’s live controls, including intensity, opacity, accumulation and Cherry Blossom. Under **Accumulate**, **Widgets**, **Bar** and **Shell surfaces** (the dock and open shell panels) are separate switches, independent of app windows. Widgets collect snow when their display has no visible app windows, along the shape they paint: round gauges, dials and discs catch it on their curve, while faces drawn on the bare wallpaper (text, digital clocks, visualizers, simple lyrics, timers, snake) and cards at zero element opacity let it fall through. With **Accumulate → Ground** enabled, some flakes pass window ledges and reach the floor. Native fullscreen windows show the effect by default. With **Christmas Clawd** on, Clawd walks on the snow it lays, sinks into it and plays in it (see Clawd above).

The first activation builds the pinned Snowhush Linux source with Serpantinum’s geometry bridge. It uses Git, Rust/Cargo, curl, a C compiler, pkg-config and the Wayland development libraries. The banner shows each build step with a progress bar and elapsed time; the compile keeps the CPU busy for a few minutes at low priority (`nice 10`), and pressing the globe again cancels it. Subsequent launches use the cached build, and older cached builds are removed once a new one succeeds. Snowhush's online snowball fight (snowmen in the wallpaper, invite links) is disabled in this build. The addon starts with the shell when enabled, tracks the static wallpaper on each display, and keeps a separate profile from a standalone installation. Window and pointer behavior depend on the compositor's support in [Snowhush for Linux](https://github.com/mbezruchko/Snowhush/tree/v0.14.0/linux). Snowhush uses the [PolyForm Noncommercial License](https://github.com/mbezruchko/Snowhush/blob/v0.14.0/LICENSE).

#### Halloween

Optional layer, no change to the background. Two independent switches: **Addons → Halloween effects** (motion) and **Theme → Seasonal · Halloween** (the "Halloween Night" palette with the moon illustration).

**Palette and surfaces**
- Smoky surfaces (`#171216`, burnt maroon `#2b2026`), warm lights (ember `#cd7745`, candle ivory `#e9b77c`), cold lights (moonlight `#acb3cb`).
- The theme stays in place when the effects are off; the normal palette is never overwritten.

**Settings and panels**
- Directional haze on each Settings line, under the controls.
- Glowing hearth at the bottom of important panels; reactive cobwebs in the corner of Settings.
- Engraved celestial dial with three distant points and bats perched on the clock.
- Major actions (play/pause…) have bat silhouettes (1.75 s exit); on sustained hover, a new leak every 4.2 s with a 1.6 s debounce.
- Pulsing halo on control buttons; energy on system actions; hold: confirmation energy.

**Music**
- Cover crown reacting to the bass.
- Glass glint on the cover at every track change.
- The Play/Pause button gains an electric outline, then an enlarged fleuron.

**System, network, widgets**
- Conductive currents around power profiles; energy vapour on loaded controls.
- Network: real vector conduits between the core and the cards; packets travelling along them; Wi-Fi as warm waves, Bluetooth as cold motion, Ethernet straight.
- Widgets: clock halo, gauge filaments, weather haze, music ribbon, moving reflections.

**Launcher, OSD, lock, sound**
- Launcher: bats and branching lightning when it opens and at every change of results (380 ms limit).
- Volume/brightness: teardrop-shaped souls (eight pools), directional mist in the lines, sound vapour.
- Lock: veil adjusted to authentication and failure; focus light on the password field.

**Directional openings and background**
- Each panel (Settings, clock, music, network, sound, system, backgrounds, notifications, launcher) opens with bats leaving from the correct edge; the bats follow 2.05 s paths.
- Silhouettes cross the background from time to time (every 3.2 to 8 s), when their surface is visible.

**Bar and notifications**
- Each vertical or horizontal module gets an ember; selected modules have a small hanging bat. No change in width or clicks.
- Notification cards: two candles and a warm under-light; actions and expiry stay native.

**Intro**
- At startup or on activation: a 3.9 s intro (eclipsed moon, lightning, wider bird flight, vapour, two flames). Cancelled on shutdown or in performance mode.

**Performance mode and shutdown**
- Performance: still atmosphere, no ambient motion, no bursts.
- Disabled: all effects, loops and clocks are unloaded; the selected theme stays.
- Moon switch: new moon = off, full ember moon = on, with keyboard and accessibility support.

**Documentation**: [`docs/halloween.md`](docs/halloween.md).

### 4. AI Tokens, token counter

Native widget (type `tokens`, "AI Tokens") and bar module.

**Display**
- Widget: large token total (rolling counter), Codex and Claude totals, live indicator and the state of each source. Added from the widget editor.
- Bar module: Settings → Bar → Modules → "AI Tokens", to drag into a zone. Horizontal bar: rolling total, hover to see the split by provider. Vertical bar: compact total (`5.55B`).
- Hover providers: the "AI Tokens" card in Settings → Bar → Modules has a live preview and a toggle per provider (Codex and Claude by default; OpenCode and llama.cpp available; at least one stays on).
- Live indicator: lights up for 8 s after each token event.

**Calculation**
- **Codex**: base = the account's lifetime total (`codex app-server` → `account/usage/read`, using the existing Codex login); plus the local logs in `~/.codex/sessions`, counted by changes in `total_token_usage`; replayed and duplicated sub-agent entries are counted only once.
- **Claude Code**: `~/.claude/projects` (sub-agents included), deduplicated by `message.id` + `requestId`; tokens = input + output + cache creation + cache read. `stats-cache.json` is deliberately ignored.
- If the account is unreachable: the last known value is kept, and the total never drops; without any base, `0` marked "no account total" and the total marked as partial.
- Claude history older than the transcripts Claude Code keeps cannot be recovered; the card shows `local since <date>`.

**Collector**
- `scripts/tokens/collector.py` (standard library only), user service `serpantinum-tokens.service`, installed and enabled by `install.py`.
- SQLite database in WAL mode in `~/.local/state/serpantinum/tokens/` (folder 0700); `state.json` (0600) read by the widget.
- Costs: inotify-driven scan (3 s safety net, llama.cpp polled every 1 s), account sync every 10 min (backs off up to 1 h on failure). systemd limits: 300 MB, lower priority.
- Corrupt database: renamed `tokens.db.corrupt-<time>` and rebuilt from the logs and the account.
- `state.json` older than 150 s: the widget shows `collector stopped`.
- Commands: `collector.py status`, `collector.py once`, `systemctl --user status serpantinum-tokens`.

**Documentation**: [`docs/tokens.md`](docs/tokens.md).

### 5. Mouse, cursors and trackpad

Tab **Addons → Mouse** (sub-tab "Mouse").

**Cursor themes**
- Installed Xcursor themes, with sizes from 16 to 128 px.
- Import of theme archives (zip, tar.gz); the imported theme is kept locally.
- 31 customisable pointer roles: arrow, help, progress, busy, hand, text, vertical text, cross, cell, move, input, forbidden, copy, alias, resizing (east-west, north-south, diagonals, edges and corners), zoom in and out, context menu, pencil.
- Formats: animated PNG, GIF and WebP, Windows `.cur` and `.ani`, Xcursor; the click point is adjustable visually.
- Animated preview of each role.
- "Normal select": the same cursor for every role, without losing customisations.
- Reset a role, discard pending changes, export a reusable archive to `~/Downloads` (`.tar.gz`).
- Immediate application for a full theme or restoring default icons; other changes go through "Apply".
- Each scheme gets a unique theme name, so applications reload the modified cursors.
- Sync: Hyprland (`env.lua`, `hyprctl setcursor`), GTK 2/3/4, Qt/KDE (`kcminputrc`), XWayland (`Xresources`), xsettingsd, D-Bus and systemd, gsettings, Flatpak. Applications that draw their own pointer keep it.
- Full rollback on a Hyprland configuration error.
- Restart applications that cache cursors.

**Mouse acceleration** (Addons → Mouse)
- Switches Hyprland between adaptive (`adaptive`) and flat (`flat`) acceleration, for mice only.
- Saved in `serpantinum_mouse_acceleration.lua`, applied when Hyprland reloads.

**Mouse spotlight** (`Super+Shift+M`)
- Animated circular halo around the pointer, which converges on entry and fades on exit; the rest of each screen darkens.
- Click or Escape closes; the closing click is consumed.
- Scroll wheel: resizes the circle (saved).
- Settings: radius (35 to 350 px, 95 by default) and background darkness (0 to 100 %, 35 % by default, cubic Bézier curve).
- Pointer tracking only runs while it is shown and needs an active Hyprland session.
- Shortcut editable from the "Shortcut" button (opens Keybinds, searches `addonMouseSpotlight`).

**Trackpad** (Addons → Mouse)
- Pointer speed (slider from -1 to 1, step 0.05).
- "Disable trackpad while typing": native libinput protection against accidental movement and taps.
- "Disable clicks while typing": Lua guard that ignores left, right and middle clicks while typing and for 600 ms after the last release; movement remains possible; Ctrl, Alt and Super are not affected. The text is never recorded or sent.
- Only trackpads recognised by udev are configured; mice and TrackPoints are untouched.
- Saved in `serpantinum_trackpad.lua`; backup and rollback on error.

**Documentation**: none separate; see this section.

### 6. Keybinds and keyboard layout

**Shortcut editor**
- List of `hl.bind` bindings from `keybinds.lua`, search across shortcuts and commands.
- Edit by clicking: record a combination (press the keys, Escape to confirm), type (`bind`), action (`exec` or other), command, sliding edit button.
- Add, delete, save; refuses duplicates and empty commands.
- Lua actions, options and generated workspace loops are kept as they are.
- Changes made outside the editor are detected: you must reload before saving.
- Workspaces: `SUPER + 1` to `SUPER + 0` buttons.

**Keyboard layout** (selector at the top of the tab)
- Several installed XKB layouts, in the chosen order; search by language or XKB code.
- `Alt+Shift` switches layout (option `grp:alt_shift_toggle`, enabled only when several layouts are chosen).
- Remove a layout (at least one must remain), applied immediately and saved in `settings.lua`, keeping the other XKB options.
- Rollback if Hyprland reports an error.

### 7. Monitors

- Screen layout: drag and drop, snapping to the edges of other screens (screens never overlap), screen list, screen selector.
- Resolution cards with common names (4K UHD, WUXGA, UWQHD, DCI 4K…), sorted from largest to smallest; choosing a resolution automatically picks the closest refresh rate.
- Refresh rate slider, with the available values.
- Rotation: an 8-position dial (0°, 90°, 180°, 270° and their flipped versions).
- Numeric X/Y position in logical pixels.
- Preview of a single screen; animation of changes.
- "Apply" writes `~/.config/hypr/config/monitors.lua`, reloads Hyprland and restores the previous file on error. If the connected screens changed, it refuses and asks you to reload.

### 8. Desktop tools

**On-screen drawing** (`Super+Shift+D`)
- Annotation layer on the active screen, with a toolbar at the bottom (`P` freehand pencil, `C` ellipse, `R` rectangle, `E` stroke eraser).
- Left button: draw; right-button drag: erase strokes; scroll wheel: stroke thickness.
- `Ctrl+Z` undo, `Ctrl+Shift+Z` redo, `Delete` clears all, `Escape` or the shortcut closes and discards the session.
- Listed in the passive addons; shortcut editable (`addonDesktopDraw` in Keybinds).

**Desktop zoom** (`Super+Shift+Z`)
- Live magnifier around the pointer (1× to 6×); the wheel moves the zoom without scrolling the application underneath.
- Clicks pass through the zoom.
- `Escape` or the shortcut restores the previous zoom; the last chosen level is remembered.
- Session cursor settings are restored when the zoom closes or the shell reloads.
- Needs Hyprland with Lua configuration. Shortcut editable (`addonDesktopZoom`).

**Colour picker** (`Super+Shift+C` or the eyedropper in quick actions)
- Freezes the current screen, outline animation in the theme colours and a compact HEX preview.
- A click expands the HEX, RGB and HSL copy buttons; a confirmation animation closes the picker after copying.
- Escape closes; Enter picks the colour and copies the HEX.
- Needs `grim` and `wl-copy`.

**Frozen capture**
- Frozen screen capture (`Super+Shift+S`), cropped from the frozen image (`crop_frozen_screenshot.py`), with temporary files deleted at the end.

**Capture settings** (`Super+Shift+S`, then right-click the round capture button)
- Image: default PNG, compact PNG with identical pixels, or JPEG at quality 90.
- Video: Compact, Auto, Ultra, or lossless MKV (FFV1 video and FLAC audio via `wf-recorder`). Choose Auto, 30 or 60 FPS.
- The photo and video settings are remembered separately.

**Windows and screens**
- `Super+Tab`: next screen, pointer moved to the centre of that screen (`mouse-next-monitor-center.sh`).
- `Alt+Tab`: next window on the current screen and workspace, brought to the front.

### 9. Theme and colours

- **Vibrant**: real accent colours sampled from the wallpaper.
- **Vivid**: keeps Vibrant's hue and raises saturation and brightness.
- Surfaces and text keep the shell palette for readability; the synthetic Matugen templates also update application colours.
- Vibrant and Vivid tiles use the same tiles, selection and animations as the shell themes.
- **Accent editor** (Theme, in Vibrant or Vivid mode): drag a point on the wallpaper to choose where each colour is sampled from; double-click (or right-click the swatch) to restore it.
- Choices are saved per wallpaper in `~/.local/state/serpantinum/addons_v2_palette_overrides.json`.
- A video wallpaper uses its starting image for Matugen.
- Matugen mode follows the native generator.

### 10. Network and idle

**"Claude mode" idle setting** (Settings → Idle)
- Extra option: when "Do Not Disturb" (Keep Awake) is active, also blocks system suspend and lid close.
- Off by default; only visible and usable on laptops (UPower detection).
- Keeps the session and network alive during long tasks, downloads and AI streams.

### 11. Startup

- Tab next to Keybinds, also reachable from the built-in panel `Super+Shift+P`.
- List of commands launched once when the session starts (`discord`, for example).
- Add, edit, delete, search; same editor as Keybinds.
- Saved in `~/.config/hypr/config/serpantinum_startup.json`, generates `serpantinum_startup.lua` (`hl.on("hyprland.start", …)`). A configuration error restores the previous files.

### 12. General settings (Addons → General)

- **Themed window outline**: thin Hyprland border in the colours of the active palette, seasonal colours included. Off by default.
- **Skip intro at login**: the native Serpantinum welcome plays once when the shell opens after you log in, never on a shell reload. Turn this on to skip it automatically at every login. Any key or click also skips the intro while it is playing. **Preview** plays it now; a second switch mutes its sounds. Off by default.
- **Hide weather location**: the city name in the weather widget is continuously scrambled (random characters), without changing the data.
- **Animated bar outlines**: the bar button whose panel is open gets a flowing outline in the theme colours (the whole module for the styles that have no button, one shared outline for grouped modules such as clock + weather); the settings and launcher buttons are outlined while open, and the AI Tokens bar item on hover. Off by default.
- **Passive addons**: list of tools without a switch, with their shortcut (Capri, Clawd, drawing, zoom, colour picker, capture, monitors, shortcuts, Beamer, Vibrant/Vivid).
- **Halloween**: switch for the seasonal effects (see [Halloween](#halloween)).
- **Capri** and **Clawd**: cards with a switch and options (see above).
- The lines are findable in the Settings search (including collapsed options).

---

### 13. Beamer (KVM across two PCs on Hyprland)

Makes the Flatpak [Beamer](https://flathub.org/apps/uk.co.kalkman.beamer) 1.5.18 work with a Hyprland shell: the pointer and keyboard cross to the other PC and back, and the clipboard is shared. Optional: installed with the other addons unless you pass `--without-beamer`; skipped quietly when Flatpak or Beamer is missing (the installer installs its build tools but never fetches the Flatpak itself — install Beamer from Flathub first).

- **Launcher**: "Beamer (Serpantinum)" desktop entry (`scripts/beamer/setup.py install`), which patches Beamer at run time without touching its Flatpak files (Hyprland capture and injection, clipboard bridge, effect fix).
- **Crossing effects with two screens**: the transparent overlay is click-through, drawn in the right coordinates and anchored to the leftmost monitor by a window rule (no blur, pinned).
- **Second PC**: `scripts/beamer/REMOTE.md` (bundle built by `package_remote.py`). Clipboard details: `scripts/beamer/CLIPBOARD.md`.

### 14. Calendar (Google Calendar and iCal)

A full calendar inside the clock panel. Google Calendar is read/write (your own OAuth client, set up from Settings → Calendar in about three minutes); any iCal / webcal link (Outlook, iCloud, school timetables, public holidays…) is added read only.

**Clock panel (Super+S)**
- A day stream under the clock (ported from the schedule module of the original Imperative Dots): one block per event, sized by its duration, overlapping events on separate lanes, a red marker for now, hover on the free time between events to see how long it lasts, all-day events as chips. Click a block to open it in the agenda; the ongoing one is lit.
- Colour dots under each day of the mini calendar; click a day to show its stream (click again to come back to today).
- A *next event* pill under the clock: title and a rolling countdown ("in 25 min", "now · 20 min left"), breathing dot when it is close.

**Agenda (expand button, Super+G, or a reminder's *Open*)**
- The clock panel morphs into the agenda; the back arrow (or Super+S) morphs it back.
- Month, week, day and list views; search across titles, places and notes (`/`).
- Create (button, `N`, double click, or drag across empty hours), edit, duplicate, delete with *Undo*. Drag an event to move it, drag its bottom edge to resize it (15 min snapping); recurring events ask *this event* or *the whole series*.
- Editor: calendar, all-day, dates and times, repeat (presets and a custom editor: every N days/weeks/months/years, weekdays, days of the month, "3rd Tuesday", last weekday, months, end date or count), popup reminders, location, Google Meet link, event colour, busy/free, notes.
- Event card: time, recurrence, place (opens maps), *Join* for Meet / Zoom / Teams links, guests with their answers, RSVP (yes / maybe / no), notes with links.
- Sidebar: mini month, calendar toggles, account and sync state. The gear opens Settings → Calendar. Keys: ←/→ period, `T` today, `M` `W` `D` `L` views, Esc closes the topmost card.

**Settings → Calendar** (`serpantinum settings addon_calendar`)
- *Enable calendar*: turn the whole feature off without uninstalling it (native clock panel back, Super+G / Super+I inert, sync service stopped).
- Google account (connect with your own OAuth client, disconnect), iCal subscriptions, reminder notifications, week start and the calendar new events go to.

**Sync and reminders**
- `scripts/gcal/gcal.py` (standard library only) as the user service `serpantinum-gcal.service`: syncs every 5 minutes (3 months back, 13 ahead, extended when you browse further), replays edits made offline, and sends reminder notifications (with *Join* and *Open* actions).
- Edits are shown immediately and written to Google in the background; an edit Google refuses is reported and rolled back at the next sync.
- Refresh token and client secret in the keyring (`secret-tool`), with a 0600 file fallback; cache in `~/.local/state/serpantinum/gcal/`.

**Documentation**: [`docs/calendar.md`](docs/calendar.md).

---

## Keyboard shortcuts added

| Shortcut | Action |
| --- | --- |
| `Super+Shift+K` | Show / hide Capri |
| `Ctrl+Alt+C` | Tuck away / bring back Capri (biochip) |
| `Super+Shift+L` | Show / hide Clawd |
| `Super+Shift+D` | On-screen drawing |
| `Super+Shift+Z` | Desktop zoom |
| `Super+Shift+M` | Mouse spotlight |
| `Super+Shift+C` | Colour picker |
| `Super+G` | Calendar agenda (Super+S opens the clock panel and its day stream) |
| `Super+I` | Opens the calendar agenda directly (same as Super+G) |
| `Super+Shift+S` | Screenshot (frozen, corrected version) |
| `Super+Tab` | Next screen, pointer to its centre |
| `Alt+Tab` | Next window on the current screen |
| `Alt+Shift` | Next keyboard layout (if several) |
| Scroll wheel (zoom open) | Adjust the zoom |

All shortcuts are editable in **Keybinds** (search the addon name, for example `capri`, `clawd`, `addonDesktopZoom`). User changes are kept when you reinstall.

## IPC commands

All go through the shell:

```sh
SHELL_QML=~/.local/share/serpantinum/src/quickshell/Shell.qml
quickshell -p "$SHELL_QML" ipc call capri toggle
quickshell -p "$SHELL_QML" ipc call clawd toggle
quickshell -p "$SHELL_QML" ipc call clawd appear     # "show" is read by the CLI as "ipc show"
quickshell -p "$SHELL_QML" ipc call clawd hide
quickshell -p "$SHELL_QML" ipc call clawd play walk  # ok / unknown / off
quickshell -p "$SHELL_QML" ipc call clawd state      # debug JSON
quickshell -p "$SHELL_QML" ipc call addonColorPicker toggle
quickshell -p "$SHELL_QML" ipc call addonDesktopDraw toggle
quickshell -p "$SHELL_QML" ipc call addonDesktopZoom toggle
quickshell -p "$SHELL_QML" ipc call addonDesktopZoom zoomIn
quickshell -p "$SHELL_QML" ipc call addonDesktopZoom zoomOut
quickshell -p "$SHELL_QML" ipc call addonMouseSpotlight toggle
quickshell -p "$SHELL_QML" ipc call addonsWhatsNew preview # replay the "What's new" pop-up
quickshell -p "$SHELL_QML" ipc call addonBootIntro play    # also: skip, forget (replay at the next shell start)
quickshell -p "$SHELL_QML" ipc call addonCalendar toggle   # also: open, newEvent, sync, openEvent <id>
quickshell -p "$SHELL_QML" ipc call christmas toggle       # also: setEnabled true, setLights warm, setArea windows false, intro, status
```

## Tests and validation

```sh
python3 -m unittest discover -s tests -v                 # once Serpantinum is installed
python3 -m unittest discover -s tests -p test_tokens.py -v
python3 -m unittest tests.test_release tests.test_release_ui tests.test_manager tests.test_uninstall -v
python3 scripts/clawd/sprites.py --check                  # Clawd sprites up to date
```

- The tests cover native theme integration, tab order and idempotence, preservation of Lua actions, external-edit conflicts, Capri (settings, chat, hooks, guide, AI configuration), Clawd (states, chat, dreams, effort colours), seasonal effects (Qt lifecycle), cursors, zoom, magnifier, trackpad, window and bar outlines, the AI Tokens bar card, installation and removal, release/update logic (`test_release`), the in-shell update UI (`test_release_ui`), the terminal manager (`test_manager`) and uninstall (`test_uninstall`).
- Validation in a real session (captures, interactions, logs) is described in the detailed documents.

## Development tools

| Script | Role |
| --- | --- |
| `scripts/build-capri-assets.py` | Generates Capri's assets |
| `scripts/build-capri-sounds.py` | Synthesises Capri's sounds as WAV |
| `scripts/build-seasonal-shaders.py` | Recompiles the Halloween shaders (`.qsb`) |
| `scripts/christmas/shaders.py` | Recompiles the Christmas shaders (lights, frost; `--check` verifies) |
| `scripts/clawd/sprites.py` | Generates Clawd's sprites from ASCII images and from the activities drawn in `scripts/clawd/activities/` (`--check` verifies) |
| `scripts/clawd/shaders.py` | Recompiles Clawd's shaders |
| `scripts/clawd/codex_limits.py` | Reads Codex limits from local logs |
| `scripts/clawd/verbs.py` | Reads the spinner verbs of the installed Claude Code |
| `scripts/clawd/hooks.py` | Installs / removes the agent hooks and the status relay |
| `scripts/colors.py` | Extracts colours from the wallpaper (Vibrant / Vivid) |
| `scripts/control.py` | Backend for shortcuts, screens and keyboard layout |
| `scripts/startup.py` | Backend for startup |
| `scripts/trackpad.py`, `scripts/mouse_acceleration.py` | Backends for the trackpad and acceleration |
| `scripts/custom_cursor.py`, `scripts/cursor_images.py` | Cursor themes and image conversion |
| `scripts/desktop_zoom.py`, `scripts/mouse_spotlight.py`, `scripts/window_outline.py` | Zoom, spotlight, outline |
| `scripts/crop_frozen_screenshot.py`, `scripts/tokens/collector.py` | Frozen capture, token collector |
| `scripts/release.py` | Cuts a release (`--dry-run` to rehearse; see `docs/releasing.md`) |

## Detailed documentation

- [`docs/clawd.md`](docs/clawd.md) — Clawd: controls, sprites, scenes, validation
- [`docs/capri.md`](docs/capri.md) — Capri: controls, hooks, providers, validation
- [`docs/christmas.md`](docs/christmas.md) — Christmas: design, hooks, performance and validation
- [`docs/halloween.md`](docs/halloween.md) — Halloween effects: design and validation
- [`docs/tokens.md`](docs/tokens.md) — AI Tokens: sources, calculation, recovery
- [`docs/calendar.md`](docs/calendar.md) — Calendar: Google setup, iCal, sync, troubleshooting
- [`docs/releasing.md`](docs/releasing.md) — Releasing: versions, changelog, compatibility, rollback
