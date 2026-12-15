#!/usr/bin/env python3
"""Install only v2 addons, preserving upstream files and unrelated v1 work.

Usage: install.py [--without-halloween|--without-christmas|--without-capri|--without-clawd|--without-tokens|--without-calendar|--without-beamer]
                  [--check] [--json] [--force] | --repair | --uninstall [--purge]
An addon that no longer fits the installed shell is skipped; the others are installed.
Exit codes: 0 ok (possibly with skipped addons), 2 nothing could be installed, 3 another install is running.
"""
import argparse
import contextlib
import difflib
import textwrap
import fcntl
import hashlib
import importlib.util
import json
import os
import re
import shlex
import shutil
import stat
import subprocess
import sys
import tempfile
import time
import urllib.error
import urllib.request
import agenda
import animation_perf
import capri
import capture_settings
import christmas
import pristine
import repair
import verify
import clawd
import bar_outline
import network_feedback
import network_forget
import bootintro
import release_ui
import seasonal
import snowhush
import tokens
import userpath
import seasonal_surfaces
from datetime import datetime, timezone
from pathlib import Path

SOURCE = Path(__file__).resolve().parent
MARK = 'serpantinum-addons-v2'
ISSUES = 'https://github.com/Suiveurtag/serpantinum-addons/issues'
UPSTREAM_RAW = 'https://raw.githubusercontent.com/ilyamiro/serpantinum'
NO_SERVICES = 'SERPANTINUM_ADDONS_NO_SERVICES'   # set to skip systemctl / agent-hook side effects (tests)


def _load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


release = _load('addons_release', SOURCE/'scripts/addons_release.py')


def configure_paths():
    """Resolve every side-effecting location from the environment (HOME, XDG_*, SERPANTINUM_HOME) at call time."""
    global HOME, DATA, CONFIG, QS, LIVE_QS, DEPLOY
    HOME = Path.home()
    DATA = Path(os.environ.get('XDG_DATA_HOME') or HOME/'.local/share')
    CONFIG = Path(os.environ.get('XDG_CONFIG_HOME') or HOME/'.config')
    home = Path(os.environ.get('SERPANTINUM_HOME') or DATA/'serpantinum')
    # Serpantinum 2.7+ keeps each release under versions/<id> and points `current` at it.
    if not os.environ.get('SERPANTINUM_HOME') and (home/'current'/'src/quickshell').is_dir():
        home = home/'current'
    QS = home/'src/quickshell'
    DEPLOY = DATA/'serpantinum-addons-v2'
    LIVE_QS = None


def shell_qml():
    """Return the canonical installed Shell.qml path required by Quickshell IPC."""
    return ((LIVE_QS or QS)/'Shell.qml').resolve()


configure_paths()


def services_enabled():
    return not os.environ.get(NO_SERVICES)


class InstallError(ValueError):
    """An expected failure (unsupported upstream, busy lock, ...). Never shown as a traceback."""
    code = 2

    def __init__(self, message, file=None, patch=None, hint=None, code=None):
        super().__init__(message)
        self.message, self.file, self.patch, self.hint = message, file, patch, hint
        if code is not None:
            self.code = code

    def as_dict(self):
        return {'file': self.file, 'patch': self.patch, 'message': self.message, 'hint': self.hint}


class InstallBusy(InstallError):
    code = 3


def default_hint(message, file):
    if 'already in use' in message:
        return 'Free or rebind that shortcut in your Hyprland keybinds.lua, then run the installer again. Nothing was modified.'
    if 'mismatch' in message:
        return 'Rebuild the shader packages as the message says, then run the installer again. Nothing was modified.'
    version = release.serpantinum_state()['version'] or 'this version'
    tested = ((release.load_compat(SOURCE/'compat.json').get('serpantinum') or {}).get('tested')) or 'an older release'
    return (f'Serpantinum {version} changed {file or "a patched file"}; these addons are tested with {tested}. Nothing was modified. '
            f'Check for an addons update or run `addons.py doctor --report` and open an issue at {ISSUES}')


def show_path(path):
    """Short, stable name of a path for messages and the manifest: relative to the shell folder when inside src/."""
    path = Path(path)
    if path == keybinds_path():
        return 'hypr/config/keybinds.lua'
    try:
        return os.path.normpath(os.path.relpath(path, QS))
    except ValueError:
        return str(path)


def patch_file(path, transform, text=None):
    """Run one patch on one file; every failure becomes an InstallError tied to that file."""
    name = getattr(transform, '__name__', 'patch')
    try:
        if text is None:
            text = read(path)
        return transform(text)
    except InstallError as error:
        error.file = error.file or show_path(path)
        error.patch = error.patch or name
        error.hint = error.hint or default_hint(error.message, error.file)
        raise
    except Exception as error:
        message = str(error) or type(error).__name__
        raise InstallError(message, show_path(path), name, default_hint(message, show_path(path))) from error


def read(path):
    try:
        return Path(path).read_text(encoding='utf-8')
    except OSError as error:
        raise InstallError(f'Cannot read {show_path(path)}: {error.strerror or error}', show_path(path),
                           hint=default_hint('file missing', show_path(path))) from error


def payload_text(name):
    try:
        return (SOURCE/'payload'/name).read_text(encoding='utf-8')
    except OSError as error:
        raise InstallError(f'Addon payload file missing: payload/{name}', f'payload/{name}',
                           hint='This copy of the addons is incomplete; update or re-clone the repository.') from error


def keybinds_path():
    return CONFIG/'hypr/config/keybinds.lua'


def shader_package_name(folder, stem='atmosphere'):
    source = folder/(stem + '.frag')
    package = folder/(stem + '.frag.qsb')
    manifest = json.loads((folder/'manifest.json').read_text())
    source_hash = hashlib.sha256(source.read_bytes()).hexdigest()
    package_hash = hashlib.sha256(package.read_bytes()).hexdigest()
    if manifest.get('source_sha256') != source_hash or manifest.get('package_sha256') != package_hash:
        raise InstallError(f'Shader {stem} source/package mismatch; run python3 scripts/build-seasonal-shaders.py')
    return stem + '.' + package_hash[:12] + '.frag.qsb'


def patch_guide(text):
    import re
    addons_entry = '        { id: "Addons", key: "addons", name: "Addons", icon: "󰐱", file: "AddonsTab.qml", iconOffsetX: 0 },'
    addons_entry_with_subtabs = '''        { id: "Addons", key: "addons", name: "Addons", icon: "󰐱", file: "AddonsTab.qml", iconOffsetX: 0,
            subtabs: [
                { id: "AddonsGeneral", key: "addons_general", name: "General", icon: "󰒓", file: "AddonsTab.qml", iconOffsetX: 0 },
                { id: "AddonsMouse", key: "addons_mouse", name: "Mouse", icon: "󰍽", file: "AddonsMouseTab.qml", iconOffsetX: 0 },
                { id: "AddonsBanners", key: "addons_banners", name: "Banners", icon: "󰓻", file: "AddonsBannersTab.qml", iconOffsetX: 0 }
            ]
        },'''
    # v2.2.8 moved guide navigation and content into a model-driven loader.
    # Register addon tabs in that model so upstream handles the sidebar and content.
    # 2.6.1 renamed the literal list to tabsDefinition and derives tabsModel from it.
    if re.search(r'property var tabs(?:Model|Definition): \[', text):
        if addons_entry in text:
            text = text.replace(addons_entry, addons_entry_with_subtabs, 1)
        if '// BEGIN serpantinum-addons-v2 tabs' not in text:
            anchor = '        { id: "About", key: "about", name: "About", icon: "󰋽", file: "AboutTab.qml", iconOffsetX: 0 }'
            block = '''        // BEGIN serpantinum-addons-v2 tabs
''' + addons_entry_with_subtabs + '''
        { id: "Monitors", key: "addon_monitors", name: "Monitors", icon: "󰍹", file: "AddonMonitorsTab.qml", iconOffsetX: 0 },
        { id: "Keybinds", key: "addon_keybinds", name: "Keybinds", icon: "󰌌", file: "AddonKeybindsTab.qml", iconOffsetX: 0 },
        // END serpantinum-addons-v2 tabs
'''
            if text.count(anchor) == 1:
                text = text.replace(anchor, block + anchor, 1)
            else:
                # Recent upstream Guide versions omit iconOffsetX from model
                # entries, so keep the About row as the insertion anchor by
                # its stable identity and file instead of its full formatting.
                about = re.compile(
                    r'(?m)^[ \t]*\{ id: "About", key: "about", name: "About", '
                    r'icon: "[^"]+"(?:, separatorBefore: true)?, file: "AboutTab\.qml"(?:, iconOffsetX: 0)? \},?$'
                )
                matches = list(about.finditer(text))
                if len(matches) != 1:
                    raise InstallError('Guide tabs model anchor changed')
                match = matches[0]
                text = text[:match.start()] + block + match.group(0) + text[match.end():]
        banners_entry = '                { id: "AddonsBanners", key: "addons_banners", name: "Banners", icon: "󰓻", file: "AddonsBannersTab.qml", iconOffsetX: 0 }'
        mouse_entry = '                { id: "AddonsMouse", key: "addons_mouse", name: "Mouse", icon: "󰍽", file: "AddonsMouseTab.qml", iconOffsetX: 0 }'
        if banners_entry not in text:
            if text.count(mouse_entry) != 1: raise InstallError('Guide addons mouse subtab anchor changed')
            text = text.replace(mouse_entry, mouse_entry + ',\n' + banners_entry, 1)
        # Added after the first release, so existing tab blocks gain it on reinstall.
        keybinds_entry = '        { id: "Keybinds", key: "addon_keybinds", name: "Keybinds", icon: "󰌌", file: "AddonKeybindsTab.qml", iconOffsetX: 0 },'
        startup_entry = '        { id: "Startup", key: "addon_startup", name: "Startup", icon: "󰐥", file: "AddonStartupTab.qml", iconOffsetX: 0 },'
        if startup_entry not in text:
            if text.count(keybinds_entry) != 1: raise InstallError('Guide keybinds tab anchor changed')
            text = text.replace(keybinds_entry, keybinds_entry + '\n' + startup_entry, 1)
        old ='                return I18n.t("guide.tabs." + (t.key || t.id).toLowerCase(), t.name || t.id);'
        new = '''                let key = "guide.tabs." + (t.key || t.id).toLowerCase();
                let label = I18n.t(key);
                return label && label !== key ? label : (t.name || t.id);'''
        old_model_title = '''    function tabTitle(model) {
        return I18n.t("guide.tabs." + (model.key || model.id).toLowerCase());
    }'''
        new_model_title = '''    function tabTitle(model) {
        let key = "guide.tabs." + (model.key || model.id).toLowerCase();
        let label = I18n.t(key);
        return label && label !== key ? label : (model.name || model.id);
    }'''
        if old in text:
            text = text.replace(old, new, 1)
        elif old_model_title in text:
            text = text.replace(old_model_title, new_model_title, 1)
        elif (new not in text and new_model_title not in text
              and 'return translated === translationKey ? (t.name || t.id) : translated;' not in text
              and 'return translated && translated !== translationKey ? translated : (t.name || t.id);' not in text):
            raise InstallError('Guide tab title fallback anchor changed')
        old_subtab = '                        return I18n.t("guide.tabs." + (st.key || st.id).toLowerCase(), st.name || st.id);'
        new_subtab = '''                        let key = "guide.tabs." + (st.key || st.id).toLowerCase();
                        let label = I18n.t(key);
                        return label && label !== key ? label : (st.name || st.id);'''
        if old_subtab in text:
            text = text.replace(old_subtab, new_subtab, 1)
        elif new_subtab not in text and new_model_title not in text:
            raise InstallError('Guide subtab title fallback anchor changed')
        # Earlier deployed patches already used this resolver form.
        text = text.replace(
            'return translated === translationKey ? (t.name || t.id) : translated;',
            'return translated && translated !== translationKey ? translated : (t.name || t.id);')
        # Addons get their own separated group; Wellbeing and Idle stay together above it.
        if 'separatorBefore: true, file: "AddonsTab.qml"' not in text:
            if text.count('icon: "󰐱", file: "AddonsTab.qml"') != 1: raise InstallError('Guide addons separator anchor changed')
            text = text.replace('icon: "󰐱", file: "AddonsTab.qml"', 'icon: "󰐱", separatorBefore: true, file: "AddonsTab.qml"', 1)
        return text
    # Migrate our first revision while leaving every upstream tab intact.
    text = re.sub(r'        // BEGIN serpantinum-addons-v2 tabs.*?        // END serpantinum-addons-v2 tabs[\s,]*(?=    \])', '', text, flags=re.S)
    text = re.sub(r'\n                                // BEGIN serpantinum-addons-v2 sidebar.*?                                // END serpantinum-addons-v2 sidebar\n', '', text, flags=re.S)
    text = text.replace('tabAbout, tabAddonAddons, tabAddonMonitors, tabAddonKeybinds', 'tabAbout')
    anchor = '        { id: "About", key: "about", name: "About", icon: "󰋽", file: "AboutTab.qml", iconOffsetX: 0 }'
    text = text.replace(anchor + ',\n', anchor + '\n')
    if text.count(anchor) != 1: raise InstallError('Guide tabs anchor changed')
    block = '''        // BEGIN serpantinum-addons-v2 tabs
''' + addons_entry_with_subtabs + '''
        { id: "Monitors", key: "addon_monitors", name: "Monitors", icon: "󰍹", file: "AddonMonitorsTab.qml", iconOffsetX: 0 },
        { id: "Keybinds", key: "addon_keybinds", name: "Keybinds", icon: "󰌌", file: "AddonKeybindsTab.qml", iconOffsetX: 0 },
        // END serpantinum-addons-v2 tabs
'''
    # End marker sits before About now; remove it separately on later installs.
    text = re.sub(r'        // BEGIN serpantinum-addons-v2 tabs.*?        // END serpantinum-addons-v2 tabs\n', '', text, flags=re.S)
    text = text.replace(anchor, block + anchor, 1)
    # I18n.t's second parameter is interpolation data, not a fallback string.
    # If a language pack has no addon tab key it returns the key itself, which
    # is why the Guide displayed `guide.tabs.addons` in the sidebar.
    old_title = 'return I18n.t("guide.tabs." + (t.key || t.id).toLowerCase(), t.name || t.id);'
    new_title = '''let translationKey = "guide.tabs." + (t.key || t.id).toLowerCase();
                let translated = I18n.t(translationKey);
                return translated === translationKey ? (t.name || t.id) : translated;'''
    text = text.replace(old_title, new_title)
    text = text.replace(
        'I18n.t("guide.tabs." + (tabDelegate.modelData.key || tabDelegate.modelData.id).toLowerCase(), tabDelegate.modelData.name || tabDelegate.modelData.id)',
        'root.resolveTabTitle(tabDelegate.modelData.key || tabDelegate.modelData.id)')
    legacy_sidebar_anchor = '                                Rectangle {\n                                    id: tabAbout'
    if legacy_sidebar_anchor not in text:
        # Newer Guide versions build their sidebar directly from tabsModel.
        if 'tabAbout' not in text: return text
        raise InstallError('Guide sidebar anchor changed')
    start = text.index(legacy_sidebar_anchor)
    depth = 0
    for stop in range(start, len(text)):
        if text[stop] == '{': depth += 1
        elif text[stop] == '}':
            depth -= 1
            if depth == 0: break
    original = text[start:stop + 1]
    # About's prior index can be 11 (first install) or 14 (reinstall).
    original = original.replace('(14)', '(11)').replace('[14]', '[11]').replace('=== 14', '=== 11').replace('= 14;', '= 11;')
    blocks = []
    for index, name, icon in [(11, 'Addons', '󰐱'), (12, 'Monitors', '󰍹'), (13, 'Keybinds', '󰌌')]:
        entry = original.replace('tabAbout', 'tabAddon' + name).replace('(11)', '(' + str(index) + ')').replace('[11]', '[' + str(index) + ']').replace('=== 11', '=== ' + str(index)).replace('= 11;', '= ' + str(index) + ';').replace('I18n.t("guide.tabs.about", "About")', '"' + name + '"').replace('"󰋽"', '"' + icon + '"')
        blocks.append(entry)
    about = original.replace('(11)', '(14)').replace('[11]', '[14]').replace('=== 11', '=== 14').replace('= 11;', '= 14;')
    sidebar = '\n                                // BEGIN serpantinum-addons-v2 sidebar\n' + '\n'.join(blocks) + '\n                                // END serpantinum-addons-v2 sidebar\n'
    text = text[:start] + sidebar + about + text[stop + 1:]
    return text.replace('                                    tabAbout\n', '                                    tabAddonAddons, tabAddonMonitors, tabAddonKeybinds, tabAbout\n', 1)


def patch_guide_sidebar(text):
    """Addon tabs have no translation key: show their name instead. I18n.t's second argument is not a fallback."""
    def label(match):
        indent, entry = match['indent'], match['entry']
        return (f'{indent}text: {{\n'
                f'{indent}    const key = "guide.tabs." + ({entry}.key || {entry}.id).toLowerCase();\n'
                f'{indent}    const label = I18n.t(key);\n'
                f'{indent}    return label && label !== key ? label : ({entry}.name || {entry}.id);\n'
                f'{indent}}}')
    # Whatever the sidebar calls the entry it is drawing (tabDelegate.modelData, subtabItem.modelData, subRow.entry...).
    return re.sub(r'(?m)^(?P<indent>[ \t]*)text: I18n\.t\("guide\.tabs\." \+ \((?P<entry>[\w.]+)\.key \|\| (?P=entry)\.id\)\.toLowerCase\(\), '
                  r'(?P=entry)\.name \|\| (?P=entry)\.id\)$', label, text)


def patch_idle_tab(text):
    if 'import QtQuick.Effects' not in text:
        text = text.replace('import QtQuick\n', 'import QtQuick\nimport QtQuick.Effects\n', 1)
    if 'import Quickshell.Services.UPower' not in text:
        text = text.replace('import Quickshell\n', 'import Quickshell\nimport Quickshell.Services.UPower\n', 1)
    laptop_property = '    readonly property bool codexModeAvailable: UPower.displayDevice.ready ? UPower.displayDevice.isLaptopBattery : !SystemInfo.isDesktop'
    if laptop_property not in text:
        anchor = '    property var actionIdsList:'
        if text.count(anchor) != 1: raise InstallError('Idle laptop detection anchor changed')
        text = text.replace(anchor, laptop_property + '\n\n' + anchor, 1)
    marker = 'settingId: "idle_manual_system_awake"'
    rectangle_anchor = '            Rectangle {\n                Layout.fillWidth: true\n                implicitHeight: actionsBoxCol.implicitHeight + rootObj.s(24)'
    if text.count(rectangle_anchor) != 1: raise InstallError('Do Not Disturb companion option anchor changed')
    if marker in text:
        option_start = text.rfind('            SettingsRow {', 0, text.index(marker))
        if option_start < 0: raise InstallError('Do Not Disturb companion option boundaries changed')
        option_start = text.rfind('\n', 0, option_start) + 1
        depth = 0
        option_end = -1
        for index in range(text.index('{', option_start), len(text)):
            if text[index] == '{': depth += 1
            elif text[index] == '}':
                depth -= 1
                if depth == 0:
                    option_end = index + 1
                    break
        if option_end < 0: raise InstallError('Do Not Disturb companion option boundaries changed')
        option = text[option_start:option_end]
        text = text[:option_start].rstrip() + '\n' + text[option_end:].lstrip('\n')
        option = option.replace('searchKeywords: "keep awake suspend lid closed download network"', 'searchKeywords: "claude mode codex keep awake suspend lid closed download network ai workflow"', 1)
        option = option.replace('title: "Keep system awake"', 'title: "Claude mode"', 1)
        # Files patched by an earlier release still carry the old name.
        option = option.replace('title: "Codex mode"', 'title: "Claude mode"', 1)
        option = option.replace('searchKeywords: "codex mode keep awake', 'searchKeywords: "claude mode codex keep awake', 1)
        option = option.replace('                icon: "󰒲"', '                icon: "󰖙"', 1)
        option = option.replace('radius: rootObj.s(4)', 'radius: ThemeBackend.borderRadius', 1)
    else:
        option = '''                SettingsRow {
                rootObj: idleTabRoot.rootObj
                settingId: "idle_manual_system_awake"
                searchKeywords: "claude mode codex keep awake suspend lid closed download network ai workflow"
                visible: idleTabRoot.idleEnabled
                enabled: idleTabRoot.codexModeAvailable
                opacity: idleTabRoot.codexModeAvailable ? 1.0 : 0.38
                icon: "󰖙"
                title: "Claude mode"
                description: "Also block system suspend and lid-triggered sleep while Do Not Disturb is enabled."
                titleBadge: Component {
                    Rectangle {
                        implicitWidth: addonBadgeText.implicitWidth + rootObj.s(12)
                        implicitHeight: rootObj.s(18)
                        radius: ThemeBackend.borderRadius
                        color: Qt.alpha(ThemeBackend.mauve, 0.15)
                        border.color: Qt.alpha(ThemeBackend.mauve, 0.4)
                        border.width: 1
                        clip: true

                        Text {
                            id: addonBadgeText
                            anchors.centerIn: parent
                            text: "Addon"
                            font.family: ThemeBackend.fontFamily
                            font.pixelSize: rootObj.s(10)
                            font.bold: true
                            color: ThemeBackend.mauve
                        }

                        MouseArea {
                            anchors.fill: parent
                            hoverEnabled: true
                            acceptedButtons: Qt.NoButton
                            onEntered: badgeShimmerAnimation.restart()
                        }

                        Rectangle {
                            id: badgeShimmer
                            x: -width
                            y: -height / 4
                            width: parent.width * 0.45
                            height: parent.height * 1.5
                            rotation: 18
                            gradient: Gradient {
                                orientation: Gradient.Horizontal
                                GradientStop { position: 0.0; color: "transparent" }
                                GradientStop { position: 0.5; color: Qt.alpha(ThemeBackend.text, 0.45) }
                                GradientStop { position: 1.0; color: "transparent" }
                            }
                            NumberAnimation on x {
                                id: badgeShimmerAnimation
                                from: -badgeShimmer.width
                                to: badgeShimmer.parent.width + badgeShimmer.width
                                duration: 450
                                running: false
                            }
                        }
                    }
                }

                Toggle {
                    Layout.alignment: Qt.AlignRight | Qt.AlignVCenter
                    enabled: idleTabRoot.manualInhibit
                    checked: idleTabRoot.idleSettings.keepSystemAwake === true
                    accentColor: ThemeBackend.mauve
                    baseColor: ThemeBackend.surface1
                    handleColor: ThemeBackend.crust
                    handleOffColor: ThemeBackend.text
                    onToggled: function(c) { idleTabRoot.updateRootSetting("keepSystemAwake", c); }
                }
                }

'''
    if 'id: badgeShimmer' not in option:
        if 'id: addonBadgeText' in option:
            badge_start = option.index('                titleBadge: Component {')
            badge_end = option.index('\n\n                Toggle {', badge_start)
            badge = option[badge_start:badge_end]
            badge = badge.replace('                        border.width: 1', '''                        border.width: 1
                        clip: true

                        MouseArea {
                            anchors.fill: parent
                            hoverEnabled: true
                            acceptedButtons: Qt.NoButton
                            onEntered: badgeShimmerAnimation.restart()
                        }

                        Rectangle {
                            id: badgeShimmer
                            x: -width
                            y: -height / 4
                            width: parent.width * 0.45
                            height: parent.height * 1.5
                            rotation: 18
                            gradient: Gradient {
                                orientation: Gradient.Horizontal
                                GradientStop { position: 0.0; color: "transparent" }
                                GradientStop { position: 0.5; color: Qt.alpha(ThemeBackend.text, 0.45) }
                                GradientStop { position: 1.0; color: "transparent" }
                            }
                            NumberAnimation on x {
                                id: badgeShimmerAnimation
                                from: -badgeShimmer.width
                                to: badgeShimmer.parent.width + badgeShimmer.width
                                duration: 450
                                running: false
                            }
                        }''', 1)
            option = option[:badge_start] + badge + option[badge_end:]
        else:
            badge = """                titleBadge: Component {
                    Rectangle {
                        implicitWidth: addonBadgeText.implicitWidth + rootObj.s(12)
                        implicitHeight: rootObj.s(18)
                        radius: ThemeBackend.borderRadius
                        color: Qt.alpha(ThemeBackend.mauve, 0.15)
                        border.color: Qt.alpha(ThemeBackend.mauve, 0.4)
                        border.width: 1

                        Text {
                            id: addonBadgeText
                            anchors.centerIn: parent
                            text: "Addon"
                            font.family: ThemeBackend.fontFamily
                            font.pixelSize: rootObj.s(10)
                            font.bold: true
                            color: ThemeBackend.mauve
                        }
                    }
                }

"""
            toggle_anchor = '                Toggle {\n                    Layout.alignment: Qt.AlignRight | Qt.AlignVCenter'
            if option.count(toggle_anchor) != 1: raise InstallError('Do Not Disturb toggle anchor changed')
            option = option.replace(toggle_anchor, badge + toggle_anchor, 1)
    if 'enabled: idleTabRoot.codexModeAvailable' not in option:
        option = option.replace('visible: idleTabRoot.idleEnabled', 'visible: idleTabRoot.idleEnabled\n                enabled: idleTabRoot.codexModeAvailable\n                opacity: idleTabRoot.codexModeAvailable ? 1.0 : 0.38', 1)
    option = option.replace('enabled: idleTabRoot.manualInhibit && idleTabRoot.codexModeAvailable && idleTabRoot.codexModeAvailable', 'enabled: idleTabRoot.manualInhibit && idleTabRoot.codexModeAvailable', 1)
    if 'enabled: idleTabRoot.manualInhibit && idleTabRoot.codexModeAvailable' not in option:
        option = option.replace('enabled: idleTabRoot.manualInhibit', 'enabled: idleTabRoot.manualInhibit && idleTabRoot.codexModeAvailable', 1)
    rounded_mask = '''                        id: addonBadge
                        layer.enabled: true
                        layer.effect: MultiEffect { maskEnabled: true; maskSource: addonBadgeMask }

                        Rectangle {
                            id: addonBadgeMask
                            anchors.fill: parent
                            radius: addonBadge.radius
                            color: "black"
                            visible: false
                            layer.enabled: true
                        }'''
    if 'id: addonBadgeMask' not in option:
        option = option.replace('                        border.width: 1\n                        clip: true', '                        border.width: 1\n' + rounded_mask, 1)
    option = '                ' + option.strip()
    inhibit_position = text.index('settingId: "idle_manual_inhibit"')
    rectangle_position = text.index(rectangle_anchor, inhibit_position)
    option_anchor = text.rfind('            }', inhibit_position, rectangle_position)
    if option_anchor < 0: raise InstallError('Do Not Disturb settings group anchor changed')
    text = text[:option_anchor].rstrip() + '\n\n' + option + '\n' + text[option_anchor:]
    default_anchor = '        "manualInhibit": false,'
    if '"keepSystemAwake": false,' not in text:
        if text.count(default_anchor) != 1: raise InstallError('Idle setting defaults anchor changed')
        text = text.replace(default_anchor, default_anchor + '\n        "keepSystemAwake": false,', 1)
    return text


