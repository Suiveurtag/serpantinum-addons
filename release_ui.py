"""In-shell addons update / version / uninstall UI (Settings window).

Owns its own mark, distinct from install.py's 'serpantinum-addons-v2', so that
install.py's block stripping and this module's remove() never touch each other.
Every patch is fail-closed (anchor must occur exactly once), idempotent (marker
present -> unchanged) and wrapped in `// BEGIN <MARK> <name>` / `// END ...`.
"""
import re

MARK = 'serpantinum-addons-release-v2'

# repo-relative payload -> QS-relative destination.
# The singleton lives next to upstream's Updater.qml (singletons/system has no
# qmldir, so the name cannot also resolve as an implicit same-directory type).
PAYLOADS = {
    'payload/AddonsUpdater.qml': 'singletons/system/AddonsUpdater.qml',
    'payload/AddonsUpdateButton.qml': 'guide/AddonsUpdateButton.qml',
    'payload/AddonsReleaseCard.qml': 'guide/AddonsReleaseCard.qml',
    'payload/AddonsWhatsNew.qml': 'singletons/system/AddonsWhatsNew.qml',
    'payload/AddonsWhatsNewPopup.qml': 'whatsnew/AddonsWhatsNewPopup.qml',
}

QMLDIR = {
    'qmldir': ['singleton AddonsUpdater 1.0 singletons/system/AddonsUpdater.qml',
               'singleton AddonsWhatsNew 1.0 singletons/system/AddonsWhatsNew.qml',
               'AddonsWhatsNewPopup 1.0 whatsnew/AddonsWhatsNewPopup.qml'],
    'guide/qmldir': ['AddonsUpdateButton 1.0 AddonsUpdateButton.qml', 'AddonsReleaseCard 1.0 AddonsReleaseCard.qml'],
}


def payloads():
    return dict(PAYLOADS)


def qmldir_entries():
    return {path: list(lines) for path, lines in QMLDIR.items()}


def _block(indent, name, body):
    lines = ''.join(indent + line + '\n' if line else '\n' for line in body)
    return f'{indent}// BEGIN {MARK} {name}\n{lines}{indent}// END {MARK} {name}\n'


def _insert(text, name, anchor, block, after, label):
    if f'// BEGIN {MARK} {name}\n' in text:
        return text
    if text.count(anchor) != 1:
        raise ValueError(f'{label} anchor changed')
    return text.replace(anchor, anchor + block if after else block + anchor, 1)


def patch_sidebar(text):
    anchor = '            onClicked: popup.gotoTab("about")\n        }\n'
    block = _block('        ', 'sidebar button', ['AddonsUpdateButton { popup: sidebar.popup }'])
    text = _insert(text, 'sidebar button', anchor, block, True, 'Guide sidebar update button')
    # The Addons → Banners sub-tab row gets the one-time Christmas update highlight.
    row_anchor = '                                            hasChildren: subBlock.isGroup\n'
    row = _block(' ' * 44, 'banners highlight', [
        'AddonButtonEffect {',
        '    anchors.fill: parent',
        '    active: (AddonsWhatsNew.bannerPending || AddonsWhatsNew.bannerHighlight) && mainRow.entry.key === "addons_banners"',
        '    cornerRadius: ThemeBackend.borderRadius',
        '}',
    ])
    return _insert(text, 'banners highlight', row_anchor, row, True, 'Guide sidebar Banners row')