def patch_main(text):
    marker = '// BEGIN serpantinum-addons-v2 drag area'
    end_marker = '// END serpantinum-addons-v2 drag area'
    if marker in text:
        start = text.index('        DragHandler {\n            id: windowDragHandler', text.index(marker))
    else:
        start = text.index('        DragHandler {\n            id: windowDragHandler')
    depth = 0
    for stop in range(start, len(text)):
        if text[stop] == '{': depth += 1
        elif text[stop] == '}':
            depth -= 1
            if depth == 0: break
    handler = text[start:stop + 1].replace('            acceptedButtons: Qt.LeftButton', '            acceptedButtons: Qt.LeftButton\n            grabPermissions: PointerHandler.CanTakeOverFromHandlersOfSameType | PointerHandler.ApprovesTakeOverByAnything')
    if marker in text:
        block_start = text.rfind('        // BEGIN serpantinum-addons-v2 drag area', 0, start)
        block_end = text.index(end_marker, stop) + len(end_marker)
        return text[:block_start] + handler + text[block_end:]
    return text[:start] + handler + text[stop+1:]


def patch_network(text):
    import re
    anchors = list(re.finditer(r'(?m)^    id: (window|popupWindowRoot)\n', text))
    if len(anchors) != 1: raise InstallError('Network root anchor changed')
    root_id = anchors[0].group(1)
    block = '''
    // BEGIN serpantinum-addons-v2 dns
    DnsControl {
        id: mullvadDnsControl
        readonly property bool reducedMotion: !!Config.getSetting("general", {}).performance
        readonly property bool modeVisible: %s.activeMode === "wifi" || %s.activeMode === "eth"
        readonly property real openingProgress: %s.easeOut(%s.animWin(%s.introState, 0.12, 0.28))
        readonly property real entranceProgress: Math.min(openingProgress, modeProgress)
        property real modeProgress: modeVisible ? 1.0 : 0.0
        anchors.right: parent.right; anchors.top: parent.top
        anchors.rightMargin: %s.s(18); anchors.topMargin: %s.s(16)
        width: %s.s(160); height: %s.s(32); z: 100
        visible: %s.visible && (modeVisible || modeProgress > 0.001)
        pollEnabled: %s.visible && modeVisible
        opacity: %s.exitOpacity * entranceProgress
        scale: reducedMotion ? 1.0 : 0.96 + 0.04 * entranceProgress
        transformOrigin: Item.TopRight

        Behavior on modeProgress {
            enabled: !mullvadDnsControl.reducedMotion && %s.introState >= 1.0
            NumberAnimation { duration: 180; easing.type: Easing.OutCubic }
        }
    }
    // END serpantinum-addons-v2 dns
''' % (root_id, root_id, root_id, root_id, root_id, root_id, root_id, root_id, root_id, root_id, root_id, root_id, root_id)
    marker = '// BEGIN ' + MARK + ' dns'
    if marker in text:
        if 'pollEnabled: ' + root_id + '.visible && modeVisible' in text:
            return text
        if text.count(marker) != 1 or text.count('// END ' + MARK + ' dns') != 1:
            raise InstallError('Network DNS marker changed')
        start = text.rfind('\n', 0, text.index(marker)) + 1
        stop = text.index('// END ' + MARK + ' dns', start)
        stop = text.index('\n', stop) + 1
        return text[:start] + block.lstrip('\n') + text[stop:]
    anchor = anchors[0].group(0)
    return text.replace(anchor, anchor + block, 1)


def patch_weather_face(text):
    import re
    marker = '// BEGIN serpantinum-addons-v2 weather city obfuscation'
    indent = ' ' * 24
    old_city = 'Location.city && Location.city !== "" ? Location.city : (root.weatherData && root.weatherData.city ? root.weatherData.city : "Unknown")'
    expressions = (old_city, 'Location.city')
    replacement = '''                        // BEGIN serpantinum-addons-v2 weather city obfuscation
                        property string cityName: __ADDON_CITY_EXPRESSION__
                        property string obfuscatedCity: ""

                        function reshuffleCity() {
                            const glyphs = "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789!#$%&*+-=?@"
                            let scrambled = ""
                            for (let i = 0; i < cityName.length; i++) {
                                scrambled += glyphs.charAt(Math.floor(Math.random() * glyphs.length))
                            }
                            obfuscatedCity = scrambled
                        }

                        Component.onCompleted: reshuffleCity()
                        onCityNameChanged: reshuffleCity()
                        onVisibleChanged: if (visible) reshuffleCity()

                        Timer {
                            interval: 90
                            repeat: true
                            running: Config.getSetting("addonsV2ObfuscateWeatherCity", false) && root.visible
                            onTriggered: parent.reshuffleCity()
                        }

                        text: Config.getSetting("addonsV2ObfuscateWeatherCity", false) ? (obfuscatedCity || "••••••••") : cityName
                        // END serpantinum-addons-v2 weather city obfuscation'''
    pattern = re.compile(r'(?m)^[ \t]*// BEGIN serpantinum-addons-v2 weather city obfuscation\n.*?^[ \t]*// END serpantinum-addons-v2 weather city obfuscation\n?', re.S)
    matches = list(pattern.finditer(text))
    expression = lambda expr: replacement.replace('__ADDON_CITY_EXPRESSION__', expr)
    if matches:
        if len(matches) != 1: raise InstallError('Weather city patch markers are duplicated')
        block = matches[0].group(0)
        cities = [expr for expr in expressions if f'{indent}property string cityName: {expr}\n' in block]
        if len(cities) != 1: raise InstallError('Weather city label anchor changed')
        return pattern.sub(lambda match: expression(cities[0]) + ('\n' if match.group(0).endswith('\n') else ''), text, count=1)
    anchors = [(expr, f'{indent}text: {expr}\n') for expr in expressions]
    if sum(text.count(anchor) for _, anchor in anchors) != 1:
        raise InstallError('Weather city label anchor changed')
    return next(text.replace(anchor, expression(expr) + '\n', 1) for expr, anchor in anchors if anchor in text)


LEFT_FACE_UPDATE_COMPONENT = '''    // BEGIN serpantinum-addons-v2 update button
    // Imperative-dots style update icon (topbar update button). Serpantinum's update wins over the addons' one.
    component UpdateButton: Item {
        id: updateBtn
        property string glyph: ""
        property color tone: ThemeBackend.green
        readonly property bool hovered: updateMouse.containsMouse
        signal clicked()

        width: root.isVertical ? root.s(root.isCompact ? 28 : 30) : root.s(root.isCompact ? 30 : 32)
        height: root.s(root.isCompact ? 28 : 30)

        Rectangle {
            anchors.fill: parent
            visible: !root.iconOnly && !Christmas.present
            radius: Math.max(0, ThemeBackend.borderRadius - root.s(2))
            color: Qt.alpha(updateBtn.tone, updateBtn.hovered ? 0.15 : 0.05)
            Behavior on color { ColorAnimation { duration: 200 } }
        }

        // Christmas banner: the update is a red bauble with a gold cap and a white glyph, for contrast.
        Item {
            id: updateBauble
            anchors.centerIn: parent
            width: Math.min(parent.width, parent.height) - root.s(4)
            height: width
            visible: Christmas.present
            scale: updateBtn.hovered ? 1.1 : 1.0
            Behavior on scale { NumberAnimation { duration: 250; easing.type: Easing.OutExpo } }
            Rectangle {
                anchors.fill: parent
                radius: width / 2
                color: ThemeBackend.red
                border.width: 1
                border.color: Qt.alpha("#000000", 0.35)
            }
            Rectangle {
                x: parent.width * 0.2; y: parent.height * 0.14
                width: parent.width * 0.28; height: parent.height * 0.22
                radius: height / 2
                color: "#ffffff"
                opacity: 0.45
            }
            Rectangle {
                anchors.horizontalCenter: parent.horizontalCenter
                y: -height * 0.5
                width: parent.width * 0.3; height: parent.height * 0.18
                radius: 2
                color: ThemeBackend.yellow
            }
        }

        Text {
            id: updateGlyph
            anchors.centerIn: parent
            text: updateBtn.glyph
            font.family: ThemeBackend.iconFont
            font.pixelSize: root.s(root.isCompact ? 16 : 17)
            horizontalAlignment: Text.AlignHCenter
            verticalAlignment: Text.AlignVCenter
            color: Christmas.present ? "#ffffff" : (updateBtn.hovered ? ThemeBackend.text : updateBtn.tone)
            Behavior on color { ColorAnimation { duration: 200 } }

            rotation: updateBtn.hovered ? 360 : 0
            Behavior on rotation { NumberAnimation { duration: 600; easing.type: Easing.OutBack } }
            scale: updateBtn.hovered ? 1.15 : 1.0
            Behavior on scale { NumberAnimation { duration: 250; easing.type: Easing.OutExpo } }

            SequentialAnimation on opacity {
                running: !updateBtn.hovered
                loops: Animation.Infinite
                NumberAnimation { to: 0.45; duration: 900; easing.type: Easing.InOutSine }
                NumberAnimation { to: 1.0; duration: 900; easing.type: Easing.InOutSine }
            }
        }

        MouseArea {
            id: updateMouse
            anchors.fill: parent
            hoverEnabled: true
            cursorShape: Qt.PointingHandCursor
            onClicked: updateBtn.clicked()
        }
    }

    readonly property string updateState: Updater.updateAvailable ? "serpantinum" : (AddonsUpdater.updateAvailable || AddonsUpdater.needsLocalApply ? "addons" : "")
    // Settings → Bar → Modules → Actions → "Show update icon" (bar.menuShowUpdate, default on). Previews show the icon whenever the option is on, even without an update, so the toggle is visible.
    readonly property string updateShown: updateState !== "" ? updateState : "serpantinum"
    readonly property bool showUpdate: {
        if (widget && widget !== root && widget.menuShowUpdate !== undefined) return widget.menuShowUpdate;
        let dummy = configRevision;
        if (typeof Config !== "undefined" && Config.rawSettings && Config.rawSettings.bar && Config.rawSettings.bar.menuShowUpdate !== undefined) return Boolean(Config.rawSettings.bar.menuShowUpdate);
        return true;
    }

    // END serpantinum-addons-v2 update button
'''

LEFT_FACE_UPDATE_ITEM = '''        // BEGIN serpantinum-addons-v2 update button
        UpdateButton {
            visible: root.showUpdate && (root.isPreview || root.updateState !== "")
            glyph: root.updateShown === "serpantinum" ? "󰚰" : "󰏗"
            tone: root.updateShown === "serpantinum" ? ThemeBackend.green : ThemeBackend.peach
            onClicked: if (!root.isPreview) {
                let dir = (typeof Caching !== "undefined" && Caching.serpantinumDir) ? Caching.serpantinumDir : "";
                let args = "open settings about";
                let cmd = (dir ? ("if [ -f '" + dir + "/scripts/qs_manager.sh' ]; then bash '" + dir + "/scripts/qs_manager.sh' " + args + "; else ") : "")
                    + "if command -v serpantinum >/dev/null 2>&1; then serpantinum msg " + args + "; elif command -v qs_manager.sh >/dev/null 2>&1; then qs_manager.sh " + args + "; fi"
                    + (dir ? "; fi" : "");
                Quickshell.execDetached(["bash", "-c", cmd]);
            }
        }
        // END serpantinum-addons-v2 update button

'''


def patch_left_face(text):
    import re
    marker = '// BEGIN serpantinum-addons-v2 update item\n'
    if marker in text:
        start = text.index(marker)
        end = text.index('// END serpantinum-addons-v2 update item', start)
        block = text[start:end]
        block = block.replace('glyph: root.updateShown === "serpantinum" ? "󰚰" : "󰇚"',
                              'glyph: root.updateShown === "serpantinum" ? "󰚰" : "󰏗"')
        return text[:start] + block + text[end:]
    pattern = re.compile(r'(?m)^[ \t]*// BEGIN serpantinum-addons-v2 update button\n.*?^[ \t]*// END serpantinum-addons-v2 update button\n\n?', re.S)
    text = pattern.sub('', text)
    component_anchor = '    AxisFlow {\n'
    legacy_item_anchor = '        MenuButton {\n            id: settingsBtn\n'
    repeater_anchor = '        Repeater {\n            id: menuRepeater\n'
    item_anchor = legacy_item_anchor if text.count(legacy_item_anchor) == 1 else repeater_anchor
    if text.count(component_anchor) != 1 or text.count(item_anchor) != 1:
        raise InstallError('Left menu anchors changed; the update button cannot be placed')
    text = text.replace(component_anchor, LEFT_FACE_UPDATE_COMPONENT + component_anchor, 1)
    if item_anchor == legacy_item_anchor:
        return text.replace(item_anchor, LEFT_FACE_UPDATE_ITEM + item_anchor, 1)
    # One delegate per ordered menu item: the "update" entry is that same delegate with the update button drawn over
    # it, so it keeps its place in the editor and everything the shell gives its menu buttons.
    id_anchor = '                readonly property string itemId: modelData\n'
    glyph_anchor = '                glyph: BarModuleRegistry.menuItemIcon(itemId)\n'
    if text.count(id_anchor) != 1 or text.count(glyph_anchor) != 1:
        raise InstallError('Left menu delegate changed; the update button cannot be placed')
    block = """                // BEGIN serpantinum-addons-v2 update item
                visible: itemId !== "update" || root.isPreview || root.updateState !== ""
                UpdateButton {
                    anchors.fill: parent
                    z: 10
                    visible: menuItem.itemId === "update"
                    glyph: root.updateShown === "serpantinum" ? "󰚰" : "󰏗"
                    tone: root.updateShown === "serpantinum" ? ThemeBackend.green : ThemeBackend.peach
                    onClicked: if (!root.isPreview) {
                        let dir = (typeof Caching !== "undefined" && Caching.serpantinumDir) ? Caching.serpantinumDir : "";
                        let args = "open settings about";
                        let cmd = (dir ? ("if [ -f '" + dir + "/scripts/qs_manager.sh' ]; then bash '" + dir + "/scripts/qs_manager.sh' " + args + "; else ") : "")
                            + "if command -v serpantinum >/dev/null 2>&1; then serpantinum msg " + args + "; elif command -v qs_manager.sh >/dev/null 2>&1; then qs_manager.sh " + args + "; fi"
                            + (dir ? "; fi" : "");
                        Quickshell.execDetached(["bash", "-c", cmd]);
                    }
                }
                // END serpantinum-addons-v2 update item
"""
    text = text.replace(glyph_anchor, '                glyph: itemId === "update" ? "" : BarModuleRegistry.menuItemIcon(itemId)\n', 1)
    text = text.replace(id_anchor, id_anchor + block, 1)
    return text.replace('readonly property int menuCount: menuItems ? menuItems.length : 0', 'readonly property int menuCount: menuItems ? menuItems.filter(id => id !== "update" || isPreview || updateState !== "").length : 0', 1)


# Settings → Bar → Modules → Actions → "Show update icon": stored as bar.menuShowUpdate (default on).
# Each block is marked, so a re-install strips the old copy before placing the new one.
UPDATE_SETTING_PROPERTY_CARD = '''            // BEGIN serpantinum-addons-v2 update icon setting
            property bool menuShowUpdate: tab.menuShowUpdate
            // END serpantinum-addons-v2 update icon setting
'''

UPDATE_SETTING_ROW_CARD = '''
    // BEGIN serpantinum-addons-v2 update icon setting
    SettingsRow {
        rootObj: card.rootObj
        settingId: "bar_menu_show_update"
        searchKeywords: "menu update icon upgrade button"
        baseColor: Qt.alpha(ThemeBackend.surface1, 0.35)
        icon: "󰚰"
        title: I18n.t("guide.bar.menu.show_update.title") !== "guide.bar.menu.show_update.title" ? I18n.t("guide.bar.menu.show_update.title") : "Show update icon"
        description: I18n.t("guide.bar.menu.show_update.desc") !== "guide.bar.menu.show_update.desc" ? I18n.t("guide.bar.menu.show_update.desc") : "Display the button that appears when an update is available"

        Toggle {
            Layout.alignment: Qt.AlignRight | Qt.AlignVCenter
            checked: card.tab.menuShowUpdate
            accentColor: ThemeBackend.mauve
            baseColor: ThemeBackend.surface1
            handleColor: ThemeBackend.crust
            handleOffColor: ThemeBackend.text
            onToggled: function(c) {
                card.tab.setMenuShowUpdate(c);
            }
        }
    }
    // END serpantinum-addons-v2 update icon setting
'''

UPDATE_SETTING_PROPERTY_SETTINGS = '''
    // BEGIN serpantinum-addons-v2 update icon setting
    property bool menuShowUpdate: {
        let bs = Config.getSetting("bar", {});
        if (bs && bs.menuShowUpdate !== undefined) return Boolean(bs.menuShowUpdate);
        return true;
    }
    // END serpantinum-addons-v2 update icon setting
'''

UPDATE_SETTING_LOAD_SETTINGS = '''        // BEGIN serpantinum-addons-v2 update icon setting
        barModulesRoot.menuShowUpdate = (bs && bs.menuShowUpdate !== undefined) ? Boolean(bs.menuShowUpdate) : true;
        // END serpantinum-addons-v2 update icon setting
'''

UPDATE_SETTING_SETTER_SETTINGS = '''
    // BEGIN serpantinum-addons-v2 update icon setting
    function setMenuShowUpdate(val) {
        barModulesRoot.menuShowUpdate = val;
        let current = Config.getSetting("bar", {});
        current.menuShowUpdate = val;
        Config.setSetting("bar", current);
    }
    // END serpantinum-addons-v2 update icon setting
'''


def strip_update_setting(text):
    import re
    pattern = re.compile(r'(?m)^\n?[ \t]*// BEGIN serpantinum-addons-v2 update icon setting\n.*?^[ \t]*// END serpantinum-addons-v2 update icon setting\n', re.S)
    return pattern.sub('', text)


def insert_update_setting(text, anchor, block, after=False):
    if text.count(anchor) != 1:
        raise InstallError('Bar menu anchors changed; the update icon setting cannot be placed')
    return text.replace(anchor, anchor + block if after else block + anchor, 1)


def patch_bar_menu_card(text):
    text = strip_update_setting(text)
    preview_anchor = '            property bool menuShowLauncher: tab.menuShowLauncher\n'
    if text.count(preview_anchor) == 1:
        text = insert_update_setting(text, preview_anchor, UPDATE_SETTING_PROPERTY_CARD, after=True)
        row_anchor = '                card.tab.setMenuShowLauncher(c);\n            }\n        }\n    }\n'
    else:
        # Serpantinum 2.5+ lists the menu items itself; only the added one needs a label. The expression naming the
        # stock items grows with each release, so anchor on how it starts.
        if 'label: id === "update" ? "Update" : ' in text:
            return text
        label = re.compile(r'label: (?=I18n\.t\("guide\.bar\.menu\.items\." \+)')
        if len(label.findall(text)) != 1:
            raise InstallError('Bar menu item label changed; the update item cannot be named')
        return label.sub('label: id === "update" ? "Update" : ', text)
    return insert_update_setting(text, row_anchor, UPDATE_SETTING_ROW_CARD, after=True)


def patch_bar_modules_settings(text):
    text = strip_update_setting(text)
    # Once the menu has been edited, a removed update item stays removed.
    if '    function setMenuItems(list) {\n' in text and 'current.menuItemsUpdateMigrated = true;' not in text:
        if text.count('        current.menuItems = list;\n') != 1:
            raise InstallError('Bar menu items setter changed')
        text = text.replace('        current.menuItems = list;\n', '        current.menuItems = list;\n        current.menuItemsUpdateMigrated = true;\n', 1)
    # Serpantinum 2.6 consolidated menu settings; the legacy wifiStyle setter no longer exists.
    # Preserve the native settings model rather than failing the entire addon deployment.
    if '    property string wifiStyle: {\n' not in text or '    function setWifiStyle(styleName) {\n' not in text:
        return text
    text = insert_update_setting(text, '    property string wifiStyle: {\n', UPDATE_SETTING_PROPERTY_SETTINGS)
    load_anchor = '        barModulesRoot.menuShowLauncher = (bs && bs.menuShowLauncher !== undefined) ? Boolean(bs.menuShowLauncher) : true;\n'
    if text.count(load_anchor) != 1:
        load_anchor = '        barModulesRoot.menuItems = BarModuleRegistry.menuItemsFromSettings(bs);\n'
    text = insert_update_setting(text, load_anchor, UPDATE_SETTING_LOAD_SETTINGS, after=True)
    return insert_update_setting(text, '    function setWifiStyle(styleName) {\n', UPDATE_SETTING_SETTER_SETTINGS)


# bar/BarModuleRegistry.qml and widgets/WidgetRegistry.qml: register*() assigned `types`, which removes its binding. Labels built
# before the translations loaded then stayed as raw keys. The built-in list becomes `baseTypes` (still bound to I18n), and
# registered entries live in their own property, merged into `types` by a binding.
REGISTRY_REGISTER_OLD = '''    function registerModule(moduleId, def) {
        if (!moduleId || !def) return;
        let updated = Object.assign({}, types);
        updated[moduleId] = def;
        types = updated;
    }
'''
REGISTRY_REGISTER_NEW = '''    function registerModule(moduleId, def) {
        if (!moduleId || !def) return;
        let updated = Object.assign({}, registered);
        updated[normalizeId(moduleId)] = def;
        registered = updated;
    }
'''
REGISTRY_UNREGISTER_OLD = '''    function unregisterModule(moduleId) {
        if (!types[moduleId]) return;
        let updated = Object.assign({}, types);
        delete updated[moduleId];
        types = updated;
    }
'''
REGISTRY_UNREGISTER_NEW = '''    function unregisterModule(moduleId) {
        let id = normalizeId(moduleId);
        if (!registered[id]) return;
        let updated = Object.assign({}, registered);
        delete updated[id];
        registered = updated;
    }
'''


def patch_binding_safe_registry(text, label, insert_before, register_old, register_new, unregister_old, unregister_new):
    marker = 'serpantinum-addons-v2 binding-safe ' + label
    if marker in text:
        return text
    anchors = ('    property var types: ({\n', insert_before, register_old, unregister_old)
    if any(text.count(anchor) != 1 for anchor in anchors):
        if label == 'widget registry' and 'readonly property var types: ({' in text:
            if 'serpantinum-addons-v2 binding-safe widget registry' in text:
                return text
            anchor = '    readonly property var types: ({\n'
            if text.count(anchor) != 1:
                raise InstallError('widget registry readonly catalogue anchor changed')
            block = '''    property var registered: ({})
    readonly property var types: Object.assign({}, baseTypes, registered)

    function registerType(typeId, def) {
        if (!typeId || !def) return;
        let updated = Object.assign({}, registered);
        updated[typeId] = def;
        registered = updated;
    }

    function unregisterType(typeId) {
        if (!registered[typeId]) return;
        let updated = Object.assign({}, registered);
        delete updated[typeId];
        registered = updated;
    }

    // BEGIN serpantinum-addons-v2 binding-safe widget registry
    // END serpantinum-addons-v2 binding-safe widget registry
    property var baseTypes: ({
'''
            return text.replace(anchor, block, 1)
        raise InstallError(f'{label} anchors changed; the labels cannot be fixed')
    block = ('    // BEGIN ' + marker + '\n'
             '    // Built-in types stay bound to I18n; registered entries are merged in here (a JS assignment to types would drop the binding).\n'
             '    property var registered: ({})\n'
             '    readonly property var types: Object.assign({}, baseTypes, registered)\n'
             '    // END ' + marker + '\n\n')
    text = text.replace('    property var types: ({\n', '    property var baseTypes: ({\n', 1)
    text = text.replace(insert_before, block + insert_before, 1)
    text = text.replace(register_old, register_new, 1)
    return text.replace(unregister_old, unregister_new, 1)


def patch_bar_module_registry(text):
    return patch_binding_safe_registry(text, 'registry', '    function getModuleVariant(moduleId) {\n',
                                       REGISTRY_REGISTER_OLD, REGISTRY_REGISTER_NEW, REGISTRY_UNREGISTER_OLD, REGISTRY_UNREGISTER_NEW)


def patch_menu_update_item(text):
    """The ordered bar menu (2.5+) only shows ids the registry knows: add "update", first by default."""
    if 'readonly property var menuItemIds: ' not in text:
        return text
    if 'readonly property var menuItemIds: ["update"' not in text:
        old = 'readonly property var menuItemIds: ["settings"'
        if text.count(old) != 1:
            raise InstallError('Bar menu item list changed; the update item cannot be added')
        text = text.replace(old, 'readonly property var menuItemIds: ["update", "settings"', 1)
    old_icon = 'if (id === "update") return "󰚰";'
    new_icon = 'if (id === "update") return "󰏗";'
    if old_icon in text:
        text = text.replace(old_icon, new_icon, 1)
    elif new_icon not in text:
        anchor = '    function menuItemIcon(id) {\n'
        if text.count(anchor) != 1:
            raise InstallError('Bar menu icon function changed; the update icon cannot be changed')
        text = text.replace(anchor, anchor + '        ' + new_icon + '\n', 1)
    old_migration = '        return res.length > 0 ? res : ["settings"];'
    migration = '        if ((!bs || bs.menuItemsUpdateMigrated !== true) && (!bs || bs.menuShowUpdate !== false) && res.indexOf("update") === -1) res.unshift("update");\n'
    if migration not in text:
        if text.count(old_migration) != 1:
            raise InstallError('Bar menu settings anchor changed; the update item cannot be migrated')
        text = text.replace(old_migration, migration + old_migration, 1)
    return text


WIDGET_REGISTER_OLD = '''    function registerType(typeId, def) {
        if (!typeId || !def) return;
        let updated = Object.assign({}, types);
        updated[typeId] = def;
        types = updated;
    }
'''
WIDGET_REGISTER_NEW = '''    function registerType(typeId, def) {
        if (!typeId || !def) return;
        let updated = Object.assign({}, registered);
        updated[typeId] = def;
        registered = updated;
    }
'''
WIDGET_UNREGISTER_OLD = '''    function unregisterType(typeId) {
        if (!types[typeId]) return;
        let updated = Object.assign({}, types);
        delete updated[typeId];
        types = updated;
    }
'''
WIDGET_UNREGISTER_NEW = '''    function unregisterType(typeId) {
        if (!types[typeId]) return;
        let updated = Object.assign({}, registered);
        delete updated[typeId];
        registered = updated;
    }
'''


def patch_widget_registry(text):
    return patch_binding_safe_registry(text, 'widget registry', '    function registerType(typeId, def) {\n',
                                       WIDGET_REGISTER_OLD, WIDGET_REGISTER_NEW, WIDGET_UNREGISTER_OLD, WIDGET_UNREGISTER_NEW)


def patch_widget_loader_layering(text):
    # Serpantinum 2.7.3 moved widgets into a PanelWindow host but left them
    # in a Repeater, which only accepts Item delegates. Widgets are windows.
    if 'id: widgetRepeater' not in text:
        return text
    replacements = (
        ('        Repeater {\n            id: widgetRepeater\n',
         '        Instantiator {\n            id: widgetRepeater\n'),
        ('            onItemAdded: hostWindow.queueSync()\n',
         '            onObjectAdded: hostWindow.queueSync()\n'),
        ('            onItemRemoved: hostWindow.queueSync()\n',
         '            onObjectRemoved: hostWindow.queueSync()\n'),
        ('widgetRepeater.itemAt(i)', 'widgetRepeater.objectAt(i)'),
        ('            delegate: Widget {\n                z: index\n',
         '            delegate: Widget {\n'),
    )
    for old, new in replacements:
        if old in text:
            if text.count(old) != 1:
                raise InstallError('Widget loader layering anchor changed')
            text = text.replace(old, new, 1)
        elif new not in text:
            raise InstallError('Widget loader layering anchor changed')
    return text


def patch_removed_deferred_stage(text, stages):
    line = f'    deferredStages: {stages}\n'
    if line in text:
        if text.count(line) != 1:
            raise InstallError('Guide deferred stage anchor changed')
        return text.replace(line, '', 1)
    if 'deferredStages:' in text:
        raise InstallError('Guide deferred stage anchor changed')
    return text


def patch_click_button(text):
    # Bar configuration chips draw their icon with a Text. An icon that starts with "file:" (a module's SVG) is drawn as an Image instead.
    import re
    text = re.sub(r'(?m)^[ \t]*// BEGIN serpantinum-addons-v2 image (?:icon|import)\n.*?^[ \t]*// END serpantinum-addons-v2 image (?:icon|import)\n', '', text, flags=re.S)
    text = text.replace('                visible: root.buttonIcon !== "" && root.buttonIcon.indexOf("file:") !== 0\n', '                visible: root.buttonIcon !== ""\n')
    # Width lines that must also count the image icon (restored first, so re-running the patch is a no-op).
    click_pairs = [
        ('    property real calculatedContentWidth: (iconLabel.visible ? iconLabel.implicitWidth : 0)\n',
         '    property real calculatedContentWidth: (iconLabel.visible ? iconLabel.implicitWidth : 0) + (iconImage.visible ? root.iconFontSize * 1.15 : 0)\n'),
        ('                                         + (iconLabel.visible && textCol.visible ? mainRow.spacing : 0)\n',
         '                                         + ((iconLabel.visible || iconImage.visible) && textCol.visible ? mainRow.spacing : 0)\n'),
        ('(iconLabel.visible ? (iconLabel.implicitWidth + mainRow.spacing) : 0)',
         '((iconLabel.visible ? (iconLabel.implicitWidth + mainRow.spacing) : 0) + (iconImage.visible ? root.iconFontSize * 1.15 + mainRow.spacing : 0))'),
    ]
    for old, new in click_pairs:
        text = text.replace(new, old)
    import_anchor = 'import QtQuick.Layouts\n'
    icon_anchor = '            Text {\n                id: iconLabel\n                visible: root.buttonIcon !== ""\n'
    if text.count(import_anchor) != 1 or text.count(icon_anchor) != 1:
        raise InstallError('ClickButton anchors changed; image icons cannot be placed')
    import_block = ('// BEGIN serpantinum-addons-v2 image import\nimport QtQuick.Effects\n// END serpantinum-addons-v2 image import\n')
    icon_block = '''            // BEGIN serpantinum-addons-v2 image icon
            Image {
                id: iconImage
                visible: root.buttonIcon.indexOf("file:") === 0
                source: visible ? root.buttonIcon : ""
                Layout.alignment: Qt.AlignVCenter
                Layout.preferredWidth: root.iconFontSize * 1.15
                Layout.preferredHeight: root.iconFontSize * 1.15
                sourceSize: Qt.size(width, height)
                smooth: true; mipmap: true
                layer.enabled: true
                layer.effect: MultiEffect { colorization: 1; colorizationColor: root.displayTextColor }
            }
            // END serpantinum-addons-v2 image icon
'''
    text = text.replace(import_anchor, import_anchor + import_block, 1)
    for old, new in click_pairs:
        if text.count(old) != 1: raise InstallError('ClickButton width lines changed; image icon width cannot be placed')
        text = text.replace(old, new, 1)
    text = text.replace(icon_anchor, icon_block + icon_anchor.replace('visible: root.buttonIcon !== ""', 'visible: root.buttonIcon !== "" && root.buttonIcon.indexOf("file:") !== 0'), 1)
    return text


def patch_icon_button(text):
    # Settings rows draw IconButton.buttonIcon with a Text. An icon that starts with "file:" (an addon's SVG) is drawn as an Image tinted with the button's text colour.
    import re
    text = re.sub(r'(?m)^[ \t]*// BEGIN serpantinum-addons-v2 image (?:icon|import)\n.*?^[ \t]*// END serpantinum-addons-v2 image (?:icon|import)\n', '', text, flags=re.S)
    # Restore the Text's visibility first, so re-running the patch is a no-op.
    text = text.replace('            visible: root.buttonIcon.indexOf("file:") !== 0\n            text: root.buttonIcon\n', '            text: root.buttonIcon\n')
    anchor_import = 'import QtQuick.Controls\n'
    legacy_text_anchor = '        Text {\n            anchors.centerIn: parent\n            text: root.buttonIcon\n'
    offset_text_anchor = ('        Text {\n            anchors.centerIn: parent\n'
                          '            anchors.horizontalCenterOffset: root.iconOffsetX\n'
                          '            anchors.verticalCenterOffset: root.iconOffsetY\n'
                          '            text: root.buttonIcon\n')
    text_anchor = legacy_text_anchor if text.count(legacy_text_anchor) == 1 else offset_text_anchor
    if text.count(anchor_import) != 1 or text.count(text_anchor) != 1:
        raise InstallError('IconButton anchors changed; image icons cannot be placed')
    import_block = '// BEGIN serpantinum-addons-v2 image import\nimport QtQuick.Effects\n// END serpantinum-addons-v2 image import\n'
    image_block = '''        // BEGIN serpantinum-addons-v2 image icon
        Image {
            anchors.centerIn: parent
            anchors.horizontalCenterOffset: root.iconOffsetX
            anchors.verticalCenterOffset: root.iconOffsetY
            visible: root.buttonIcon.indexOf("file:") === 0
            source: visible ? root.buttonIcon : ""
            width: root.iconFontSize * 1.15; height: width
            sourceSize: Qt.size(width, height)
            smooth: true; mipmap: true
            layer.enabled: true
            layer.effect: MultiEffect { colorization: 1; colorizationColor: root.textColor }
        }
        // END serpantinum-addons-v2 image icon
'''
    text = text.replace(anchor_import, anchor_import + import_block, 1)
    if text_anchor == legacy_text_anchor:
        image_block = image_block.replace('            anchors.horizontalCenterOffset: root.iconOffsetX\n            anchors.verticalCenterOffset: root.iconOffsetY\n', '')
    text = text.replace(text_anchor, image_block + text_anchor.replace('            text: root.buttonIcon\n', '            visible: root.buttonIcon.indexOf("file:") !== 0\n            text: root.buttonIcon\n'), 1)
    return text


def patch_theme(text):
    if 'function getCardBase(m)' in text and 'property var addonPreviews' not in text:
        start = text.index('    function getCardBase(m)')
        end = text.index('    function reloadThemes()', start)
        text = text[:start] + """    property var addonPreviews: ({})
    FileView {
        path: Caching.stateDir + "/addons_v2_previews.json"
        watchChanges: true
        printErrors: false
        onFileChanged: reload()
        onLoaded: themeTabRoot.addonPreviews = JSON.parse(text())
    }

    function getCardBase(m) { return getCardColor(m, "base"); }
    function getCardText(m) { return getCardColor(m, "text"); }
    function getCardSurface(m) { return getCardColor(m, "surface0"); }
    function getCardColor(m, key) {
        const src = m.isMatugen ? themeTabRoot.addonPreviews[m.addonColorMode || "matugen"] : m.colors;
        return (src && src[key]) ? src[key] : ThemeBackend[key];
    }
    function getCardDots(m) {
        if (m.isMatugen && !themeTabRoot.addonPreviews[m.addonColorMode || "matugen"]) return [];
        if (!m.isMatugen && !m.colors) return [];
        return [m.isMatugen ? "base" : "text", "blue", "mauve", "peach", "green", "red"].map(key => getCardColor(m, key));
    }

""" + text[end:]

    import re
    text = re.sub(r'                        // BEGIN serpantinum-addons-v2 theme\n.*?                        // END serpantinum-addons-v2 theme\n', '', text, flags=re.S)
    text = text.replace('themeTabRoot.systemPresets = sys;', 'themeTabRoot.systemPresets = sys.slice();')
    state_video_anchor = '                    Matugen.generate(themeTabRoot.currentWallpaperPath, current.mode, current.schemeType);'
    state_video_marker = '// BEGIN serpantinum-addons-v2 Matugen video wallpaper source'
    if state_video_marker not in text:
        if text.count(state_video_anchor) == 1:
            text = text.replace(state_video_anchor, '''                    // BEGIN serpantinum-addons-v2 Matugen video wallpaper source
                    let imagePath = themeTabRoot.isWallpaperVideo
                        ? Caching.getCacheDir("wallpaper") + "/current_wallpaper.png"
                        : themeTabRoot.currentWallpaperPath;
                    Matugen.generate(imagePath, current.mode, current.schemeType);
                    // END serpantinum-addons-v2 Matugen video wallpaper source''', 1)
        elif state_video_marker not in text:
            # The former installer targeted ThemeTab.qml, where this generation
            # call used to live. The current upstream places it in ThemeTabState.qml.
            old_anchor = '            Matugen.generate(wallpaper, mode, themeSettings.schemeType)'
            if text.count(old_anchor) == 1:
                text = text.replace(old_anchor, '''            let imagePath = themeTabRoot.isWallpaperVideo
                ? Caching.getCacheDir("wallpaper") + "/current_wallpaper.png"
                : wallpaper;
            Matugen.generate(imagePath, mode, themeSettings.schemeType);''', 1)
            elif 'Matugen.generate(imagePath, mode, themeSettings.schemeType);' not in text:
                raise InstallError('Matugen wallpaper generation anchor changed')
            text = text.replace(old_anchor, '''                    // BEGIN serpantinum-addons-v2 Matugen video wallpaper source
                    let imagePath = themeTabRoot.isWallpaperVideo
                        ? Caching.getCacheDir("wallpaper") + "/current_wallpaper.png"
                        : themeTabRoot.currentWallpaperPath;
                    Matugen.generate(imagePath, current.mode, current.schemeType);
                    // END serpantinum-addons-v2 Matugen video wallpaper source''', 1)
    if '// BEGIN serpantinum-addons-v2 theme cards' in text:
        return text.replace('themeTabRoot.systemPresets = sys;', 'themeTabRoot.systemPresets = sys.slice();')
    anchor = '                        themeTabRoot.userPresets = usr;'
    if text.count(anchor) != 1: raise InstallError('Theme preset list anchor changed')
    text = text.replace(anchor, '''                        // BEGIN serpantinum-addons-v2 theme cards
                        let matugenIndex = sys.findIndex(p => p.isMatugen === true);
                        if (matugenIndex !== -1) {
                            sys.splice(matugenIndex + 1, 0,
                                {name: "Vibrant", isMatugen: true, addonColorMode: "vibrant"},
                                {name: "Vivid", isMatugen: true, addonColorMode: "vivid"});
                            themeTabRoot.systemPresets = sys.slice();
                        }
                        // END serpantinum-addons-v2 theme cards
''' + anchor, 1)
    anchor = '        let isMatugen = modelData.isMatugen === true;'
    block = '''        if (modelData.isMatugen === true) {
            Config.setSetting("addonsV2ColorMode", modelData.addonColorMode || "matugen");
            Matugen._hasGeneratedSuccessfully = false;
        }
'''
    if text.count(anchor) != 1: raise InstallError('Theme card selection anchor changed')
    text = text.replace(anchor, block + anchor, 1)
    # Give the addon cards the exact existing wallpaper tile, selection, dots and motion.
    return text


def patch_theme_view(text):
    import re
    text = re.sub(r'(?m)^[ \t]*// BEGIN ' + MARK + r' palette editor\n.*?^[ \t]*// END ' + MARK + r' palette editor\n?', '', text, flags=re.S)
    anchor = re.compile(r'(?m)^(?P<indent>[ \t]*)ThemeAppearanceSection \{ id: appearanceSection; tab: themeTabRoot \}\n')
    matches = list(anchor.finditer(text))
    if len(matches) != 1: raise InstallError('Theme appearance section anchor changed')
    match = matches[0]
    indent = match.group('indent')
    block = (f'{indent}// BEGIN {MARK} palette editor\n'
             f'{indent}AddonTerminal {{ tab: themeTabRoot }}\n'
             f'{indent}AddonPaletteEditor {{ tab: themeTabRoot }}\n'
             f'{indent}// END {MARK} palette editor\n')
    return text[:match.end()] + block + text[match.end():]


def patch_matugen(text):
    if '// BEGIN ' + MARK + ' generation' not in text:
        text = patch_matugen_generation(text)
    return patch_matugen_color_mode(text)


def patch_matugen_color_mode(text):
    # Startup generations can run before settings load, with the default color mode.
    # Without the mode in the dedupe key, the later Vibrant/Vivid request is skipped.
    if '// ' + MARK + ' color mode' in text: return text
    replacements = [
        ('    property string _lastGeneratedSchemeType: ""\n',
         '    property string _lastGeneratedSchemeType: ""\n'
         '    property string _lastGeneratedColorMode: "" // serpantinum-addons-v2 color mode\n'
         '    property string _currentColorMode: ""\n'),
        ('            && root._lastGeneratedSchemeType === selectedType\n',
         '            && root._lastGeneratedSchemeType === selectedType\n'
         '            && root._lastGeneratedColorMode === Config.getSetting("addonsV2ColorMode", "matugen")\n'),
        ('                && root._currentSchemeType === selectedType) {',
         '                && root._currentSchemeType === selectedType\n'
         '                && root._currentColorMode === Config.getSetting("addonsV2ColorMode", "matugen")) {'),
        ('        root._currentSchemeType = selectedType;\n        root._currentStaticJson = "";\n',
         '        root._currentSchemeType = selectedType;\n        root._currentStaticJson = "";\n'
         '        root._currentColorMode = Config.getSetting("addonsV2ColorMode", "matugen");\n'),
        ('                root._lastGeneratedSchemeType = root._currentSchemeType;\n',
         '                root._lastGeneratedSchemeType = root._currentSchemeType;\n'
         '                root._lastGeneratedColorMode = root._currentColorMode;\n'),
    ]
    for anchor, replacement in replacements:
        if text.count(anchor) != 1: raise InstallError('Matugen color mode anchor changed')
        text = text.replace(anchor, replacement, 1)
    return text