def patch_about(text):
    # Keep the shell's available-state description hidden because the addons
    # terminal button owns that state.  The upstream About tab has changed
    # indentation and moved this column into a Loader more than once, so
    # match the property shape rather than the old layout depth.
    description_pattern = re.compile(
        r'(?m)^(?P<indent>[ \t]*)visible: Updater\.state === "available"'
        r'(?:\n(?P=indent)[ \t]*\|\| Updater\.state === "[^"]+")*'
    )
    description = description_pattern.search(text)
    replacement = 'visible: Updater.state === "needs_system" || Updater.state === "error" || Updater.state === "external" // ' + MARK + ' shell update description'
    if replacement not in text:
        if not description:
            raise ValueError('About update description anchor changed')
        text = text[:description.start()] + description.group('indent') + replacement + text[description.end():]

    update_pattern = re.compile(
        r'(?m)^(?P<indent>[ \t]*)FillButton \{\n'
        r'(?P=indent)[ \t]+visible: Updater\.state === "ready"\n'
    )
    update_match = update_pattern.search(text)
    if not update_match:
        raise ValueError('About shell update button anchor changed')
    update_anchor = update_match.group(0)
    update_indent = update_match.group('indent')
    update_button = _block(update_indent, 'shell update button', [
        'FillButton {',
        '    visible: Updater.state === "available"',
        '    Layout.fillWidth: true',
        '    Layout.preferredHeight: rootObj.s(38)',
        '    buttonText: I18n.t("updater.about.update") || "Update"',
        '    buttonIcon: "󰚰"',
        '    accentColor: ThemeBackend.green',
        '    baseColor: ThemeBackend.surface0',
        '    hoverColor: Qt.alpha(ThemeBackend.green, 0.15)',
        '    textColor: ThemeBackend.green',
        '    filledTextColor: ThemeBackend.crust',
        '    cornerRadius: ThemeBackend.borderRadius',
        '    textFontSize: rootObj.s(12)',
        '    iconFontSize: rootObj.s(16)',
        '    fillDuration: 1200',
        '    onTriggered: {',
        '        if (shellUpdateTerminal.running) return;',
        '        Updater.terminalMissing = false;',
        '        shellUpdateTerminal.running = true;',
        '    }',
        '}',
        'Process {',
        '    id: shellUpdateTerminal',
        '    command: ["bash", Updater.terminalScript, Updater.launcherTerminalCommand(),',
        '        I18n.t("updater.terminal.close_prompt") || "Press Enter to close this window.",',
        '        "python3", Quickshell.env("HOME") + "/.local/share/serpantinum-addons-v2/scripts/shell-update/tui.py"]',
        '    onExited: function(code) { if (code !== 0) Updater.terminalMissing = true; }',
        '}',
        'Text {',
        '    visible: Updater.state === "available" && Updater.terminalMissing',
        '    Layout.fillWidth: true',
        '    wrapMode: Text.WordWrap',
        '    text: I18n.t("updater.terminal.not_found") || "No terminal app was found. Open a terminal and run serpantinum update."',
        '    font.family: ThemeBackend.fontFamily',
        '    font.pixelSize: rootObj.s(12)',
        '    color: ThemeBackend.red',
        '}',
    ])
    text = _insert(text, 'shell update button', update_anchor, update_button, False, 'About shell update button')
    card_anchor = '            RowLayout {\n                Layout.fillWidth: true\n                spacing: rootObj.s(16)\n'
    card = _block('            ', 'about card', ['AddonsReleaseCard { rootObj: aboutTabRoot.rootObj; Layout.fillWidth: true }', ''])
    text = _insert(text, 'about card', card_anchor, card, False, 'About info rows')
    footer_anchor = '            RowLayout {\n                Layout.alignment: Qt.AlignHCenter\n                spacing: rootObj.s(12)\n'
    uninstall = _block('            ', 'about uninstall', [
        'RowLayout {',
        '    Layout.alignment: Qt.AlignHCenter',
        '    spacing: rootObj.s(12)',
        '',
        '    FillButton {',
        '        Layout.preferredWidth: rootObj.s(260)',
        '        Layout.preferredHeight: rootObj.s(42)',
        '        buttonText: "Uninstall addons"',
        '        buttonIcon: "󰆴"',
        '        accentColor: ThemeBackend.red',
        '        baseColor: ThemeBackend.surface0',
        '        hoverColor: Qt.alpha(ThemeBackend.red, 0.15)',
        '        textColor: ThemeBackend.red',
        '        filledTextColor: ThemeBackend.crust',
        '        cornerRadius: ThemeBackend.borderRadius',
        '        textFontSize: rootObj.s(12)',
        '        iconFontSize: rootObj.s(16)',
        '        fillDuration: 1500',
        '        onTriggered: {',
        '            if (AddonsUpdater.launch("--focus uninstall")) rootObj.dismissHost();',
        '        }',
        '    }',
        '}',
        '',
    ])
    text = _insert(text, 'about uninstall', footer_anchor, uninstall, False, 'About GitHub footer')
    github_anchor = '                    onTriggered: Quickshell.execDetached(["xdg-open", "https://github.com/ilyamiro/serpantinum"])\n                }\n'
    if github_anchor not in text:
        github_anchor = '                    onTriggered: AppMatcher.execDetached(["xdg-open", "https://github.com/ilyamiro/serpantinum"])\n                }\n'
    github = _block('                ', 'about github fork', [
        'ClickButton {',
        '    Layout.preferredWidth: rootObj.s(260)',
        '    Layout.preferredHeight: rootObj.s(42)',
        '    horizontalPadding: rootObj.s(14)',
        '    cornerRadius: ThemeBackend.borderRadius',
        '    buttonText: "Suiveurtag/serpantinum"',
        '    textFontSize: rootObj.s(13)',
        '    buttonIcon: "󰊤"',
        '    iconFontSize: rootObj.s(16)',
        '    accentColor: ThemeBackend.surface0',
        '    textColor: ThemeBackend.text',
        '    onTriggered: Quickshell.execDetached(["xdg-open", "https://github.com/suiveurtag/serpantinum"])',
        '}',
    ])
    return _insert(text, 'about github fork', github_anchor, github, True, 'About GitHub button')