def patch_matugen_generation(text):
    anchor = '''        matugenProcess.command = [
            "nice", "-n", "15",
            "matugen", "image", cleanPath,
            "-c", root.configPath,
            "-m", selectedMode,
            "-t", selectedType,
            "--source-color-index", "0"
        ];'''
    replacement = '''        // BEGIN serpantinum-addons-v2 generation
        matugenProcess.command = [
            "nice", "-n", "15",
            "python3", Quickshell.env("HOME") + "/.local/share/serpantinum-addons-v2/scripts/colors.py",
            cleanPath, root.configPath, root.configPathStatic, selectedMode, selectedType,
            Config.getSetting("addonsV2ColorMode", "matugen"), Caching.stateDir
        ];
        // END serpantinum-addons-v2 generation'''
    if text.count(anchor) == 1:
        return text.replace(anchor, replacement, 1)

    # Serpantinum 2.5 moved image generation into _startImageGenerate and
    # builds its Matugen command through a shell to publish the palette atomically.
    current = re.compile(r'(function _startImageGenerate\([^\n]*\)\s*\{[\s\S]*?matugenProcess\.command = )\[[\s\S]*?\];')
    matches = list(current.finditer(text))
    if len(matches) != 1:
        raise InstallError('Matugen command anchor changed')
    current_replacement = '''[
            "nice", "-n", "15",
            "python3", Quickshell.env("HOME") + "/.local/share/serpantinum-addons-v2/scripts/colors.py",
            cleanPath, root.configPath, root.configPath, selectedMode, selectedType,
            Config.getSetting("addonsV2ColorMode", "matugen"), Caching.stateDir
        ]; // BEGIN serpantinum-addons-v2 generation'''
    return current.sub(lambda match: match.group(1) + current_replacement, text, count=1)


SHELL_BLOCKS = {
    'window-outline': '    // BEGIN serpantinum-addons-v2 window outline\n    AddonWindowOutline {}\n    // END serpantinum-addons-v2 window outline\n',
    'color-picker': '    // BEGIN serpantinum-addons-v2 color picker\n    AddonColorPicker { id: addonColorPicker }\n    Connections { target: screenshotLoader.item; ignoreUnknownSignals: true; function onAddonPickerRequested(path, monitor) { if (addonColorPicker.openFromImage(path, monitor)) { screenshotLoader.item.freezeImg = ""; screenshotLoader.item.deactivate(); } } }\n    // END serpantinum-addons-v2 color picker\n',
    'awake': '    // BEGIN serpantinum-addons-v2 awake\n    AddonAwake {}\n    // END serpantinum-addons-v2 awake\n',
    'draw': '    // BEGIN serpantinum-addons-v2 desktop draw\n    AddonDesktopDraw {}\n    // END serpantinum-addons-v2 desktop draw\n',
    'zoom': '    // BEGIN serpantinum-addons-v2 desktop zoom\n    AddonDesktopZoom {}\n    // END serpantinum-addons-v2 desktop zoom\n',
    'spotlight': '    // BEGIN serpantinum-addons-v2 mouse spotlight\n    AddonMouseSpotlight {}\n    // END serpantinum-addons-v2 mouse spotlight\n',
    'snow-hush': '    // BEGIN serpantinum-addons-v2 snow hush\n    readonly property var snowHush: SnowHush\n    // END serpantinum-addons-v2 snow hush\n',
}


def patch_shell(text, only=None):
    blocks = [block for name, block in SHELL_BLOCKS.items() if only in (None, name)]
    # These IPC handlers must be direct ShellRoot children. Keeping them in
    # screenshotLoader makes every shortcut fail until a screenshot activates it.
    if only in (None, 'color-picker'):
        text = text.replace('    // BEGIN serpantinum-addons-v2 color picker\n    AddonColorPicker {}\n    // END serpantinum-addons-v2 color picker\n', '')
    for block in blocks:
        text = text.replace(block, '')
    anchor = '    Main {}\n'
    if text.count(anchor) != 1: raise InstallError('Shell root component anchor changed')
    prefix, suffix = text.split(anchor, 1)
    return prefix.rstrip() + '\n\n' + '\n'.join(blocks) + '\n' + anchor + suffix


def patch_screenshot_picker(text):
    marker = "// BEGIN serpantinum-addons-v2 screenshot picker"
    if marker in text:
        return text
    anchor = '    function enterColorPicker() {\n'
    if text.count(anchor) != 1:
        raise InstallError('Screenshot color picker anchor changed')
    block = """    // BEGIN serpantinum-addons-v2 screenshot picker
    signal addonPickerRequested(string path, string monitor)
    function handoffAddonPicker() {
        if (root.freezeImg === "" || root.isVideoMode) return;
        let path = root.freezeImg;
        let monitor = root.screen ? root.screen.name : root.targetMonitorName;
        root.addonPickerRequested(path, monitor);
    }
    // END serpantinum-addons-v2 screenshot picker

"""
    text = text.replace(anchor, block + anchor, 1)
    start = text.index(anchor)
    end = text.index('    function handleColorPicked(', start)
    section = text[start:end]
    section = section.replace('        root.isColorPickerMode = true;', '        root.handoffAddonPicker();')
    text = text[:start] + section + text[end:]
    old = '                if (root.freezeImg !== "" && !root.isVideoMode) {\n                    root.isColorPickerMode = true;\n                }'
    if text.count(old) != 1:
        raise InstallError('Screenshot picker refreeze anchor changed')
    return text.replace(old, '                if (root.freezeImg !== "" && !root.isVideoMode) {\n                    root.handoffAddonPicker();\n                }', 1)


def patch_screenshot_overlay(text):
    # Newer upstream capture flow already crops the frozen image through
    # screenshot.sh --source/--crop/--logical-size, so the legacy arguments
    # below must not be layered on top of it.
    if 'function frozenSourceArgs()' in text and '--source "${root.freezeImg}" --crop' in text:
        return text
    marker = '// BEGIN serpantinum-addons-v2 frozen screenshot source'
    if marker not in text:
        anchor = '        let cmd = `bash ${Caching.serpantinumDir}/scripts/screenshot.sh --geometry "${root.geometryString}"`;'
        if text.count(anchor) != 1: raise InstallError('Screenshot capture command anchor changed')
        block = '''        // BEGIN serpantinum-addons-v2 frozen screenshot source
        if (!isRecord && root.freezeImg !== "" && root.screen) {
            const frozenGeometry = `${Math.round(root.selX)},${Math.round(root.selY)} ${Math.round(root.selW)}x${Math.round(root.selH)}`;
            const frozenSize = `${Math.round(root.screen.width)}x${Math.round(root.screen.height)}`;
            cmd += ` --frozen-image "${root.freezeImg}" --frozen-geometry "${frozenGeometry}" --frozen-size "${frozenSize}"`;
        }
        // END serpantinum-addons-v2 frozen screenshot source
'''
        text = text.replace(anchor, anchor + '\n' + block.rstrip(), 1)

    anchor = '    property string freezeImg: ""\n'
    if '    property string pendingCaptureFreezeImg: ""\n' not in text:
        if text.count(anchor) != 1: raise InstallError('Screenshot freeze lifecycle anchor changed')
        text = text.replace(anchor, anchor + '    property string pendingCaptureFreezeImg: ""\n', 1)

    anchor = '            Quickshell.execDetached(["bash", "-c", pendingCmd]);\n'
    if 'root.pendingCaptureFreezeImg = "";' not in text:
        if text.count(anchor) != 1: raise InstallError('Screenshot timer anchor changed')
        text = text.replace(anchor, anchor + '            root.pendingCaptureFreezeImg = "";\n', 1)

    anchor = '        if (root.freezeImg !== "") Quickshell.execDetached(["bash", "-c", "rm -f " + root.freezeImg]);'
    replacement = '        if (root.freezeImg !== "" && root.freezeImg !== root.pendingCaptureFreezeImg) Quickshell.execDetached(["bash", "-c", "rm -f " + root.freezeImg]);'
    if anchor in text:
        text = text.replace(anchor, replacement)
    elif text.count(replacement) != 2: raise InstallError('Screenshot freeze cleanup anchor changed')

    anchor = '        captureTimer.pendingCmd = cmd;\n'
    assignment = '        root.pendingCaptureFreezeImg = (!isRecord && root.freezeImg !== "" && root.screen) ? root.freezeImg : "";\n'
    if assignment not in text:
        if text.count(anchor) != 1: raise InstallError('Screenshot capture lifecycle anchor changed')
        text = text.replace(anchor, assignment + anchor, 1)
    return text


def patch_screenshot_script(text):
    if '        --source) SOURCE_IMG="$2"; shift 2 ;;' in text and 'crop_source() {' in text:
        return text
    marker = '# BEGIN serpantinum-addons-v2 frozen screenshot source'
    if marker in text: return text
    anchor = 'GEOMETRY=""\n'
    if text.count(anchor) != 1: raise InstallError('Screenshot geometry argument anchor changed')
    text = text.replace(anchor, anchor + 'FROZEN_IMG=""\nFROZEN_GEOMETRY=""\nFROZEN_SIZE=""\n', 1)
    anchor = '        --geometry) GEOMETRY="$2"; shift 2 ;;\n'
    if text.count(anchor) != 1: raise InstallError('Screenshot argument parser anchor changed')
    text = text.replace(anchor, anchor + '''        --frozen-image) FROZEN_IMG="$2"; shift 2 ;;
        --frozen-geometry) FROZEN_GEOMETRY="$2"; shift 2 ;;
        --frozen-size) FROZEN_SIZE="$2"; shift 2 ;;
''', 1)
    anchor = '''    if [ -n "$GEOMETRY" ]; then
        grim -l 0 -g "$GEOMETRY" "$TMP_SCREENSHOT"
    elif [ -n "$TARGET_MON" ]; then
'''
    if text.count(anchor) != 1: raise InstallError('Screenshot region capture anchor changed')
    replacement = '''    if [ -n "$FROZEN_IMG" ] && [ -f "$FROZEN_IMG" ] && [ -n "$FROZEN_GEOMETRY" ] && [ -n "$FROZEN_SIZE" ]; then
        ADDON_SCRIPT_DIR="${XDG_DATA_HOME:-$HOME/.local/share}/serpantinum-addons-v2/scripts"
        python3 "$ADDON_SCRIPT_DIR/crop_frozen_screenshot.py" "$FROZEN_IMG" "$FROZEN_GEOMETRY" "$FROZEN_SIZE" "$TMP_SCREENSHOT"
    elif [ -n "$GEOMETRY" ]; then
        grim -l 0 -g "$GEOMETRY" "$TMP_SCREENSHOT"
    elif [ -n "$TARGET_MON" ]; then
'''
    text = text.replace(anchor, replacement, 1)
    return text.replace('    if [ -n "$FROZEN_IMG" ]', marker + '\n    if [ -n "$FROZEN_IMG" ]', 1).replace('        rm -f "$TMP_SCREENSHOT"\n', '        rm -f "$TMP_SCREENSHOT"\n    # END serpantinum-addons-v2 frozen screenshot source\n', 1)


def patch_screenshot_cleanup(text):
    if 'SOURCE_IMG=""' in text and '[ -n "$SOURCE_IMG" ] && rm -f "$SOURCE_IMG"' in text:
        return text
    marker = '# BEGIN serpantinum-addons-v2 frozen screenshot cleanup'
    if marker in text: return text
    anchor = 'done\n\nexport XDG_RUNTIME_DIR='
    if text.count(anchor) != 1: raise InstallError('Screenshot cleanup trap anchor changed')
    cleanup = '''done

# BEGIN serpantinum-addons-v2 frozen screenshot cleanup
if [ -n "$FROZEN_IMG" ]; then
    trap 'rm -f -- "$FROZEN_IMG"' EXIT
fi
# END serpantinum-addons-v2 frozen screenshot cleanup

export XDG_RUNTIME_DIR='''
    return text.replace(anchor, cleanup, 1)


def patch_screenshot_frozen_validation(text):
    if '        --source) SOURCE_IMG="$2"; shift 2 ;;' in text:
        return text
    old = '''# BEGIN serpantinum-addons-v2 frozen screenshot source
    if [ -n "$FROZEN_IMG" ] && [ -f "$FROZEN_IMG" ] && [ -n "$FROZEN_GEOMETRY" ] && [ -n "$FROZEN_SIZE" ]; then
        ADDON_SCRIPT_DIR="${XDG_DATA_HOME:-$HOME/.local/share}/serpantinum-addons-v2/scripts"
        python3 "$ADDON_SCRIPT_DIR/crop_frozen_screenshot.py" "$FROZEN_IMG" "$FROZEN_GEOMETRY" "$FROZEN_SIZE" "$TMP_SCREENSHOT"
    elif [ -n "$GEOMETRY" ]; then
'''
    new = '''# BEGIN serpantinum-addons-v2 frozen screenshot source
    if [ -n "$FROZEN_IMG" ]; then
        if [ -f "$FROZEN_IMG" ] && [ -n "$FROZEN_GEOMETRY" ] && [ -n "$FROZEN_SIZE" ]; then
            ADDON_SCRIPT_DIR="${XDG_DATA_HOME:-$HOME/.local/share}/serpantinum-addons-v2/scripts"
            python3 "$ADDON_SCRIPT_DIR/crop_frozen_screenshot.py" "$FROZEN_IMG" "$FROZEN_GEOMETRY" "$FROZEN_SIZE" "$TMP_SCREENSHOT" || exit 1
        else
            echo "Frozen screenshot source or selection geometry is missing" >&2
            exit 1
        fi
    elif [ -n "$GEOMETRY" ]; then
'''
    if new in text: return text
    if text.count(old) != 1: raise InstallError('Frozen screenshot validation anchor changed')
    return text.replace(old, new, 1)


def patch_quickaction_edges(text):
    marker = '            // BEGIN serpantinum-addons-v2 quickaction edges\n'
    end_marker = '            // END serpantinum-addons-v2 quickaction edges\n'
    if marker in text:
        start = text.index(marker)
        text = text[:start] + text[text.index(end_marker, start) + len(end_marker):]
    anchor = '            function handleEdgeEntered(edge, mousePos) {\n'
    if text.count(anchor) != 1:
        raise InstallError('Quickactions edge settings anchor changed')
    block = marker + """            function addonEdgeAllowed(edge) {
                if (!edge) return false;
                const screens = Config.getSetting("addonsV2QuickEdgesByScreen", {});
                const name = floatingWidget.screen ? floatingWidget.screen.name : "";
                const settings = screens[name];
                return settings && settings[edge] !== undefined ? settings[edge] !== false
                    : Config.getSetting("addonsV2QuickEdge_" + edge, true) !== false;
            }
            function addonPreferredEdge() {
                const edges = [barPosition === "left" ? "right" : "left", "right", "left", "bottom", "top"];
                return edges.find(edge => edge !== barPosition && addonEdgeAllowed(edge)) || "";
            }
            // END serpantinum-addons-v2 quickaction edges
"""
    text = text.replace(anchor, block + anchor, 1)
    for name in ('handleEdgeEntered(edge, mousePos)', 'handleEdgePositionChanged(edge, mousePos)', 'showPeek(edge, pos)', 'showSidebar(edge, pos, expand)'):
        anchor = '            function ' + name + ' {\n'
        if text.count(anchor) != 1:
            raise InstallError('Quickactions edge function changed: ' + name)
        guard = '                if (!floatingWidget.addonEdgeAllowed(edge)) return;\n'
        if anchor + guard not in text:
            text = text.replace(anchor, anchor + guard, 1)
    old = '(floatingWidget.barPosition === "left") ? "right" : "left"'
    text = text.replace(old, 'floatingWidget.addonPreferredEdge()')
    text = text.replace('let centerPos = floatingWidget.screenHeight / 2;', 'let centerPos = (sideEdge === "top" || sideEdge === "bottom" ? floatingWidget.screenWidth : floatingWidget.screenHeight) / 2;')
    text = text.replace('floatingWidget.showSidebar(sideEdge, floatingWidget.screenHeight / 2, true);', 'floatingWidget.showSidebar(sideEdge, (sideEdge === "top" || sideEdge === "bottom" ? floatingWidget.screenWidth : floatingWidget.screenHeight) / 2, true);')
    return text


def patch_general_quick_edges(text):
    marker = '    // BEGIN serpantinum-addons-v2 quickaction settings\n'
    block = marker + '    AddonQuickEdges { rootObj: section.rootObj }\n    // END serpantinum-addons-v2 quickaction settings\n'
    if marker in text:
        return text
    index = text.rfind('}')
    if index < 0 or 'settingId: "general_quickactions"' not in text:
        raise InstallError('General Quickactions settings anchor changed')
    return text[:index] + block + text[index:]


# Serpantinum 2.7 downloads updates in the background unless General → Automatic updates is off, and that setting
# starts on. Flip the default so nothing is downloaded until the update button is pressed; an explicit choice in
# settings.json still wins.
MANUAL_UPDATE_DEFAULTS = {
    'guide/general/GeneralTab.qml': (
        ('"autoUpdate": true', '"autoUpdate": false'),
        ('generalSettings.autoUpdate !== undefined ? generalSettings.autoUpdate : true)',
         'generalSettings.autoUpdate !== undefined ? generalSettings.autoUpdate : false)')),
    'singletons/system/Config.qml': (
        ('_resolveSetting("general.autoUpdate", true)', '_resolveSetting("general.autoUpdate", false)'),),
    '../scripts/update/paths.py': (
        ('            return bool(general["autoUpdate"])\n    except (OSError, ValueError, TypeError):\n        pass\n    return True',
         '            return bool(general["autoUpdate"])\n    except (OSError, ValueError, TypeError):\n        pass\n    return False'),),
}


def manual_update_default(name):
    def patch(text):
        for old, new in MANUAL_UPDATE_DEFAULTS[name]:
            if new in text:
                continue
            if text.count(old) != 1:
                raise InstallError('Automatic updates default changed')
            text = text.replace(old, new)
        return text
    patch.__name__ = 'patch_manual_updates'
    return patch


def patch_floating(text):
    marker = '                                // BEGIN serpantinum-addons-v2 picker action\n'
    if marker in text:
        text = text.replace('Quickshell.execDetached(["quickshell", "ipc", "call", "addonColorPicker", "toggle"]);', 'Quickshell.execDetached(["quickshell", "-p", Caching.qsDir + "/Shell.qml", "ipc", "call", "addonColorPicker", "toggle"]);')
        return text.replace('Caching.mainQml, "ipc", "call", "addonColorPicker", "toggle"]);', 'Caching.qsDir + "/Shell.qml", "ipc", "call", "addonColorPicker", "toggle"]);')
    anchor = '                                Rectangle {\n                                    id: pinButton'
    if text.count(anchor) != 1: raise InstallError('Quickactions pin anchor changed')
    action = '''                                // BEGIN serpantinum-addons-v2 picker action
                                Rectangle {
                                    id: pickerButton
                                    width: floatingWidget.buttonSize
                                    height: floatingWidget.buttonSize
                                    radius: width / 2
                                    x: (parent.width - width) / 2
                                    y: floatingWidget.activeEdge === "left"
                                        ? pinButton.y + pinButton.height + floatingWidget.s(6)
                                        : pinButton.y - height - floatingWidget.s(6)
                                    color: pickerMouse.containsMouse ? Qt.alpha(ThemeBackend.mauve, 0.25) : "transparent"
                                    border.width: floatingWidget.s(1)
                                    border.color: pickerMouse.containsMouse ? ThemeBackend.mauve : Qt.alpha(ThemeBackend.text, 0.22)
                                    scale: pickerMouse.pressed ? 0.88 : (pickerMouse.containsMouse ? 1.12 : 1)
                                    Behavior on color { ColorAnimation { duration: 180 } }
                                    Behavior on border.color { ColorAnimation { duration: 180 } }
                                    Behavior on scale { NumberAnimation { duration: 220; easing.type: Easing.OutBack } }
                                    Text {
                                        anchors.centerIn: parent
                                        text: "󰈊"
                                        color: pickerMouse.containsMouse ? ThemeBackend.mauve : ThemeBackend.text
                                        font.family: "Iosevka Nerd Font"
                                        font.pixelSize: floatingWidget.s(12)
                                        Behavior on color { ColorAnimation { duration: 180 } }
                                    }
                                    MouseArea {
                                        id: pickerMouse
                                        anchors.fill: parent
                                        hoverEnabled: true
                                        cursorShape: Qt.PointingHandCursor
                                        onEntered: hideTimer.stop()
                                        onExited: floatingWidget.kickTimer()
                                        onClicked: {
                                            floatingWidget.isExpanded = false;
                                            floatingWidget.isSidebarVisible = false;
                                            Quickshell.execDetached(["quickshell", "-p", Caching.qsDir + "/Shell.qml", "ipc", "call", "addonColorPicker", "toggle"]);
                                        }
                                    }
                                }
                                // END serpantinum-addons-v2 picker action

'''
    text = text.replace(anchor, action + anchor, 1)
    return text.replace('property real controlAreaHeight: buttonSize * 2 + s(10)', 'property real controlAreaHeight: buttonSize * 3 + s(16)', 1)


def patch_brightness_command(text):
    old = '        exec serpantinum-core brightness "$@"'
    legacy = '''        # serpantinum-addons-v2 brightness step
        if [[ $# == 1 && ( $1 == lower || $1 == raise ) ]]; then
            exec 9>"${XDG_RUNTIME_DIR:-/run/user/$UID}/serpantinum-brightness.lock" || exit 1
            flock 9 || exit 1
            current=$(serpantinum-core brightness get) || exit $?
            [[ $current =~ ^(0|[1-9][0-9]?|100)$ ]] || exit 1
            delta=-5
            [[ $1 == raise ]] && delta=5
            target=$((current + delta))
            (( target < 0 || target > 100 )) && exit 0
            serpantinum-core brightness set "$target"
            exit $?
        fi
'''
    marker = '# serpantinum-addons-v2 brightness shortcut'
    lock = '    flock 9 || exit 1'
    repeat_lock = '''    if [[ ${SERPANTINUM_BRIGHTNESS_REPEAT:-} == 1 ]]; then
        flock -n 9 || exit 0
    else
        flock 9 || exit 1
    fi'''
    read_brightness = '    current=$(serpantinum-core brightness get) || exit $?'
    fast_backlight = '''    backlights=(/sys/class/backlight/*)
    if [[ ${SERPANTINUM_BRIGHTNESS_REPEAT:-} == 1 ]] && (( ${#backlights[@]} == 1 )) && [[ -d ${backlights[0]} ]] && command -v brightnessctl >/dev/null; then
        relative=2%-
        [[ $1 == raise ]] && relative=+2%
        if brightnessctl -q -c backlight -d "${backlights[0]##*/}" --min-value=0 set "$relative" 2>/dev/null; then
            exit 0
        fi
    fi
'''
    legacy_fast_backlight = fast_backlight.replace('relative=2%-', 'relative=1%-').replace('relative=+2%', 'relative=+1%')
    old_target = '''    target=$((current + delta))
    (( target < 0 || target > 100 )) && exit 0'''
    new_target = '''    if [[ ${SERPANTINUM_BRIGHTNESS_REPEAT:-} == 1 ]]; then
        delta=$((delta * 2 / 5))
    fi
    target=$((current + delta))
    (( target < 0 )) && target=0
    (( target > 100 )) && target=100
    (( target == current )) && exit 0'''
    if marker in text:
        text = text.replace(
            '    delta=-1\n    [[ $1 == raise ]] && delta=1\n',
            '    delta=-5\n    [[ $1 == raise ]] && delta=5\n',
            1,
        )
        text = text.replace('delta=$((delta / 5))', 'delta=$((delta * 2 / 5))', 1)
        text = text.replace(legacy_fast_backlight, fast_backlight, 1).replace(old_target, new_target, 1)
        if repeat_lock not in text:
            text = text.replace(lock, repeat_lock, 1)
        return text if fast_backlight in text else text.replace(read_brightness, fast_backlight + read_brightness, 1)
    anchor = '#!/usr/bin/env bash\n'
    if not text.startswith(anchor) or text.count(old) != 1:
        raise InstallError('Brightness command anchor changed')
    handler = textwrap.dedent(legacy).replace(
        '# serpantinum-addons-v2 brightness step', marker
    ).replace(
        '[[ $# == 1 && ( $1 == lower || $1 == raise ) ]]; then',
        '[[ $# == 2 && $1 == brightness && ( $2 == lower || $2 == raise ) ]]; then\n    shift'
    )
    handler = handler.replace(lock, repeat_lock).replace(read_brightness, fast_backlight + read_brightness)
    handler = handler.replace(old_target, new_target)
    return text.replace(legacy + old, old, 1).replace(anchor, anchor + '\n' + handler, 1)


def patch_brightness_slider(text, path):
    if path == 'reusables/behavior/Draggable.qml':
        old = '    Behavior on animPosition {\n        enabled: !root.isDragging\n        NumberAnimation {\n            duration: 250'
        old += '\n            easing.type: Easing.OutCubic'
        legacy = '    property int positionAnimationDuration: 250\n\n' + old.replace('duration: 250', 'duration: root.positionAnimationDuration')
        new = legacy.replace('    Behavior on animPosition', '    property bool continuousPositionAnimation: false\n\n    Behavior on animPosition')
        new = new.replace('easing.type: Easing.OutCubic', 'easing.type: root.continuousPositionAnimation ? Easing.Linear : Easing.OutCubic')
        if legacy in text and new not in text:
            return text.replace(legacy, new, 1)
    elif path == 'popouts/Osd.qml':
        old = '                    value: osdWindow.currentVal\n'
        if old not in text:
            return text
        new = old + '                    positionAnimationDuration: osdWindow.kind === "brightness" ? 40 : 250\n'
        text = text.replace(new.replace('? 40', '? 80'), new)
        legacy = new
        new = old + '                    continuousPositionAnimation: osdWindow.kind === "brightness"\n' + new[len(old):].replace('? 40', '? 64')
        text = text.replace(legacy, new)
        text = text.replace('duration: osdWindow.isVisible ? 450 : 300',
                            'duration: osdWindow.isVisible ? (osdWindow.kind === "brightness" ? 150 : 450) : 300')
    else:
        old = '                value: panel.sysBrightness\n'
        new = old + '                positionAnimationDuration: 40\n'
        text = text.replace(new.replace(': 40', ': 80'), new)
        legacy = new
        new = old + '                continuousPositionAnimation: true\n' + new[len(old):].replace(': 40', ': 64')
        text = text.replace(legacy, new)
    expected = 2 if path == 'popouts/Osd.qml' else 1
    if text.count(new) == expected:
        return text
    if new in text or text.count(old) != expected:
        raise InstallError('Brightness slider anchor changed')
    return text.replace(old, new)


def patch_brightness_keybinds(text, remove=False):
    for key, action in (('Down', 'lower'), ('Up', 'raise')):
        keysym = 'XF86MonBrightness' + key
        original = f'hl.bind("{keysym}", hl.dsp.exec_cmd("serpantinum brightness {action}"), {{ locked = true }})'
        legacy = original.replace('locked = true', 'locked = true, repeating = true') + ' -- serpantinum-addons-v2 brightness repeat'
        block = f'''-- BEGIN serpantinum-addons-v2 brightness {action}
do
    local step = hl.dsp.exec_cmd("serpantinum brightness {action}")
    local repeatStep = hl.dsp.exec_cmd("SERPANTINUM_BRIGHTNESS_REPEAT=1 serpantinum brightness {action}")
    local ticks = 0
    local timer
    timer = hl.timer(function()
        ticks = ticks + 1
        if ticks >= 8 then
            hl.dispatch(repeatStep)
        end
        if ticks >= 107 then
            timer:set_enabled(false)
        end
    end, {{ timeout = 16, type = "repeat" }})
    timer:set_enabled(false)

    hl.bind("{keysym}", function()
        ticks = 0
        hl.dispatch(step)
        timer:set_enabled(true)
    end, {{ locked = true }})
    hl.bind("{keysym}", function()
        timer:set_enabled(false)
    end, {{ locked = true, release = true }})
end
-- END serpantinum-addons-v2 brightness {action}'''
        previous = block.replace('>= 8', '>= 4').replace('>= 107', '>= 103').replace('timeout = 16', 'timeout = 32')
        pulse_block = f'''-- BEGIN serpantinum-addons-v2 brightness {action}
do
    local step = hl.dsp.exec_cmd("serpantinum brightness {action}")
    local repeatStep = hl.dsp.exec_cmd("SERPANTINUM_BRIGHTNESS_REPEAT=1 serpantinum brightness {action}")
    local held = false
    local ticks = 0
    local pulseAge
    local burstTicks = 0
    local pulseCount = 0
    local timer
    timer = hl.timer(function()
        ticks = ticks + 1
        if pulseAge then
            pulseAge = pulseAge + 1
        end
        if (held and ticks >= 8) or burstTicks > 0 then
            hl.dispatch(repeatStep)
            burstTicks = math.max(0, burstTicks - 1)
        end
        if ticks >= 107 or (not held and pulseAge and pulseAge >= 8) then
            pulseAge = nil
            pulseCount = 0
            timer:set_enabled(false)
        end
    end, {{ timeout = 80, type = "repeat" }})
    timer:set_enabled(false)

    hl.bind("{keysym}", function()
        held = true
        ticks = 0
        burstTicks = 0
        hl.dispatch(step)
        timer:set_enabled(true)
    end, {{ locked = true }})
    hl.bind("{keysym}", function()
        held = false
        -- Some laptop firmware reports each Fn repeat as an immediate key-up.
        if ticks == 0 then
            pulseCount = pulseAge and (pulseCount + 1) or 1
            burstTicks = pulseCount >= 3 and 2 or 0
            pulseAge = 0
        else
            pulseAge = nil
            timer:set_enabled(false)
        end
    end, {{ locked = true, release = true }})
end
-- END serpantinum-addons-v2 brightness {action}'''
        candidates = (pulse_block, block, previous, legacy) if remove else (block, previous, legacy, original)
        replacement = original if remove else pulse_block
        managed_block = re.compile(
            r'^-- BEGIN serpantinum-addons-v2 brightness ' + action + r'\n.*?^-- END serpantinum-addons-v2 brightness ' + action + r'$',
            re.M | re.S,
        )
        text, count = managed_block.subn(replacement, text, count=1)
        if count:
            continue
        for candidate in candidates:
            text = re.sub(r'^' + re.escape(candidate) + r'$', lambda _: replacement, text, flags=re.M)
    return text


def patch_keybinds(text):
    marker = '-- BEGIN serpantinum-addons-v2 color picker'
    command = 'serpantinum ipc call addonColorPicker toggle'
    if marker in text:
        start = text.index(marker)
        end = text.index('-- END serpantinum-addons-v2 color picker', start)
        block = text[start:end]
        block = re.sub(r'hl\.bind\("SUPER \+ SHIFT \+ C", hl\.dsp\.exec_cmd\(".*?"\), \{ locked = true \}\)',
                       'hl.bind("SUPER + SHIFT + C", hl.dsp.exec_cmd("' + command + '"), { locked = true })', block)
        return text[:start] + block + text[end:]
    if '"SUPER + SHIFT + C"' in text: raise InstallError('Color picker shortcut already in use')
    addition = '''\n-- BEGIN serpantinum-addons-v2 color picker
hl.bind("SUPER + SHIFT + C", hl.dsp.exec_cmd("''' + command + '''"), { locked = true })
-- END serpantinum-addons-v2 color picker'''
    # Place the block after the screenshot bind when it is unambiguous; users often edit that line,
    # so otherwise append at the end instead of refusing to install.
    # Only a complete one-line top-level bind outside any block comment is a safe insertion point.
    anchors = [m for m in re.finditer(r'^hl\.bind\(\s*"SUPER \+ SHIFT \+ S"[^\n]*\)[ \t\r]*$', text, re.M)
               if m.group().count('(') == m.group().count(')')
               and len(re.findall(r'--\[=*\[', text[:m.start()])) <= len(re.findall(r'\]=*\]', text[:m.start()]))]
    if len(anchors) == 1:
        end = anchors[0].end()
        rest = text[end:]
        return text[:end] + addition + (rest if rest else '\n')
    return text.rstrip('\n') + '\n' + addition + '\n'


def mouse_script_path():
    return DEPLOY/'scripts/mouse-next-monitor-center.sh'


def patch_window_keybinds(text):
    marker = '-- BEGIN serpantinum-addons-v2 window switching'
    mouse_script = json.dumps(shlex.quote(str(mouse_script_path())))
    if marker in text:
        # Early installs pointed Super+Tab at a script in ~/.config/hypr/scripts that this repo never shipped.
        # Upgrade only that generated command, so user edits inside the managed block survive.
        return re.sub(r'(hl\.bind\("SUPER \+ Tab", hl\.dsp\.exec_cmd\()"[^"\n]*/hypr/scripts/mouse-next-monitor-center\.sh"',
                      lambda match: match.group(1) + mouse_script, text)
    if '"SUPER + Tab"' in text or '"ALT + Tab"' in text: raise InstallError('Window switching shortcuts already in use')
    anchor = '-- END serpantinum-addons-v2 color picker'
    if text.count(anchor) != 1: anchor = None
    addition = '''\n-- BEGIN serpantinum-addons-v2 window switching
-- Super+Tab : écran suivant + souris au centre de cet écran
hl.bind("SUPER + Tab", hl.dsp.exec_cmd(''' + mouse_script + '''))
-- Alt+Tab : fenêtre suivante dans l'écran et le workspace courants, mise au premier plan
hl.bind("ALT + Tab", hl.dsp.exec_cmd("hyprctl eval 'hl.dispatch(hl.dsp.window.cycle_next()); hl.dispatch(hl.dsp.window.bring_to_top())'"))
-- END serpantinum-addons-v2 window switching'''
    if anchor is None: return text.rstrip('\n') + '\n' + addition + '\n'
    return text.replace(anchor, anchor + addition, 1)


def patch_spotlight_keybind(text):
    # Preserve user edits and deletions inside the managed block on reinstall.
    marker = '-- BEGIN serpantinum-addons-v2 mouse spotlight'
    if marker in text: return text
    if '"SUPER + SHIFT + M"' in text: raise InstallError('Mouse spotlight shortcut already in use')
    command = 'quickshell -p ' + shlex.quote(str(shell_qml())) + ' ipc call addonMouseSpotlight toggle'
    return text.rstrip() + '\n\n' + marker + '\n' + 'hl.bind("SUPER + SHIFT + M", hl.dsp.exec_cmd(' + json.dumps(command) + '))\n-- END serpantinum-addons-v2 mouse spotlight\n'


def patch_zoom_keybind(text):
    marker = '-- BEGIN serpantinum-addons-v2 desktop zoom'
    end_marker = '-- END serpantinum-addons-v2 desktop zoom'
    scroll_marker = '-- BEGIN serpantinum-addons-v2 desktop zoom scroll'
    command = 'quickshell -p ' + shlex.quote(str(shell_qml())) + ' ipc call addonDesktopZoom toggle'
    scroll_up = 'quickshell -p ' + shlex.quote(str(shell_qml())) + ' ipc call addonDesktopZoom zoomIn'
    scroll_down = 'quickshell -p ' + shlex.quote(str(shell_qml())) + ' ipc call addonDesktopZoom zoomOut'
    # Consuming binds stay disabled; desktop_zoom.py enables them only while zoom is open.
    scroll_block = (
        scroll_marker + '\n'
        + 'serpantinumDesktopZoomScroll = {\n'
        + '    hl.bind("mouse_up", hl.dsp.exec_cmd(' + json.dumps(scroll_up) + ')),\n'
        + '    hl.bind("mouse_down", hl.dsp.exec_cmd(' + json.dumps(scroll_down) + ')),\n'
        + '}\n'
        + 'for _, bind in ipairs(serpantinumDesktopZoomScroll) do bind:set_enabled(false) end\n'
        + '-- END serpantinum-addons-v2 desktop zoom scroll'
    )
    previous_scroll_blocks = (
        scroll_marker + '\n'
        + 'hl.bind("mouse_up", hl.dsp.exec_cmd(' + json.dumps(scroll_up) + '), { non_consuming = true })\n'
        + 'hl.bind("mouse_down", hl.dsp.exec_cmd(' + json.dumps(scroll_down) + '), { non_consuming = true })\n'
        + '-- END serpantinum-addons-v2 desktop zoom scroll',
        scroll_marker + '\n'
        + 'local function desktopZoomIsActive()\n'
        + '    return hl.get_config("cursor.zoom_rigid") == true and hl.get_config("cursor.zoom_detached_camera") == false\n'
        + 'end\n'
        + 'hl.bind("mouse_up", function()\n'
        + '    if desktopZoomIsActive() then hl.exec_cmd(' + json.dumps(scroll_up) + ') end\n'
        + 'end, { non_consuming = true })\n'
        + 'hl.bind("mouse_down", function()\n'
        + '    if desktopZoomIsActive() then hl.exec_cmd(' + json.dumps(scroll_down) + ') end\n'
        + 'end, { non_consuming = true })\n'
        + '-- END serpantinum-addons-v2 desktop zoom scroll',
    )
    if marker in text:
        if scroll_marker in text:
            # Upgrade the earlier generated binds without overwriting user edits.
            for previous in previous_scroll_blocks:
                if previous in text:
                    return text.replace(previous, scroll_block, 1)
            return text
        if text.count(end_marker) != 1:
            raise InstallError('Desktop zoom keybind block changed')
        return text.replace(end_marker, end_marker + '\n\n' + scroll_block, 1)
    if '"SUPER + SHIFT + Z"' in text: raise InstallError('Desktop zoom shortcut already in use')
    return (text.rstrip() + '\n\n' + marker + '\n'
            + 'hl.bind("SUPER + SHIFT + Z", hl.dsp.exec_cmd(' + json.dumps(command) + '))\n'
            + end_marker + '\n\n' + scroll_block + '\n')


def patch_draw_keybind(text):
    marker = '-- BEGIN serpantinum-addons-v2 desktop draw'
    command = 'quickshell -p ' + shlex.quote(str(shell_qml())) + ' ipc call addonDesktopDraw toggle'
    bind = 'hl.bind("SUPER + SHIFT + D", hl.dsp.exec_cmd(' + json.dumps(command) + '))'
    if marker in text:
        pattern = re.compile(r'(^-- BEGIN serpantinum-addons-v2 desktop draw\n).*?(^-- END serpantinum-addons-v2 desktop draw\n)', re.S | re.M)
        match = pattern.search(text)
        if not match: raise InstallError('Desktop drawing keybind block changed')
        block = match.group(0)
        updated = re.sub(r'^hl\.bind\("SUPER \+ SHIFT \+ D".*$', bind, block, count=1, flags=re.M)
        return text[:match.start()] + updated + text[match.end():]
    if '"SUPER + SHIFT + D"' in text: raise InstallError('Desktop drawing shortcut already in use')
    return text.rstrip() + '\n\n' + marker + '\n' + bind + '\n-- END serpantinum-addons-v2 desktop draw\n'


def remove_retired_release(text):
    """The Super+Shift+F12 emergency release was retired in v2.1: clean up any block left by an earlier install."""
    return re.sub(r'\n*-- BEGIN serpantinum-addons-v2 beamer input release\n.*?-- END serpantinum-addons-v2 beamer input release\n?', '\n', text, flags=re.S).rstrip() + '\n'


EDGE_GUARD_BEGIN = '            // BEGIN serpantinum-addons-v2 beamer edge guard\n'
EDGE_GUARD_END = '            // END serpantinum-addons-v2 beamer edge guard\n'


def remove_desktop_glass(text):
    return re.sub(r'(?ms)^[ \t]*// BEGIN serpantinum-addons-v2 desktop glass\n.*?^[ \t]*// END serpantinum-addons-v2 desktop glass\n\n?', '', text)


def remove_beamer_edge_guard(text):
    text = patch_floating(text)
    while EDGE_GUARD_BEGIN in text:
        start = text.index(EDGE_GUARD_BEGIN)
        text = text[:start] + text[text.index(EDGE_GUARD_END, start) + len(EDGE_GUARD_END):]
    return text.replace('                if (floatingWidget.beamerBlocks(edge)) return;\n', '')


def patch_beamer_edge_guard(text):
    """Quick actions ignore the monitor edges where a Beamer peer sits (the pointer is pinned there while crossing)."""
    if EDGE_GUARD_BEGIN in text:
        return text
    entered = '            function handleEdgeEntered(edge, mousePos) {\n'
    moved = '            function handleEdgePositionChanged(edge, mousePos) {\n'
    if text.count(entered) != 1 or text.count(moved) != 1:
        raise InstallError('Quickactions edge handler anchor changed')
    guard = '                if (floatingWidget.beamerBlocks(edge)) return;\n'
    block = (EDGE_GUARD_BEGIN
             + '            FileView {\n                id: beamerEdges\n'
             + '                path: Quickshell.env("XDG_RUNTIME_DIR") + "/beamer-addon/edges.json"\n'
             + '                watchChanges: true\n                printErrors: false\n                onFileChanged: reload()\n            }\n'
             + '            function beamerBlocks(edge) {\n                try {\n'
             + '                    const list = JSON.parse(beamerEdges.text() || "[]");\n'
             + '                    const name = floatingWidget.screen ? floatingWidget.screen.name : "";\n'
             + '                    return list.some(item => item.edge === edge && item.monitor === name);\n'
             + '                } catch (e) { return false; }\n            }\n'
             + EDGE_GUARD_END)
    return text.replace(entered, block + entered + guard).replace(moved, moved + guard)


def leftmost_monitor():
    """Name of the leftmost Hyprland monitor (the effect overlay is anchored there); None when unknown."""
    try:
        monitors = json.loads(subprocess.run(['hyprctl', 'monitors', '-j'], capture_output=True, text=True, timeout=5).stdout)
        return min(monitors, key=lambda m: (m['x'], m['y']))['name'] or None
    except (OSError, ValueError, KeyError, TypeError, subprocess.SubprocessError):
        return None


def remove_beamer_blocks(text):
    for name in ('input release', 'overlay'):
        text = re.sub(r'\n*-- BEGIN serpantinum-addons-v2 beamer ' + name + r'\n.*?-- END serpantinum-addons-v2 beamer ' + name + r'\n?', '\n', text, flags=re.S)
    return text.rstrip() + '\n'


def patch_beamer_overlay_rule(text):
    monitor = leftmost_monitor()
    monitor_line = f'    monitor = "{monitor}",\n' if monitor else ''
    marker = '-- BEGIN serpantinum-addons-v2 beamer overlay'
    if marker in text:
        start = text.index(marker)
        end = text.index('-- END serpantinum-addons-v2 beamer overlay', start)
        block = text[start:end]
        block = block.replace('class = "^effect_overlay_x11[.]py$"',
                              'class = "^(effect_overlay_x11|effect_overlay_helper)[.]py$"')
        if 'pin = true' not in block:
            block = block.replace('    no_blur = true,\n', '    no_blur = true,\n    pin = true,\n')
        if 'move = "0 0"' not in block:
            block = block.replace('    pin = true,\n', '    pin = true,\n    move = "0 0",\n')
        if monitor_line:
            block = re.sub(r'    monitor = "[^"]*",\n', '', block)
            block = block.replace('xwayland = true },\n', 'xwayland = true },\n' + monitor_line)
        return text[:start] + block + text[end:]
    return (text.rstrip() + '\n\n' + marker + '\n'
            + 'hl.window_rule({\n'
            + '    name = "serpantinum-beamer-overlay-no-blur",\n'
            + '    match = { class = "^(effect_overlay_x11|effect_overlay_helper)[.]py$", xwayland = true },\n'
            + monitor_line
            + '    no_blur = true,\n'
            + '    pin = true,\n'
            + '    move = "0 0",\n'
            + '})\n'
            + '-- END serpantinum-addons-v2 beamer overlay\n')


def patch_fingerprint_indicator(text):
    """Keep the lockscreen fingerprint affordance visible while PAM initializes."""
    old = '    visible: !el.ctx || el.ctx.root.fingerprintAvailable\n'
    new = '    visible: !el.ctx || el.ctx.root.fingerprintEnabled\n'
    if new in text:
        return text
    if text.count(old) != 1:
        raise InstallError('Lockscreen fingerprint visibility anchor changed')
    return text.replace(old, new, 1)


def remove_inline_settings(text, prefix):
    pattern = rf"(?m)^[ \t]*{re.escape(prefix)} BEGIN serpantinum-addons-v2 inline settings\n.*?^[ \t]*{re.escape(prefix)} END serpantinum-addons-v2 inline settings\n?"
    return re.sub(pattern, "", text, flags=re.S)


# --------------------------------------------------------------------------- companions
# Companion modules (capri, clawd, tokens, ...) expose MARK, transformations(qs), remove(text) and, optionally,
# patch_keybind(text, shell_qml) and resources(payload_dir, qs). To add one: import it above, append a Companion
# below (its `without_*` option name feeds the --without-<name> flag), add its payload copy rules to
# build_plan() and its created files to plan.created. Everything else (CLI flag, removal from the Banners tab,
# manifest, uninstall) follows from the table.
class Companion:
    def __init__(self, name, module, option):
        self.name, self.module, self.option = name, module, option


COMPANIONS = [
    Companion('halloween', seasonal, 'without_halloween'),
    Companion('capri', capri, 'without_capri'),
    Companion('clawd', clawd, 'without_clawd'),
    Companion('tokens', tokens, 'without_tokens'),
    Companion('calendar', agenda, 'without_calendar'),
    Companion('christmas', christmas, 'without_christmas'),
]