def patch_popup(text):
    anchor = '        Updater.checkUpdate();\n'
    block = _block('        ', 'check', ['AddonsUpdater.check(false);'])
    return _insert(text, 'check', anchor, block, True, 'Guide popup update check')


def patch_shell(text):
    anchor = '    PopoutManager {}\n'
    block = _block('    ', 'whats new', ['LazyLoader {', '    active: AddonsWhatsNew.isOpen', '    AddonsWhatsNewPopup {}', '}'])
    return _insert(text, 'whats new', anchor, block, False, 'Shell popout manager')


def _qmldir_patch(path):
    def patch(text):
        if text and not text.endswith('\n'):
            text += '\n'
        present = set(text.splitlines())
        for line in QMLDIR[path]:
            if line not in present:
                text += line + '\n'
        return text
    return patch


def patch_drag_chip(text):
    """The "Update" chip of Bar → Modules → Buttons is outlined once, the first time it is shown (addonsV2SeenNew "update").
    The bar's own update icon is not outlined: the chip is where the user drags it."""
    chip = _block(' ' * 28, 'update chip state', [
        'property bool updateOutline: false',
        'Component.onCompleted: {',
        '    if (chipId !== "update") return;',
        '    const ids = Config.getSetting("addonsV2SeenNew", []);',
        '    if (Array.isArray(ids) && ids.indexOf("update") !== -1) return;',
        '    updateOutline = true;',
        '    Config.setSetting("addonsV2SeenNew", (Array.isArray(ids) ? ids : []).concat(["update"]));',
        '}',
        'Timer { interval: 2600; running: chip.updateOutline; onTriggered: chip.updateOutline = false }',
        '',
    ])
    text = _insert(text, 'update chip state', '                            readonly property real btnWidth: btn.implicitWidth\n',
                   chip, True, 'Drag chip width')
    outline = _block(' ' * 32, 'update chip outline', [
        'AddonButtonEffect {',
        '    anchors.fill: btn',
        '    cornerRadius: ThemeBackend.borderRadius',
        '    active: chip.updateOutline',
        '}',
    ])
    return _insert(text, 'update chip outline', '                                    textFontSize: editor.s(12)\n                                }\n',
                   outline, True, 'Drag chip button')


def remove(text):
    text = text.replace('                                visible: Updater.state === "needs_system" || Updater.state === "error" || Updater.state === "external" // ' + MARK + ' shell update description',
                        '                                visible: Updater.state === "available"\n                                    || Updater.state === "needs_system"\n                                    || Updater.state === "error"\n                                    || Updater.state === "external"')
    text = text.replace('                            visible: Updater.state === "needs_system" || Updater.state === "error" || Updater.state === "external" // ' + MARK + ' shell update description',
                        '                            visible: Updater.state === "available"\n                                || Updater.state === "needs_system"\n                                || Updater.state === "error"\n                                || Updater.state === "external"')
    # Trees patched by 2.2.5 and older (Serpantinum 2.7.2 layout).
    text = text.replace('                            visible: Updater.state === "needs_system" // ' + MARK + ' shell update description',
                        '                            visible: Updater.state === "available"\n                                || Updater.state === "needs_system"')
    text = re.sub(r'^[ ]*// BEGIN ' + re.escape(MARK) + r' ([^\n]+)\n.*?^[ ]*// END ' + re.escape(MARK) + r' \1\n',
                  '', text, flags=re.S | re.M)
    for lines in QMLDIR.values():
        for line in lines:
            text = re.sub(r'^' + re.escape(line) + r'\n', '', text, flags=re.M)
    return text


def transformations(qs):
    return {
        qs/'qmldir': _qmldir_patch('qmldir'),
        qs/'guide/qmldir': _qmldir_patch('guide/qmldir'),
        qs/'guide/GuideSidebar.qml': patch_sidebar,
        qs/'guide/AboutTab.qml': patch_about,
        qs/'guide/GuidePopup.qml': patch_popup,
        qs/'Shell.qml': patch_shell,
        qs/'reusables/guide/DragChipEditor.qml': patch_drag_chip,
    }