PAYLOAD_FILES = {
    'AddonWindowOutline.qml': 'AddonWindowOutline.qml', 'AddonAwake.qml': 'AddonAwake.qml', 'AddonDesktopDraw.qml': 'AddonDesktopDraw.qml',
    'AddonDesktopZoom.qml': 'AddonDesktopZoom.qml', 'AddonMouseSpotlight.qml': 'AddonMouseSpotlight.qml', 'AddonColorPicker.qml': 'AddonColorPicker.qml',
    'AddonsTab.qml': 'guide/AddonsTab.qml', 'AddonsMouseTab.qml': 'guide/AddonsMouseTab.qml', 'AddonsBannersTab.qml': 'guide/AddonsBannersTab.qml',
    'AddonMonitorsTab.qml': 'guide/AddonMonitorsTab.qml', 'AddonKeybindsTab.qml': 'guide/AddonKeybindsTab.qml', 'AddonStartupTab.qml': 'guide/AddonStartupTab.qml',
    'DnsControl.qml': 'network/DnsControl.qml', 'CalendarPopup.qml': 'calendar/CalendarPopup.qml',
    **{name + '.qml': 'guide/' + name + '.qml' for name in ('AddonCursorSettings', 'AddonCursorPreview', 'AddonCursorRole', 'AddonCursorTestArea')},
    'AddonCaptureSettings.qml': 'screenshot/AddonCaptureSettings.qml',
    'AddonTerminal.qml': 'guide/theme/AddonTerminal.qml',
    'terminal.py': 'guide/theme/terminal.py',
    'AddonPaletteEditor.qml': 'guide/theme/AddonPaletteEditor.qml',
    'AddonQuickEdges.qml': 'guide/general/AddonQuickEdges.qml',
    'AddonGlassSurface.qml': 'reusables/AddonGlassSurface.qml',
    'AddonButtonEffect.qml': 'reusables/AddonButtonEffect.qml',
    'snowhush/SnowHush.qml': 'snowhush/SnowHush.qml',
    'snowhush/SnowHushCard.qml': 'snowhush/SnowHushCard.qml',
    'snowhush/SnowHushEmblem.qml': 'snowhush/SnowHushEmblem.qml',
    'snowhush/SnowHushSurface.qml': 'snowhush/SnowHushSurface.qml',
    'snowhush/SnowHushWidgetSurface.qml': 'snowhush/SnowHushWidgetSurface.qml',
}
# Upstream files that the payload replaces outright (they exist upstream, so uninstall restores rather than deletes them).
OVERWRITES = ('calendar/CalendarPopup.qml',)
# Legacy: shell files patched by the retired scene bridge; uninstall still restores them.
WALLPAPER_FILES = ('singletons/theme/Wallpaper.qml', 'wallpaper/WallpaperEngine.qml', 'reusables/display/WallpaperBlur.qml')
RETIRED_WALLPAPER_MARKER = 'BEGIN serpantinum-wallpaper-engine'
BANNER_TAB = 'guide/AddonsBannersTab.qml'
RETIRED_GLASS_MARKER = 'BEGIN serpantinum-addons-v2 desktop glass'
RETIRED_GLASS_DECLARATION = 'singleton AddonDesktopGlass 1.0 AddonDesktopGlass.qml\n'


class Plan:
    def __init__(self):
        self.pending = {}        # Path -> new text (transformed upstream files and payload text copies)
        self.blobs = []          # (Path, bytes, remove) payload resources
        self.created = set()     # Paths copied from the payload (or generated) that do not exist upstream or are replaced outright
        self.shader_dirs = []    # (dir, stem, keep-name) for superseded hashed shader packages
        self.screenshot = None
        self.keybinds = keybinds_path()
        self.history = {}        # Path -> [(feature, text before or None, text after)], to blame a line that fails to load
        self.owners = {}         # Path of a copied resource -> feature
        self.applied = []        # features that are part of this plan
        self.skipped = {}        # feature -> {'feature', 'label', 'reason'}: left out on this Serpantinum version

    def blame(self, path, line):
        """The feature that wrote `line` (1-based) of `path`; None when it is a stock line."""
        history = self.history.get(path)
        if not history:
            return self.owners.get(path)
        first = history[0]
        owners = [first[0] if first[1] is None else None] * len((first[2] if first[1] is None else first[1]).splitlines())
        for feature, before, after in history:
            if before is None:
                owners = [feature] * len(after.splitlines())
                continue
            updated = []
            for tag, i1, i2, j1, j2 in difflib.SequenceMatcher(None, before.splitlines(), after.splitlines(), autojunk=False).get_opcodes():
                updated += owners[i1:i2] if tag == 'equal' else [feature] * (j2 - j1)
            owners = updated
        return owners[line - 1] if 0 < line <= len(owners) else None

    def touched_by(self, path):
        return {feature for feature, _, _ in self.history.get(path, ())} | ({self.owners[path]} if path in self.owners else set())


class Features:
    """Applies the addons one by one. A feature is all or nothing: when one of its patches no longer fits the shell,
    everything it staged is dropped and the others go on."""
    def __init__(self, plan, excluded):
        self.plan, self.excluded, self.name = plan, excluded, None

    def run(self, name, label, apply, requires=()):
        plan = self.plan
        missing = [r for r in requires if r not in plan.applied]
        if name in self.excluded:
            plan.skipped[name] = {'feature': name, 'label': label, 'reason': self.excluded[name]}
            return False
        if missing:
            if not any(r in plan.skipped for r in missing):
                return False        # left out on request, nothing to report
            plan.skipped[name] = {'feature': name, 'label': label, 'reason': 'needs ' + ', '.join(plan.skipped[r]['label'] for r in missing if r in plan.skipped)}
            return False
        snapshot = (dict(plan.pending), list(plan.blobs), set(plan.created), {k: list(v) for k, v in plan.history.items()}, dict(plan.owners))
        self.name = name
        try:
            apply()
        except Exception as error:
            plan.pending, plan.blobs, plan.created, plan.history, plan.owners = snapshot
            where = getattr(error, 'file', None)
            reason = str(getattr(error, 'message', None) or error or type(error).__name__)
            plan.skipped[name] = {'feature': name, 'label': label, 'reason': f'{reason} ({where})' if where else reason}
            return False
        plan.applied.append(name)
        return True

    def current(self, path):
        return self.plan.pending[path] if path in self.plan.pending else read(path)

    def write(self, path, text, before=None, created=False):
        self.plan.history.setdefault(path, []).append((self.name, before, text))
        self.plan.pending[path] = text
        if created:
            self.plan.created.add(path)

    def edit(self, path, *transforms):
        before = text = self.current(path)
        for transform in transforms:
            text = patch_file(path, transform, text)
        if text != before:
            self.write(path, text, before)
        else:
            self.plan.pending[path] = text

    def edit_all(self, transformations, existing_only=False):
        for path, transform in transformations.items():
            if not existing_only or path.is_file():
                self.edit(path, transform)

    def copy(self, source, target):
        self.write(QS/target, payload_text(source), created=True)

    def blobs(self, entries):
        for path, blob in entries:
            self.plan.blobs.append((path, blob, False))
            self.plan.created.add(path)
            self.plan.owners[path] = self.name


def declare(declarations):
    def patch(text):
        text = text.replace(RETIRED_GLASS_DECLARATION, '')
        for declaration in declarations:
            if declaration not in text:
                text = text.rstrip() + '\n' + declaration + '\n'
        return text
    return patch


def calendar_with_keyboard(text):
    for direction, delta in (("Left", "-"), ("Right", "+")):
        replacement = (f'    Shortcut {{\n        sequence: "{direction}"\n        enabled: window.visible\n'
                       f'        onActivated: window.setWeatherView(window.targetWeatherView {delta} 1)\n    }}')
        # 2.7.3 moved the calendar hover handler into the loaded body. Accept
        # both that shape and the older inline HoverHandler used by 2.6.
        old = None
        for hovered in ('calHover.hovered', 'bodyLoader.item && bodyLoader.item.calendarHovered'):
            candidate = (f'    Shortcut {{\n        sequence: "{direction}"\n        enabled: window.visible\n        onActivated: {{\n'
                         f'            if ({hovered}) {{\n                window.setMonthOffset(window.targetMonthOffset {delta} 1);\n'
                         f'            }} else {{\n                window.setWeatherView(window.targetWeatherView {delta} 1);\n            }}\n        }}\n    }}')
            if candidate in text:
                old = candidate
                break
        if old is None and replacement not in text:
            raise InstallError(f'Calendar {direction} shortcut anchor changed')
        if old is not None:
            text = text.replace(old, replacement, 1)
    return text


def focus_dashboard(text):
    old = '    focusable: dashboardWindow.isOpen\n'
    new = '    WlrLayershell.keyboardFocus: dashboardWindow.isOpen ? WlrKeyboardFocus.Exclusive : WlrKeyboardFocus.None\n'
    if old not in text and new not in text:
        # 2.6 Dashboard manages keyboard focus through focusTarget and
        # its own retry timer; do not add a second layer-shell binding.
        if 'focusTarget:' in text:
            return text
        raise InstallError('Dashboard keyboard focus anchor changed')
    return text.replace(old, new, 1)


COMPANION_LABELS = {'halloween': 'Halloween', 'capri': 'Capri', 'clawd': 'Clawd', 'tokens': 'AI tokens', 'calendar': 'Google Calendar', 'christmas': 'Christmas'}
SHELL_TOOL_LABELS = {'window-outline': 'Window outline', 'color-picker': 'Color picker', 'awake': 'Keep awake', 'draw': 'Desktop drawing',
                     'zoom': 'Desktop zoom', 'spotlight': 'Mouse spotlight', 'snow-hush': 'Snow Hush'}
QMLDIRS = {
    'screenshot/qmldir': ['AddonCaptureSettings 1.0 AddonCaptureSettings.qml'],
    'guide/general/qmldir': ['AddonQuickEdges 1.0 AddonQuickEdges.qml'],
    'guide/theme/qmldir': ['AddonTerminal 1.0 AddonTerminal.qml', 'AddonPaletteEditor 1.0 AddonPaletteEditor.qml'],
    'reusables/qmldir': ['AddonGlassSurface 1.0 AddonGlassSurface.qml', 'AddonButtonEffect 1.0 AddonButtonEffect.qml'],
    'guide/qmldir': [c + ' 1.0 ' + c + '.qml' for c in ('AddonCursorSettings', 'AddonCursorPreview', 'AddonCursorRole', 'AddonCursorTestArea')] + ['DnsControl 1.0 DnsControl.qml'],
    'network/qmldir': ['DnsControl 1.0 DnsControl.qml'],
    'qmldir': ['AddonColorPicker 1.0 AddonColorPicker.qml', 'AddonMouseSpotlight 1.0 AddonMouseSpotlight.qml', 'AddonDesktopZoom 1.0 AddonDesktopZoom.qml',
               'AddonDesktopDraw 1.0 AddonDesktopDraw.qml', 'AddonAwake 1.0 AddonAwake.qml', 'AddonWindowOutline 1.0 AddonWindowOutline.qml',
               'singleton SnowHush 1.0 snowhush/SnowHush.qml', 'SnowHushCard 1.0 snowhush/SnowHushCard.qml',
               'SnowHushSurface 1.0 snowhush/SnowHushSurface.qml', 'SnowHushEmblem 1.0 snowhush/SnowHushEmblem.qml',
               'SnowHushWidgetSurface 1.0 snowhush/SnowHushWidgetSurface.qml'],
}


def hook_name(feature, path):
    """Name of one optional hook of `feature` in one shell file."""
    return f'{feature}:{path.relative_to(QS).as_posix()}'


def build_plan(without_halloween=False, without_capri=False, without_clawd=False, without_tokens=False, without_beamer=False, without_calendar=False,
               without_christmas=False, excluded=None):
    """Compute every change in memory. A patch that no longer fits leaves its whole feature out (plan.skipped);
    only a broken copy of the addons themselves raises InstallError."""
    options = {'without_halloween': without_halloween, 'without_capri': without_capri,
               'without_clawd': without_clawd, 'without_tokens': without_tokens, 'without_beamer': without_beamer,
               'without_calendar': without_calendar, 'without_christmas': without_christmas}
    plan = Plan()
    plan.options = options
    features = Features(plan, dict(excluded or {}))
    run, edit = features.run, features.edit
    kb = plan.keybinds
    plan.screenshot = QS.parent/'scripts/screenshot.sh'

    # Read and verify all payloads first. A forgotten shader rebuild or missing resource must never leave partly
    # applied hooks: it is a fault of this copy of the addons, not an incompatibility.
    shader = SOURCE/'payload/seasonal/shaders/atmosphere.frag.qsb'
    shader_name = None if without_halloween else shader_package_name(shader.parent)
    resource_payloads = []
    for source in sorted((SOURCE/'payload/seasonal').rglob('*'), key=lambda path: path.suffix != '.qsb'):
        if not source.is_file(): continue
        path = QS/'seasonal'/source.relative_to(SOURCE/'payload/seasonal')
        blob = source.read_bytes()
        if not without_halloween:
            if source == shader: path = path.with_name(shader_name)
            elif source.name == 'FogLayer.qml':
                blob = blob.replace(b'shaders/atmosphere.frag.qsb', ('shaders/' + shader_name).encode())
        resource_payloads.append((path, blob))
    sprite = SOURCE/'payload/capri/shaders/sprite.frag.qsb'
    sprite_name = None if without_capri else shader_package_name(sprite.parent, 'sprite')
    capri_resources = []
    for source in sorted((SOURCE/'payload/capri').rglob('*')):
        if not source.is_file(): continue
        path, blob = QS/'capri'/source.relative_to(SOURCE/'payload/capri'), source.read_bytes()
        if sprite_name:
            if source == sprite: path = path.with_name(sprite_name)
            elif source.name == 'CapriPet.qml': blob = blob.replace(b'shaders/sprite.frag.qsb', ('shaders/' + sprite_name).encode())
        capri_resources.append((path, blob))
    try:
        resources = {'halloween': resource_payloads, 'capri': capri_resources,
                     'clawd': clawd.resources(SOURCE/'payload/clawd', QS), 'tokens': tokens.resources(SOURCE/'payload/tokens', QS),
                     'calendar': agenda.resources(SOURCE/'payload/gcal', QS), 'christmas': christmas.resources(SOURCE/'payload/christmas', QS)}
        bootintro_resources = bootintro.resources(QS, SOURCE/'payload/bootintro')
        snowhush_media = [(QS/'snowhush'/name, (SOURCE/'payload/snowhush'/name).read_bytes())
                          for name in ('winter.jpg', 'Shrikhand-Regular.ttf', 'Shrikhand-OFL.txt')]
    except InstallError:
        raise
    except Exception as error:
        raise InstallError(str(error), 'payload', 'resources', 'Rebuild the generated assets named above (see docs), then run the installer again.') from error

    def core():
        # Files of the addons themselves: nothing in the shell points at them until a feature below is applied.
        for source, target in PAYLOAD_FILES.items():
            if target not in OVERWRITES:
                features.copy(source, target)
        features.copy('DnsControl.qml', 'guide/DnsControl.qml')
        features.copy('known_wifi_autoconnect.py', 'scripts/addons-v2/known_wifi_autoconnect.py')
        for source, target in release_ui.payloads().items():
            features.copy(source.removeprefix('payload/'), target)
        features.blobs(snowhush_media)
        if (QS/'widgets/WidgetLoader.qml').is_file():
            edit(QS/'widgets/WidgetLoader.qml', patch_widget_loader_layering)
        guide_tab_path = QS/'guide/GuideTab.qml'
        if guide_tab_path.is_file() and 'property int deferredStages:' not in features.current(guide_tab_path):
            edit(QS/'guide/IdleTab.qml', lambda text: patch_removed_deferred_stage(text, 6))
            edit(QS/'guide/bar/BarModulesTab.qml', lambda text: patch_removed_deferred_stage(text, 13))
        for name, declarations in QMLDIRS.items():
            path = QS/name
            if not path.exists():
                features.write(path, declare(declarations)(''), created=False)
            else:
                edit(path, declare(declarations))
        for path, transform in release_ui.transformations(QS).items():
            if path.name == 'qmldir':
                edit(path, transform)
    run('core', 'Addon files', core)

    run('lockscreen-fingerprint', 'Reliable lockscreen fingerprint indicator',
        lambda: edit(QS/'lock/redactor/elements/LockFingerprintElement.qml', patch_fingerprint_indicator),
        requires=('core',))

    run('settings', 'Addons settings tabs', lambda: edit(QS/'guide/GuidePopup.qml', patch_guide), requires=('core',))
    run('settings-labels', 'Addons tab names', lambda: edit(QS/'guide/GuideSidebar.qml', patch_guide_sidebar), requires=('settings',))
    run('update-ui', 'Update button in Settings', lambda: features.edit_all({p: t for p, t in release_ui.transformations(QS).items() if p.name not in ('qmldir', 'Shell.qml')}), requires=('core',))
    run('whats-new', 'What\'s new pop-up', lambda: edit(QS/'Shell.qml', release_ui.transformations(QS)[QS/'Shell.qml']), requires=('core',))
    run('window-drag', 'Settings window dragging', lambda: edit(QS/'Main.qml', patch_main), requires=('core',))
    for tool, label in SHELL_TOOL_LABELS.items():
        run(tool, label, lambda tool=tool: edit(QS/'Shell.qml', lambda text: patch_shell(text, only=tool)), requires=('core',))

    overlay = QS/'screenshot/ScreenshotOverlay.qml'
    run('screenshot', 'Frozen screenshots', lambda: (
        edit(overlay, patch_screenshot_overlay, patch_screenshot_picker),
        edit(plan.screenshot, patch_screenshot_script, patch_screenshot_cleanup, patch_screenshot_frozen_validation)), requires=('core',))
    run('capture-settings', 'Capture settings', lambda: (edit(overlay, capture_settings.patch_overlay), edit(plan.screenshot, capture_settings.patch_script)), requires=('core',))

    guard = remove_beamer_edge_guard if without_beamer else (lambda text: patch_beamer_edge_guard(patch_floating(text)))
    run('quick-edges', 'Quick action edges', lambda: (
        edit(QS/'quickactions/Floating.qml', guard, patch_quickaction_edges),
        edit(QS/'guide/general/GeneralBehaviorSection.qml', patch_general_quick_edges)), requires=('core',))
    run('idle-awake', 'Claude mode option', lambda: edit(QS/'guide/IdleTab.qml', patch_idle_tab), requires=('core',))
    if (QS.parent/'scripts/update/paths.py').is_file():
        run('manual-updates', 'Updates only on demand', lambda: [
            edit(Path(os.path.normpath(QS/name)), manual_update_default(name)) for name in MANUAL_UPDATE_DEFAULTS])

    def themes():
        state, view = QS/'guide/theme/ThemeTabState.qml', QS/'guide/theme/ThemeTab.qml'
        edit(state if state.exists() else view, patch_theme)
        edit(view, patch_theme_view)
        edit(QS/'singletons/theme/Matugen.qml', patch_matugen)
    run('themes', 'Theme cards and palette editor', themes, requires=('core',))
    run('dns', 'DNS control', lambda: edit(QS/'network/NetworkPopup.qml', patch_network), requires=('core',))
    run('weather-privacy', 'Hidden weather city', lambda: edit(QS/'widgets/faces/weather/WeatherFaceFull.qml', patch_weather_face), requires=('core',))
    run('update-button', 'Update icon in the bar', lambda: (
        edit(bar_outline.left_face_path(QS), patch_left_face),
        edit(QS/'guide/bar/modules/BarMenuCard.qml', patch_bar_menu_card),
        edit(QS/'guide/bar/modules/BarModulesSettings.qml', patch_bar_modules_settings),
        edit(QS/'bar/BarModuleRegistry.qml', patch_menu_update_item)), requires=('core',))
    run('image-icons', 'SVG button icons', lambda: (edit(QS/'reusables/buttons/ClickButton.qml', patch_click_button),
                                                    edit(QS/'reusables/buttons/IconButton.qml', patch_icon_button)), requires=('core',))
    run('translated-labels', 'Translated module labels', lambda: (edit(QS/'bar/BarModuleRegistry.qml', patch_bar_module_registry),
                                                                 edit(QS/'widgets/WidgetRegistry.qml', patch_widget_registry)), requires=('core',))

    def brightness():
        client = QS.parent.parent/'bin/serpantinum'
        if client.is_file():
            edit(client, patch_brightness_command)
        if (QS/'reusables/behavior/Draggable.qml').is_file():
            for name in ('reusables/behavior/Draggable.qml', 'popouts/Osd.qml', 'syspanel/SystemPanelSliders.qml'):
                edit(QS/name, lambda value, name=name: patch_brightness_slider(value, name))
    run('brightness', 'Smooth brightness', brightness, requires=('core',))

    run('shortcut:brightness', 'Brightness keys', lambda: edit(kb, patch_brightness_keybinds), requires=('brightness',))
    for name, label, transform, requires in (
            ('shortcut:color-picker', 'Super+Shift+C shortcut', patch_keybinds, ('color-picker',)),
            ('shortcut:window-switching', 'Super+Tab / Alt+Tab shortcuts', patch_window_keybinds, ('core',)),
            ('shortcut:spotlight', 'Super+Shift+M shortcut', patch_spotlight_keybind, ('spotlight',)),
            ('shortcut:zoom', 'Super+Shift+Z shortcut', patch_zoom_keybind, ('zoom',)),
            ('shortcut:draw', 'Super+Shift+D shortcut', patch_draw_keybind, ('draw',))):
        run(name, label, lambda transform=transform: edit(kb, transform), requires=requires)
    beamer = (remove_beamer_blocks,) if without_beamer else (remove_retired_release, patch_beamer_overlay_rule)
    run('beamer', 'Beamer window rule', lambda: edit(kb, *beamer), requires=('core',))

    for path, transform in animation_perf.transformations(QS).items():
        if path.is_file():
            run('performance:' + path.stem, f'Faster animations ({path.stem})', lambda path=path, transform=transform: edit(path, transform), requires=('core',))

    for companion in COMPANIONS:
        name, module = companion.name, companion.module
        if options[companion.option]:
            plan.blobs += [(path, blob, True) for path, blob in resources[name]]
            if hasattr(module, 'patch_keybind') and kb.is_file():
                plan.pending[kb] = patch_file(kb, module.remove, features.current(kb))
            continue

        # The companion itself only needs its types and its host; every other hook decorates one shell file and is
        # dropped alone when that file changes.
        transformations = module.transformations(QS)
        host = {path: transform for path, transform in transformations.items() if path in (QS/'qmldir', QS/'Shell.qml')}

        def apply(name=name, host=host):
            features.edit_all(host)
            features.blobs(resources[name])
        run(name, COMPANION_LABELS[name], apply, requires=('core',))
        for path, transform in transformations.items():
            if path not in host:
                run(hook_name(name, path), f'{COMPANION_LABELS[name]} in {path.name}',
                    lambda path=path, transform=transform: edit(path, transform), requires=(name,))
        if hasattr(module, 'patch_keybind'):
            run('shortcut:' + name, COMPANION_LABELS[name] + ' shortcut',
                lambda module=module: edit(kb, lambda value: module.patch_keybind(value, shell_qml())), requires=(name,))

    # Bar outlines (Addons → General, off by default).
    run('network-feedback', 'Network connection feedback', lambda: features.edit_all(network_feedback.transformations(QS)), requires=('core',))
    run('network-forget', 'Forget saved wifi networks', lambda: features.edit_all(network_forget.transformations(QS)), requires=('core',))
    run('bar-outline', 'Animated bar outlines', lambda: features.edit_all(bar_outline.transformations(QS)), requires=('core',))
    for path, transform in snowhush.transformations(QS).items():
        run(hook_name('snow-hush', path), f'Snow on {path.name}', lambda path=path, transform=transform: edit(path, transform), requires=('snow-hush',))

    # Boot intro (Addons → General, on by default).
    def boot_intro():
        features.edit_all(bootintro.transformations(QS))
        features.blobs(bootintro_resources)
    run('boot-intro', 'Boot intro', boot_intro, requires=('core',))

    # NativeCalendar is the stock panel, captured before the wrapper takes its place: the native UI remains the source
    # of truth for both seasonal states.
    wrapper, native = QS/'calendar/CalendarPopup.qml', QS/'calendar/NativeCalendar.qml'

    def calendar_panel():
        stock = features.current(wrapper)
        features.write(native, patch_file(wrapper, calendar_with_keyboard, stock), before=stock, created=True)
        features.write(wrapper, payload_text('CalendarPopup.qml'), created=True)
    run('calendar-panel', 'Clock panel extensions', calendar_panel, requires=('core',))
    run('halloween:panel', 'Halloween clock panel', lambda: edit(native, lambda text: seasonal_surfaces.calendar(seasonal.patch_calendar(text))),
        requires=('halloween', 'calendar-panel'))
    run('calendar:panel', 'Google Calendar in the clock panel', lambda: (edit(wrapper, agenda.patch_wrapper), edit(native, agenda.patch_native)),
        requires=('calendar', 'calendar-panel'))
    run('christmas:panel', 'Christmas clock panel', lambda: (edit(wrapper, christmas.patch_calendar_wrapper), edit(native, christmas.patch_native_calendar)),
        requires=('christmas', 'calendar-panel'))
    dashboard = QS/'calendar/Dashboard.qml'
    if dashboard.is_file():
        run('dashboard-focus', 'Clock panel keyboard', lambda: edit(dashboard, focus_dashboard), requires=('core',))
        run('calendar:dashboard', 'Google Calendar keyboard', lambda: edit(dashboard, agenda.patch_dashboard), requires=('calendar',))
    # Remove files retired by older addon releases.
    plan.blobs += [(QS/'calendar/LegacyCalendar.qml', b'', True), (QS/'AddonDesktopGlass.qml', b'', True)]

    # An addon that is not part of this install loses its card on the settings tabs.
    for companion in COMPANIONS:
        if 'core' in plan.applied and companion.name not in plan.applied:
            for tab in (QS/'guide/AddonsTab.qml', QS/BANNER_TAB):
                plan.pending[tab] = patch_file(tab, companion.module.remove, plan.pending[tab])
    if kb in plan.pending:
        plan.pending[kb] = patch_file(kb, lambda value: remove_inline_settings(value, '--'), plan.pending[kb])
    plan.shader_dirs = [(QS/'seasonal/shaders', 'atmosphere', shader_name), (QS/'capri/shaders', 'sprite', sprite_name)]
    return plan


def manifest_of(plan):
    """patched: every managed upstream file (shell-folder relative; '../scripts/screenshot.sh' is src/scripts/screenshot.sh);
    created: every file copied from the payload; keybinds: absolute path of the Hyprland keybinds file, patched by marked blocks."""
    created = {show_path(path) for path in plan.created}
    patched = {show_path(path) for path in plan.pending if path != plan.keybinds and path not in plan.created}
    patched |= set(OVERWRITES)
    created |= {show_path(path) for path, _, removing in plan.blobs if not removing}
    return {'patched': sorted(patched), 'created': sorted(created), 'keybinds': str(plan.keybinds)}


# --------------------------------------------------------------------------- applying
def _mode_of(path, screenshot=None):
    mode = stat.S_IMODE(path.stat().st_mode) if path.exists() else 0o644
    return mode | 0o755 if path == screenshot else mode


def shell_ops(plan):
    """Operations that would change the shell: ('write', path, bytes, mode) or ('delete', path)."""
    ops = []
    for path, text in plan.pending.items():
        data, mode = text.encode('utf-8'), _mode_of(path, plan.screenshot)
        if path.is_file() and path.read_bytes() == data and stat.S_IMODE(path.stat().st_mode) == mode: continue
        ops.append(('write', path, data, mode))
    for path, blob, removing in plan.blobs:
        if removing:
            if path.exists(): ops.append(('delete', path))
        elif not (path.exists() and path.read_bytes() == blob):
            ops.append(('write', path, blob, _mode_of(path)))
    # Qt caches GPU programs by URL across hot reloads. Keep only the package matching this source.
    for shader_dir, stem, keep in plan.shader_dirs:
        if not shader_dir.exists(): continue
        for path in sorted(shader_dir.iterdir()):
            owned = path.name == stem + '.frag.qsb' or re.fullmatch(stem + r'\.[a-f0-9]{12}\.frag\.qsb', path.name)
            if owned and path.name != keep and ('delete', path) not in ops:
                ops.append(('delete', path))
    for path in (clawd.stale_shaders(QS, everything=plan.options['without_clawd']) + bootintro.stale_shaders(QS)
                 + christmas.stale_shaders(QS, everything=plan.options['without_christmas'])):
        if ('delete', path) not in ops:
            ops.append(('delete', path))
    return ops


def deploy_ops():
    """DEPLOY/scripts mirrors SOURCE/scripts exactly; stale DEPLOY/install.py and DEPLOY/payload leftovers go."""
    ops = []
    if SOURCE == DEPLOY.resolve():
        return ops
    for name in ('install.py', 'payload'):
        if os.path.lexists(DEPLOY/name):
            ops.append(('remove', DEPLOY/name))
    src, dst = SOURCE/'scripts', DEPLOY/'scripts'
    wanted = {}
    for path in sorted(src.rglob('*')):
        relative = path.relative_to(src)
        if '__pycache__' in relative.parts or path.suffix == '.pyc': continue
        wanted[relative] = path
    if dst.is_symlink() or (dst.exists() and not dst.is_dir()):
        ops.append(('remove', dst))
    stale = []
    if dst.is_dir() and not dst.is_symlink():
        for path in sorted(dst.rglob('*')):
            relative = path.relative_to(dst)
            if '__pycache__' in relative.parts or path.suffix == '.pyc': continue
            if relative not in wanted or (wanted[relative].is_dir() != (path.is_dir() and not path.is_symlink())):
                if not any(parent in stale for parent in path.parents):
                    stale.append(path)
    ops += [('remove', path) for path in stale]
    for relative, path in wanted.items():
        target = dst/relative
        if path.is_dir(): continue
        same = (target.is_file() and not target.is_symlink() and target not in stale and target.read_bytes() == path.read_bytes()
                and stat.S_IMODE(target.stat().st_mode) == stat.S_IMODE(path.stat().st_mode))
        if not same: ops.append(('copy', path, target))
    return ops


def write_atomic(path, data, mode):
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, name = tempfile.mkstemp(dir=path.parent, prefix='.' + path.name)
    try:
        os.fchmod(fd, mode)
        with os.fdopen(fd, 'wb') as stream: stream.write(data)
        os.replace(name, path)
    except BaseException:
        try: os.unlink(name)
        except OSError: pass
        raise


def backup_name(path, plan_keybinds):
    if path == plan_keybinds: return Path('hypr/keybinds.lua')
    if path == QS.parent.parent/'bin/serpantinum': return Path('bin/serpantinum')
    try: return path.relative_to(QS)
    except ValueError: return Path(os.path.relpath(path, QS.parent))


def save_backup(path, backup, keybinds):
    if path.exists() or path.is_symlink():
        saved = backup/backup_name(path, keybinds)
        saved.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(path, saved, follow_symlinks=False)


def restore_backup(path, backup, keybinds):
    """Put a shell file back the way save_backup() found it."""
    saved = backup/backup_name(path, keybinds)
    if saved.exists() or saved.is_symlink():
        if path.exists() or path.is_symlink(): remove_path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(saved, path, follow_symlinks=False)
    else:
        remove_path(path)


def remove_path(path):
    if path.is_dir() and not path.is_symlink(): shutil.rmtree(path)
    else: path.unlink(missing_ok=True)


# --------------------------------------------------------------------------- gate, lock, state
def gate(force=False):
    """Version gate. Returns (serpantinum_state, compat_status, warnings); raises InstallError when too old."""
    state = release.serpantinum_state()
    compat = release.load_compat(SOURCE/'compat.json')
    status = release.compat_status(state['version'], compat)
    entry = compat.get('serpantinum') or {}
    warnings = []
    if status == 'too_old':
        message = f"Serpantinum {state['version']} is older than the minimum these addons support ({entry.get('min')})"
        if not force:
            raise InstallError(message, hint='Update Serpantinum first, or pass --force to try anyway (patches still fail closed). Nothing was modified.')
        warnings.append(message + '; continuing because of --force')
    elif status == 'newer_than_tested':
        warnings.append(f"Serpantinum {state['version']} is newer than the tested {entry.get('tested')}; continuing (patches fail closed if anything moved)")
    elif status == 'unknown':
        warnings.append('Could not determine the Serpantinum version or compatibility range; continuing (patches fail closed if anything moved)')
    return state, status, warnings


class Lock:
    def __init__(self):
        self.path = release.state_dir()/'install.lock'
        self.handle = None

    def __enter__(self):
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.handle = open(self.path, 'a+')
        try:
            fcntl.flock(self.handle, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError as error:
            self.handle.close()
            raise InstallBusy('Another addons install or uninstall is already running', str(self.path), 'lock',
                              'Wait for it to finish, or remove the lock file if no installer is running.') from error
        return self

    def __exit__(self, *exc):
        try: fcntl.flock(self.handle, fcntl.LOCK_UN)
        finally: self.handle.close()


def git_commit():
    try:
        result = subprocess.run(['git', '-C', str(SOURCE), 'rev-parse', '--short', 'HEAD'], capture_output=True, text=True, timeout=10)
        return result.stdout.strip() or None if result.returncode == 0 else None
    except (OSError, subprocess.SubprocessError):
        return None


def forget_seen_markers():
    path = Path(os.environ.get('QS_SETTINGS') or HOME/'.config/serpantinum/settings.json')
    try:
        data = json.loads(path.read_text())
        if isinstance(data, dict) and data.pop('addonsV2SeenNew', None) is not None:
            tmp = path.with_name(path.name + '.tmp')
            tmp.write_text(json.dumps(data, indent=2))
            os.replace(tmp, path)
    except (OSError, ValueError):
        pass


def record_install(result, options, state):
    channel = 'release' if SOURCE == (DEPLOY/'source').resolve() else 'dev'
    try: version = (SOURCE/'VERSION').read_text().strip() or None
    except OSError: version = None
    if release.read_install_state() is None:   # first install, or a reinstall after an uninstall (an update keeps install.json): the "new" outlines show again
        forget_seen_markers()
    without = [c.name for c in COMPANIONS if options['without_' + c.name]] + (['beamer'] if options['without_beamer'] else [])
    old = release.read_install_state() or {}
    previous = old.get('version') if old.get('version') != version else old.get('previous_version')
    release.write_install_state({
        'previous_version': previous, 'version': version, 'commit': git_commit(), 'channel': channel, 'source': str(SOURCE),
        'source_fingerprint': release.source_fingerprint(SOURCE),
        'serpantinum_version': state['version'], 'serpantinum_commit': state['commit'],
        'installed_at': datetime.now(timezone.utc).isoformat(timespec='seconds'),
        'without': without, 'manifest': result.manifest, 'written': result.written,
        'disabled': result.disabled, 'skipped': result.skipped,
    })
    for name in ('VERSION', 'compat.json', 'whatsnew.json'):
        if (SOURCE/name).is_file():
            shutil.copyfile(SOURCE/name, release.state_dir()/name)


def say(report, message):
    if not report.get('quiet'):
        print(message)


# --------------------------------------------------------------------------- staging
def stock_fetcher(commit):
    """callable(relative) -> stock bytes of the installed commit (None: not an upstream file); LookupError otherwise."""
    upstream = Upstream(commit) if commit else None

    def fetch(relative):
        if upstream is None:
            raise LookupError('the installed Serpantinum commit is unknown')
        try:
            return upstream.fetch(relative)
        except UpstreamUnavailable as error:
            raise LookupError(f'no stock copy at Serpantinum {commit}: {error}') from error
    return fetch


@contextlib.contextmanager
def staged_shell(qs):
    """Point every shell path at the copy `qs`; commands written into keybinds keep the installed shell."""
    global QS, LIVE_QS
    live, previous = QS, LIVE_QS
    QS, LIVE_QS = qs, live
    try:
        yield
    finally:
        QS, LIVE_QS = live, previous


class Result:
    """What the shell should look like: `ops` brings the installed files there."""
    def __init__(self):
        self.ops, self.touched = [], set()
        self.manifest, self.written, self.originals = {}, {}, []
        self.skipped, self.warnings, self.disabled = [], [], None


def relative_to_shell(path, root):
    try: return path.relative_to(root).as_posix()
    except ValueError: return None


def diagnose(plan, stock, stage, cache, sandbox, unattended):
    """Load the staged shell. Returns (features to leave out -> reason, reason to give up entirely or None, warnings)."""
    qs, stock_qs = stage/'src/quickshell', stock/'src/quickshell'
    excluded, warnings = {}, []
    for path in plan.history:
        if (path.suffix == '.sh' or path.name == 'serpantinum') and path.is_file():
            error = verify.shell_syntax(path)
            if error:
                for feature in plan.touched_by(path):
                    excluded[feature] = f'broke a shell script: {error}'
    if not verify.enabled():
        return excluded, None, warnings
    try:
        failures, partial = verify.check(qs, sandbox)
        if failures and 'stock' not in cache:
            cache['stock'] = {f.key for f in verify.check(stock_qs, sandbox)[0]}
    except verify.Unavailable as error:
        if unattended:
            return excluded, f'the patched shell could not be checked ({error})', warnings
        return excluded, None, [f'The patched shell could not be checked before installing: {error}']
    if partial:
        warnings.append('No Wayland session: window components were not checked')
    for failure in failures:
        if failure.key in cache.get('stock', ()):
            continue                  # already broken without us
        chain = failure.chain or [(failure.target, 0, failure.text)]
        owners = [plan.blame(qs/name, line) for name, line, _ in chain]
        guilty = next((o for o in reversed(owners) if o and o != 'core'), None)
        if guilty:
            excluded.setdefault(guilty, f'would not load: {failure}')
            continue
        files = {name for name, _, _ in chain} | {failure.target}
        if not any((stock_qs/name).is_file() for name in files):
            warnings.append(f'An addon screen does not load on this version: {failure}')
            continue                  # only our own file: the shell itself is unaffected
        touching = set().union(*(plan.touched_by(qs/name) for name in files)) - {'core'}
        if not touching:
            return excluded, f'the patched shell would not load: {failure}', warnings
        for feature in touching:
            excluded.setdefault(feature, f'would not load: {failure}')
    return excluded, None, warnings


def prepare(options, state, unattended=False):
    """Stage the stock shell, apply every addon that fits it, and compare with the installed one. Writes nothing there."""
    result = Result()
    live = QS.parent.parent
    if not (QS/'Shell.qml').is_file():
        raise InstallError('Serpantinum is not installed', show_path(QS/'Shell.qml'), 'prepare', 'Install Serpantinum first. Nothing was modified.')
    record = release.read_install_state()
    with tempfile.TemporaryDirectory(prefix='serpantinum-addons-') as work:
        work = Path(work)
        stock, stage = work/'stock', work/'stage'
        pristine.copy_shell(live, stock)
        try:
            result.touched = pristine.clean(stock, record, DEPLOY/'pristine', stock_fetcher(state['commit']))
        except pristine.Unresolved as error:
            raise InstallError(f'Cannot recover the stock version of {error.relative}: {error.why}', error.relative, 'prepare',
                               f'Go online (or clone Serpantinum into {upstream_cache()}) and run the installer again. Nothing was modified.') from error
        excluded, cache = {}, {}
        while True:
            shutil.rmtree(stage, ignore_errors=True)
            shutil.copytree(stock, stage, symlinks=True)
            with staged_shell(stage/'src/quickshell'):
                plan = build_plan(excluded=excluded, **options)
                ops = shell_ops(plan)
                for op in ops:
                    if op[1] == plan.keybinds: continue
                    if op[0] == 'write': write_atomic(op[1], op[2], op[3])
                    else: op[1].unlink()
                manifest = manifest_of(plan)
            found, reason, warnings = diagnose(plan, stock, stage, cache, work/'sandbox', unattended)
            fresh = {name: why for name, why in found.items() if name not in excluded}
            if reason is None and found and not fresh:
                reason = 'the incompatible addons could not be isolated'
            if reason or not fresh:
                break
            excluded.update(fresh)
        result.skipped = list(plan.skipped.values())
        result.warnings = warnings
        if reason is None:
            if 'core' not in plan.applied:
                reason = plan.skipped['core']['reason']
            elif set(plan.applied) <= {'core', 'beamer', 'shortcut:window-switching'}:
                reason = 'none of the addons fits this version of the shell'
        result.disabled = reason
        final = stock if reason else stage
        if reason:
            manifest = {'patched': [], 'created': [], 'keybinds': str(plan.keybinds)}
        result.manifest = manifest

        wanted = set(result.touched)
        for op in ops:
            relative = relative_to_shell(op[1], stage)
            if relative: wanted.add(relative)
        for entry in manifest['patched'] + manifest['created']:
            relative = pristine._root_relative(entry)
            wanted.add(relative)
            ours, original = final/relative, stock/relative
            if not ours.is_file(): continue
            data, before = ours.read_bytes(), original.read_bytes() if original.is_file() else None
            if data == before: continue
            result.written[relative] = {'sha': pristine.digest(data), 'original': None if before is None else pristine.digest(before)}
            if before is not None: result.originals.append(before)

        deletes, writes = [], []
        for relative in sorted(wanted):
            ours, installed = final/relative, live/relative
            if ours.is_file():
                data, mode = ours.read_bytes(), stat.S_IMODE(ours.stat().st_mode)
                if installed.is_file() and installed.read_bytes() == data and stat.S_IMODE(installed.stat().st_mode) == mode: continue
                writes.append(('write', installed, data, mode))
            elif installed.is_file() or installed.is_symlink():
                deletes.append(('delete', installed))
        # New files first, then type registrations, then the patched files that use them; deletions last.
        writes.sort(key=lambda op: (op[1].name == 'qmldir') + 2 * op[1].exists())
        result.ops = writes + deletes
        if not reason and plan.keybinds in plan.pending:
            data = plan.pending[plan.keybinds].encode('utf-8')
            if not (plan.keybinds.is_file() and plan.keybinds.read_bytes() == data):
                result.ops.append(('write', plan.keybinds, data, _mode_of(plan.keybinds)))
    return result


# --------------------------------------------------------------------------- install
def install(without_halloween=False, without_capri=False, without_clawd=False, without_tokens=False, check=False, force=False, quiet=False, without_beamer=False,
            without_calendar=False, without_christmas=False, unattended=False):
    """Install (or, with check=True, only compute) the addons. Raises InstallError; returns a report dict."""
    report = {'quiet': quiet, 'changes': 0, 'changed_files': [], 'warnings': [], 'backup': None, 'skipped': [], 'disabled': None}
    options = {'without_halloween': without_halloween, 'without_capri': without_capri, 'without_clawd': without_clawd,
               'without_tokens': without_tokens, 'without_beamer': without_beamer, 'without_calendar': without_calendar,
               'without_christmas': without_christmas}
    configure_paths()
    state, status, report['warnings'] = gate(force)
    for warning in report['warnings']:
        say(report, f'warning: {warning}')
    if check:
        return _install_locked(report, state, options, check, unattended)
    with Lock():
        return _install_locked(report, state, options, check, unattended)


def _install_locked(report, state, options, check, unattended):
    # Everything is computed and loaded in a copy first; the installed shell is only touched with the final result.
    result = prepare(options, state, unattended)
    extra = deploy_ops()
    report['changes'] = len(result.ops) + len(extra)
    report['changed_files'] = [show_path(op[1]) for op in result.ops] + ['~deploy/' + os.path.relpath(op[-1], DEPLOY) for op in extra]
    report['skipped'], report['disabled'] = result.skipped, result.disabled
    for warning in result.warnings:
        report['warnings'].append(warning)
        say(report, f'warning: {warning}')
    for entry in result.skipped:
        say(report, f"skipped: {entry['label']} — {entry['reason']}")
    if result.disabled:
        say(report, f'The addons cannot be installed on this Serpantinum version, the shell stays stock: {result.disabled}')
    if check:
        say(report, f"check ok: {report['changes']} change(s) would be made; nothing was written")
        return report
    # Before any shell file changes: a hooks file we cannot rewrite stops the whole run.
    if options['without_clawd']:
        clawd.uninstall_hooks()
    backup = DEPLOY/'backups'/datetime.now().strftime('%Y%m%d-%H%M%S-%f')
    keybinds = keybinds_path()
    done = []
    try:
        for op in result.ops:
            path = op[1]
            existed = path.exists() or path.is_symlink()
            if not backup.exists(): backup.mkdir(parents=True)
            save_backup(path, backup, keybinds)
            if op[0] == 'write': write_atomic(path, op[2], op[3])
            else: path.unlink()
            done.append((path, existed))
        if result.ops: report['backup'] = str(backup)
        for op in extra:
            if op[0] == 'remove':
                remove_path(op[1])
            else:
                op[2].parent.mkdir(parents=True, exist_ok=True)
                if os.path.lexists(op[2]) and not op[2].is_file(): remove_path(op[2])
                shutil.copy2(op[1], op[2])
        for data in result.originals:
            pristine.remember(DEPLOY/'pristine', data)
        record_install(result, options, release.serpantinum_state())
        pristine.prune(DEPLOY/'pristine', result.written)
    except BaseException:
        for path, existed in reversed(done):
            try:
                if existed: restore_backup(path, backup, keybinds)
                else: remove_path(path)
            except OSError:
                pass
        raise
    remove_empty_folders([op[1] for op in result.ops if op[0] == 'delete'])
    say(report, f"v2 installed: {len(result.ops)} shell files changed; backups: {backup}")
    say(report, repair.service(SOURCE, HOME))
    if not result.disabled:
        say(report, tokens.service(DEPLOY, HOME, remove=options['without_tokens']))
        say(report, agenda.service(DEPLOY, HOME, remove=options['without_calendar']))
        say(report, beamer_launcher(options['without_beamer']))
    return report


def remove_empty_folders(deleted):
    """Folders the addons created and have just emptied (deepest first)."""
    for directory in sorted({p.parent for p in deleted}, key=lambda d: len(d.parts), reverse=True):
        while directory != QS and QS in directory.parents:
            try: directory.rmdir()
            except OSError: break
            directory = directory.parent


# --------------------------------------------------------------------------- repair
def repair_shell(quiet=False, settle=3):
    """Run by the systemd watcher after a shell update and at login. Returns a report, or None when nothing to do."""
    configure_paths()
    time.sleep(settle)      # let the Serpantinum installer finish writing
    record = release.read_install_state()
    state = release.serpantinum_state()
    if not (QS/'Shell.qml').is_file():
        return None
    reason = repair.needed(record, state, QS.parent.parent)
    if not reason:
        if not quiet: print('addons are in place; nothing to repair')
        return None
    if not quiet: print(f'repairing: {reason}')
    repair.wait_for_session()
    names = [c.name for c in COMPANIONS] + ['beamer']
    options = {'without_' + name: name in (record.get('without') or []) for name in names}
    try:
        for attempt in range(30):
            try:
                report = install(force=True, quiet=quiet, unattended=True, **options)
                break
            except InstallBusy:
                if attempt == 29: raise
                time.sleep(10)
    except InstallError as error:
        repair.notify('Addons could not be re-applied', f'{error.message}\nRun addons.py doctor for details.', urgent=True)
        raise
    if report['changes'] and repair.reload_shell(QS):
        time.sleep(settle)      # the notification server is part of the shell that is reloading
    if report['disabled']:
        repair.notify('Addons paused', f"Serpantinum {state['version']} is not compatible yet, so the shell was left stock.\n{report['disabled']}", urgent=True)
    elif report['skipped']:
        labels = ', '.join(entry['label'] for entry in report['skipped'])
        repair.notify('Addons re-applied', f"Paused on Serpantinum {state['version']}: {labels}")
    else:
        repair.notify('Addons re-applied', f"Everything works on Serpantinum {state['version']}.")
    return report


# (probe, packages per package manager). Probe: a command, 'module:NAME', 'file:PATH' or 'pkgconfig:NAME'.
# None = not packaged: the note tells the user what to install (Hyprland belongs to the desktop setup).
BEAMER_TOOLS = (
    ('flatpak', {'pacman': 'flatpak', 'dnf': 'flatpak', 'xbps': 'flatpak'}),
    ('wl-paste', {'pacman': 'wl-clipboard', 'dnf': 'wl-clipboard', 'xbps': 'wl-clipboard'}),
    ('wayland-scanner', {'pacman': 'wayland', 'dnf': 'wayland-devel', 'xbps': 'wayland-devel'}),
    ('pkgconfig:wayland-client', {'pacman': 'wayland', 'dnf': 'wayland-devel', 'xbps': 'wayland-devel'}),
    ('cc', {'pacman': 'gcc', 'dnf': 'gcc', 'xbps': 'gcc'}),
    ('pkg-config', {'pacman': 'pkgconf', 'dnf': 'pkgconf-pkg-config', 'xbps': 'pkg-config'}),
    ('module:evdev', {'pacman': 'python-evdev', 'dnf': 'python3-evdev', 'xbps': 'python3-evdev'}),
    ('file:/usr/share/wayland-protocols/staging/ext-data-control/ext-data-control-v1.xml',
     {'pacman': 'wayland-protocols', 'dnf': 'wayland-protocols-devel', 'xbps': 'wayland-protocols-devel'}),
    ('hyprctl', None),
)
BEAMER_APP = 'uk.co.kalkman.beamer'


def _beamer_missing(tool):
    if tool.startswith('module:'):
        return importlib.util.find_spec(tool[7:]) is None
    if tool.startswith('file:'):
        return not Path(tool[5:]).is_file()
    if tool.startswith('pkgconfig:'):
        return not shutil.which('pkg-config') or subprocess.run(['pkg-config', '--exists', tool[10:]], capture_output=True).returncode != 0
    return shutil.which(tool) is None


def ensure_beamer_dependencies():
    """Install the missing Beamer tools with the system package manager. The Beamer Flatpak must already be installed; raises RuntimeError otherwise."""
    if not services_enabled():
        return  # tests: never touch the real package manager or Flatpak remotes
    missing = [(tool, packages) for tool, packages in BEAMER_TOOLS if _beamer_missing(tool)]
    unpackaged = [tool for tool, packages in missing if packages is None]
    if unpackaged:
        raise RuntimeError('Hyprland is required (hyprctl not found): install it with the desktop setup')
    if missing:
        manager = next((m for m, cmd in (('pacman', 'pacman'), ('dnf', 'dnf'), ('xbps', 'xbps-install')) if shutil.which(cmd)), None)
        if manager is None:
            raise RuntimeError('no supported package manager (pacman, dnf, xbps-install) to install ' + ', '.join(t for t, _ in missing))
        packages = list(dict.fromkeys(p[manager] for _, p in missing))
        argv = {'pacman': ['sudo', 'pacman', '-S', '--needed'], 'dnf': ['sudo', 'dnf', 'install'],
                'xbps': ['sudo', 'xbps-install', '-S']}[manager] + packages
        if not sys.stdout.isatty():
            # the manager captures our output: a sudo password prompt would be invisible and hang the install
            argv.insert(1, '-n')
        print('Beamer: installing missing dependencies: ' + ' '.join(argv), file=sys.stderr)
        if subprocess.run(argv).returncode != 0:
            raise RuntimeError('installing ' + ' '.join(packages) + ' failed (run it yourself: ' + ' '.join(a for a in argv if a != '-n') + ')')
        still = [tool for tool, _ in missing if _beamer_missing(tool)]
        if still:
            raise RuntimeError('still missing after install: ' + ', '.join(still))
    if not shutil.which('flatpak'):
        raise RuntimeError('Flatpak is not available')
    from_list = subprocess.run(['flatpak', 'list', '--user', '--app', '--columns=application,version'], capture_output=True, text=True).stdout
    if not any(row.startswith(BEAMER_APP + '\t') for row in from_list.splitlines()):
        raise RuntimeError(f'the user Flatpak {BEAMER_APP} is not installed; integration skipped until you install it from Flathub')


def beamer_launcher(remove):
    """Register (or remove) the Beamer launcher. Beamer is optional: a failure is a note, never an error."""
    setup_path = DEPLOY/'scripts/beamer/setup.py'
    if not setup_path.is_file():
        return 'Beamer: addon files not deployed; launcher untouched'
    try:
        previous, sys.dont_write_bytecode = sys.dont_write_bytecode, True
        try:
            setup = _load('addons_beamer_setup', setup_path)
        finally:
            sys.dont_write_bytecode = previous
        if remove:
            preserved = setup.uninstall()
            return 'Beamer launcher removed' + (f'; kept modified files: {", ".join(map(str, preserved))}' if preserved else '')
        ensure_beamer_dependencies()
        return f'Beamer launcher installed: {setup.install(setup_path.parent)}'
    except Exception as error:
        return f'Beamer: launcher not installed ({error}); optional, rerun later with scripts/beamer/setup.py install'


# --------------------------------------------------------------------------- uninstall
class UpstreamUnavailable(Exception):
    pass


def upstream_cache():
    return Path(os.environ.get('SERPANTINUM_UPSTREAM_CACHE') or HOME/'.cache/serpantinum-installer')


class Upstream:
    """Pristine files of the installed Serpantinum commit: local clone first, raw.githubusercontent.com as fallback."""
    def __init__(self, commit):
        self.commit, self.cache = commit, upstream_cache()
        self.local = None

    def _git(self, *args):
        return subprocess.run(['git', '-C', str(self.cache), *args], capture_output=True, timeout=60)

    def has_local_commit(self):
        if self.local is None:
            try: self.local = self.cache.is_dir() and self._git('cat-file', '-e', self.commit + '^{commit}').returncode == 0
            except (OSError, subprocess.SubprocessError): self.local = False
        return self.local

    def fetch(self, relative):
        """bytes, or None when the file does not exist at that commit. UpstreamUnavailable when it cannot be told."""
        if self.has_local_commit():
            try: result = self._git('show', f'{self.commit}:{relative}')
            except (OSError, subprocess.SubprocessError) as error: raise UpstreamUnavailable(str(error)) from error
            return result.stdout if result.returncode == 0 else None
        return self._http(relative)

    def _http(self, relative, probe=True):
        if probe and not hasattr(self, '_probed'):
            self._probed = True
            if self._http('src/quickshell/Shell.qml', probe=False) is None:
                raise UpstreamUnavailable(f'commit {self.commit} is unknown to {UPSTREAM_RAW}')
        try:
            with urllib.request.urlopen(f'{UPSTREAM_RAW}/{self.commit}/{relative}', timeout=10) as response:
                return response.read()
        except urllib.error.HTTPError as error:
            if error.code == 404: return None
            raise UpstreamUnavailable(f'HTTP {error.code} for {relative}') from error
        except (urllib.error.URLError, OSError) as error:
            raise UpstreamUnavailable(f'offline or unreachable ({error})') from error


KEYBIND_BLOCK = re.compile(r'\n*^-- BEGIN (serpantinum-[\w-]*v2) ([^\n]+)\n.*?^-- END \1 \2[ \t]*(?:\n|\Z)', re.S | re.M)


def strip_keybind_blocks(text):
    """Remove every managed `-- BEGIN serpantinum-*-v2 <name>` ... `-- END ... <name>` block, one at a time
    so adjacent blocks do not leave blank lines behind. The rest of the user's file is untouched."""
    text = patch_brightness_keybinds(text, remove=True)
    while KEYBIND_BLOCK.search(text):
        text = KEYBIND_BLOCK.sub('\n', text, count=1)
    return text


def addon_state_dirs():
    state_home = Path(os.environ.get('XDG_STATE_HOME') or HOME/'.local/state')
    tokens_dir = Path(os.environ.get('TOKENS_STATE_DIR') or HOME/'.local/state/serpantinum/tokens')
    candidates = [tokens_dir, state_home/'serpantinum/tokens', state_home/'serpantinum/capri', state_home/'serpantinum/clawd']
    seen, result = set(), []
    for path in candidates:
        if path not in seen: seen.add(path); result.append(path)
    return result


def within_addon_data(path):
    """True only when `path` resolves inside a known addon data dir, so an env override cannot widen --purge."""
    state_home = Path(os.environ.get('XDG_STATE_HOME') or HOME/'.local/state')
    roots = {(base/name).resolve() for base in (state_home, HOME/'.local/state') for name in ('serpantinum', 'serpantinum-addons-v2')}
    resolved = path.resolve()
    return any(resolved != root and root in resolved.parents for root in roots)


def uninstall_targets(state):
    """(patched Paths, created Paths, keybinds Path) from install.json, or derived from the engine's own mappings."""
    saved = state if state and isinstance(state.get('manifest'), dict) else None
    if saved:
        manifest = saved['manifest']
        resolve = lambda entry: Path(os.path.normpath(QS/entry))
        patched = [resolve(entry) for entry in manifest.get('patched', [])]
        created = [resolve(entry) for entry in manifest.get('created', [])]
        keybinds = Path(manifest['keybinds']) if manifest.get('keybinds') else keybinds_path()
        origin = 'install.json'
    else:
        plan = build_plan()
        manifest = manifest_of(plan)
        found, _ = pristine.candidates(QS.parent.parent, None)
        patched = [Path(os.path.normpath(QS/entry)) for entry in manifest['patched']] + [QS/name for name in WALLPAPER_FILES]
        patched += [QS.parent.parent/relative for relative in sorted(found)]
        created = [Path(os.path.normpath(QS/entry)) for entry in manifest['created']]
        keybinds = plan.keybinds
        origin = 'the installer mappings (no install.json)'
    return patched, created, keybinds, origin


def sweep_shaders():
    """Hashed shader packages left behind by older installs (the manifest only lists the current names)."""
    found = []
    for shader_dir, stem in ((QS/'seasonal/shaders', 'atmosphere'), (QS/'capri/shaders', 'sprite')):
        if shader_dir.is_dir():
            found += [p for p in sorted(shader_dir.iterdir()) if p.name == stem + '.frag.qsb' or re.fullmatch(stem + r'\.[a-f0-9]{12}\.frag\.qsb', p.name)]
    found += clawd.stale_shaders(QS, everything=True)
    found += christmas.stale_shaders(QS, everything=True)
    found += bootintro.stale_shaders(QS, everything=True)
    return found


# Legacy: removes the we-layerd unit left by the retired scene bridge.
def stop_wallpaper_unit(report):
    unit = HOME/'.config/systemd/user/we-layerd.service'
    if not unit.is_file(): return
    if 'Wallpaper Engine scenes for Serpantinum' not in unit.read_text(errors='replace'):
        report['kept'].append(f'{unit} (not created by the addons)')
        return
    if services_enabled():
        for args in (['disable', '--now', 'we-layerd.service'], ['daemon-reload']):
            try: subprocess.run(['systemctl', '--user', *args], capture_output=True, text=True, timeout=30)
            except (OSError, subprocess.SubprocessError): pass
    unit.unlink()
    report['removed'].append(str(unit))


def uninstall(purge=False, check=False, quiet=False):
    """Restore Serpantinum byte-identical from its installed upstream commit and remove everything the addons added."""
    report = {'quiet': quiet, 'changes': 0, 'changed_files': [], 'warnings': [], 'backup': None, 'removed': [], 'restored': [], 'kept': []}
    configure_paths()
    if check:
        return _uninstall_locked(report, purge, check)
    with Lock():
        return _uninstall_locked(report, purge, check)


def _uninstall_locked(report, purge, check):
    ss = release.serpantinum_state()
    commit = ss['commit']
    if not commit:
        raise InstallError('Cannot tell which Serpantinum commit is installed (SERPANTINUM_COMMIT is missing)',
                           hint='Restore the shell with the Serpantinum installer instead (`serpantinum update`); nothing was modified.')
    state = release.read_install_state()
    patched, created, keybinds, origin = uninstall_targets(state)
    upstream = Upstream(commit)
    targets = []
    for path in dict.fromkeys(patched + created):   # unique, order kept
        relative = os.path.relpath(path, QS.parent.parent)
        if relative.startswith('..'):
            raise InstallError(f'Refusing to touch {path}: outside the Serpantinum folder', str(path), 'manifest', 'install.json looks damaged; nothing was modified.')
        try:
            targets.append((path, upstream.fetch(relative)))
        except UpstreamUnavailable as error:
            raise InstallError(f'Cannot read the original {relative} at Serpantinum {commit}: {error}', relative, 'restore',
                               f'Clone https://github.com/ilyamiro/serpantinum into {upstream.cache} (or set SERPANTINUM_UPSTREAM_CACHE) '
                               'or go online, then retry. Nothing was modified.') from error
    ops = []
    for path, blob in targets:
        if blob is None:
            if path.exists() or path.is_symlink(): ops.append(('delete', path))
        elif not (path.is_file() and path.read_bytes() == blob):
            ops.append(('write', path, blob))
    for path in sweep_shaders():
        if ('delete', path) not in ops: ops.append(('delete', path))
    keybind_old = keybinds.read_text(encoding='utf-8') if keybinds.is_file() else None
    keybind_new = strip_keybind_blocks(keybind_old) if keybind_old is not None else None
    if keybind_new is not None and re.search(r'^-- BEGIN serpantinum-[\w-]*v2 ', keybind_new, re.M):
        report['warnings'].append(f'{keybinds}: a managed block has no matching END line and was left in place')
    beamer_state = Path(os.environ.get('XDG_STATE_HOME') or HOME/'.local/state')/'serpantinum-addons-v2/beamer-install.json'
    beamer_setup, beamer_remove, beamer_keep = None, [], []
    if beamer_state.exists() or beamer_state.is_symlink():
        candidates = (SOURCE/'scripts/beamer/setup.py', DEPLOY/'scripts/beamer/setup.py')
        setup_path = next((p for p in candidates if p.is_file()), None)
        if setup_path is None:
            raise InstallError('Cannot remove the Beamer launcher: addon setup.py is missing', str(beamer_state), 'beamer',
                               'Restore the addons checkout and retry; nothing was modified.')
        try:
            beamer_setup = _load('addons_beamer_setup', setup_path)
            beamer_remove, beamer_keep = beamer_setup.uninstall_plan()
        except (OSError, ValueError, RuntimeError) as error:
            raise InstallError(f'Cannot inspect Beamer launcher ownership: {error}', str(beamer_state), 'beamer',
                               'Check the Beamer install state and retry; nothing was modified.') from error
    report['changed_files'] = [show_path(op[1]) for op in ops]
    if keybind_new is not None and keybind_new != keybind_old: report['changed_files'].append(show_path(keybinds))
    report['changed_files'] += [str(path) for path in beamer_remove]
    report['kept'] += [f'{path} (modified Beamer file)' for path in beamer_keep]
    report['changes'] = len(report['changed_files'])
    for warning in report['warnings']: say(report, f'warning: {warning}')
    if check:
        say(report, f"uninstall check ok (restoring from {origin}): {report['changes']} file(s) would change; nothing was written")
        return report
    backup = DEPLOY/'backups'/(datetime.now().strftime('%Y%m%d-%H%M%S-%f') + '-uninstall')
    report['backup'] = str(backup)
    for op in ops: save_backup(op[1], backup, keybinds)
    if keybind_new is not None and keybind_new != keybind_old: save_backup(keybinds, backup, keybinds)
    install_json = release.state_dir()/'install.json'
    if install_json.is_file():
        (backup/'state').mkdir(parents=True, exist_ok=True)
        shutil.copy2(install_json, backup/'state/install.json')
    clawd.uninstall_hooks()    # may refuse (foreign hook file): stops before any shell file changes
    if beamer_setup is not None:
        preserved = beamer_setup.uninstall()
        report['removed'] += [str(path) for path in beamer_remove if path not in preserved and not path.exists()]
        report['kept'] += [f'{path} (modified Beamer file)' for path in preserved if path not in beamer_keep]
    for op in ops:
        if op[0] == 'write': write_atomic(op[1], op[2], _mode_of(op[1]))
        else: op[1].unlink()
        report['removed' if op[0] == 'delete' else 'restored'].append(show_path(op[1]))
    # Empty addon folders left behind (deepest first); never anything that still holds files.
    for directory in sorted({p.parent for p in created if p.parent != QS}, key=lambda d: len(d.parts), reverse=True):
        while directory != QS and QS in directory.parents:
            try: directory.rmdir()
            except OSError: break
            directory = directory.parent
    if keybind_new is not None and keybind_new != keybind_old:
        write_atomic(keybinds, keybind_new.encode('utf-8'), _mode_of(keybinds))
        report['removed'].append(f'managed blocks in {keybinds}')
    report['kept'].append(f'everything else in {keybinds}' if keybinds.exists() else str(keybinds))
    say(report, repair.service(SOURCE, HOME, remove=True))
    say(report, tokens.service(DEPLOY, HOME, remove=True))
    say(report, agenda.service(DEPLOY, HOME, remove=True))
    stop_wallpaper_unit(report)
    for leftover in ('scripts', 'install.py', 'payload', 'pristine'):
        if SOURCE == DEPLOY.resolve(): break    # the checkout itself lives at DEPLOY: never delete it
        if os.path.lexists(DEPLOY/leftover):
            remove_path(DEPLOY/leftover)
            report['removed'].append(str(DEPLOY/leftover))
    state_dir = release.state_dir()
    if purge:
        cache_home = Path(os.environ.get('XDG_CACHE_HOME') or HOME/'.cache')
        snow_hush_cache = cache_home/'serpantinum-addons-v2/snowhush'
        if snow_hush_cache.exists() or snow_hush_cache.is_symlink():
            remove_path(snow_hush_cache)
            report['removed'].append(str(snow_hush_cache))
        for path in addon_state_dirs():
            if path.exists():
                if not within_addon_data(path):
                    report['kept'].append(f'{path} (kept (outside addon data dirs))')
                    continue
                remove_path(path)
                report['removed'].append(f'{path} (addon data)')
        if state_dir.exists():
            remove_path(state_dir)
            report['removed'].append(f'{state_dir} (addons state)')
    else:
        for name in ('install.json', 'compat.json', 'VERSION', 'whatsnew.json', 'whatsnew.seen'):
            if (state_dir/name).is_file():
                (state_dir/name).unlink()
                report['removed'].append(str(state_dir/name))
        for path in addon_state_dirs():
            if path.exists(): report['kept'].append(f'{path} (addon data; use --purge to delete)')
        if state_dir.exists(): report['kept'].append(f'{state_dir} (other addons state; use --purge to delete)')
    report['kept'] += [str(DEPLOY/name) for name in ('backups', 'source') if (DEPLOY/name).exists()]
    if not backup.exists(): report['backup'] = None
    say(report, f"v2 uninstalled: {len(report['restored'])} file(s) restored from upstream, {report['changes'] - len(report['restored'])} removed/edited; backup: {report['backup']}")
    for title in ('restored', 'removed', 'kept'):
        if report[title]: say(report, f'{title}:\n  ' + '\n  '.join(report[title]))
    say(report, 'Run `serpantinum reload` to apply.')
    return report


# --------------------------------------------------------------------------- CLI
def print_error(error):
    print(f'✗ {error.message}', file=sys.stderr)
    if error.file or error.patch:
        print(f"  why: {error.patch or 'check'} failed on {error.file or 'the installation'}", file=sys.stderr)
    if error.hint:
        print(f'  → {error.hint}', file=sys.stderr)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('--without-halloween', action='store_true', help='Remove the seasonal layer while retaining other v2 addons')
    parser.add_argument('--without-christmas', action='store_true', help='Remove the Christmas seasonal effects while retaining other v2 addons')
    parser.add_argument('--without-capri', action='store_true', help='Remove the Capri desktop pet while retaining other v2 addons')
    parser.add_argument('--without-clawd', action='store_true', help='Remove the Clawd desktop pet while retaining other v2 addons')
    parser.add_argument('--without-tokens', action='store_true', help='Remove the AI token widget and its collector service while retaining other v2 addons')
    parser.add_argument('--without-calendar', action='store_true', help='Remove the calendar (Google Calendar / iCal) addon and its sync service while retaining other v2 addons')
    parser.add_argument('--without-beamer', action='store_true', help='Skip the Beamer (KVM) integration: launcher and compositor adapters')
    parser.add_argument('--check', action='store_true', help='Compute everything but write nothing')
    parser.add_argument('--json', action='store_true', help='Print one JSON object instead of prose (with --check, install or --uninstall)')
    parser.add_argument('--uninstall', action='store_true', help='Restore Serpantinum from its upstream commit and remove the addons')
    parser.add_argument('--purge', action='store_true', help='With --uninstall: also delete addon state and data (tokens DB, Capri/Clawd state)')
    parser.add_argument('--force', action='store_true', help='Install even when Serpantinum is older than the supported minimum')
    parser.add_argument('--repair', action='store_true', help='Re-apply the last install if a shell update replaced it (run by the update watcher)')
    args = parser.parse_args(argv)
    if args.purge and not args.uninstall:
        parser.error('--purge only works together with --uninstall')
    configure_paths()
    userpath.extend_environ()
    report, errors, code = {}, [], 0
    try:
        if args.repair:
            report = repair_shell(quiet=args.json) or {}
        elif args.uninstall:
            report = uninstall(purge=args.purge, check=args.check, quiet=args.json)
        else:
            report = install(without_halloween=args.without_halloween, without_capri=args.without_capri, without_clawd=args.without_clawd,
                             without_tokens=args.without_tokens, without_beamer=args.without_beamer, without_calendar=args.without_calendar,
                             without_christmas=args.without_christmas, check=args.check, force=args.force, quiet=args.json)
    except InstallError as error:
        errors, code = [error], error.code
        if not args.json: print_error(error)
    if report.get('disabled') and not args.repair:
        errors, code = [InstallError(f"No addon could be installed: {report['disabled']}", patch='verify',
                                     hint=f'The shell is left stock. Check for an addons update or open an issue at {ISSUES}')], 2
        if not args.json: print_error(errors[0])
    if args.json:
        try:
            state = release.serpantinum_state()
            status = release.compat_status(state['version'], release.load_compat(SOURCE/'compat.json'))
        except Exception:
            state, status = {}, 'unknown'
        output = {'ok': not errors, 'changes': report.get('changes', 0), 'serpantinum': state, 'compat': status,
                  'errors': [e.as_dict() for e in errors]}
        output.update({k: report[k] for k in ('changed_files', 'warnings', 'backup', 'removed', 'restored', 'kept', 'skipped', 'disabled') if k in report})
        print(json.dumps(output, indent=2))
    return code


if __name__ == '__main__':
    sys.exit(main())
