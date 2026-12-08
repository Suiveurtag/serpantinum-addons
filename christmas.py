"""Christmas: seasonal presentation hooks across the shell. Owns its mark so other companions never strip it.

Every hook is a marked block inserted after a single anchor line; an unknown anchor stops the install (fail closed),
a reinstall replaces the block (idempotent) and remove() takes every block and declaration out again.
"""
import hashlib
import json
import re
from pathlib import Path

MARK = 'serpantinum-christmas-v2'
# Effects dropped when the shell gained its own: their files and shell hooks are cleaned from earlier installs.
RETIRED = ('ChristmasRibbon', 'ChristmasWidget')
# Single lines of the shell changed in place; remove() puts each original back.
THEME_ROW = '        ThemeChristmasRow { tab: themeTabRoot }\n'
THEME_ROW_MOVED = f'        // {MARK} moved to the banner: ThemeChristmasRow {{ tab: themeTabRoot }}\n'
BEAMS_OFF = f' && !Christmas.network /* {MARK} beams */'
TYPES = ['singleton Christmas 1.0 christmas/Christmas.qml'] + [f'{name} 1.0 christmas/{name}.qml' for name in
         ('ChristmasSettings', 'ChristmasCard', 'ChristmasHost', 'ChristmasPanel', 'ChristmasTouch', 'ChristmasGarland',
          'ChristmasFrost', 'ChristmasLights', 'ChristmasBow', 'ChristmasHolly', 'ChristmasBurst',
          'ChristmasIntro', 'ChristmasWindowLights', 'ChristmasSendOff', 'ChristmasClock', 'ChristmasFreeze', 'ChristmasTrain', 'ChristmasSleigh', 'ChristmasLauncher', 'ChristmasNetwork', 'ChristmasHold', 'ChristmasHearth')]


# The shell's own pine strands, replaced by the addon's lights while the banner is on: lines changed in place
# (original, replacement), each put back by remove().
def _swapped(line, new):
    return line, f'{new} /* {MARK} lights */\n'


PANEL_BULBS = _swapped('model: decor.garlandBulbs\n', 'model: Christmas.present ? [] : decor.garlandBulbs')
STRAND_CANVAS = _swapped('visible: garland.activeStrand\n', 'visible: garland.activeStrand && !garland.addon')
STRAND_BULBS = _swapped('model: garland.bulbList\n', 'model: garland.addon ? [] : garland.bulbList')
MEDIA_CANVAS = _swapped('visible: decor.showGarland\n', 'visible: decor.showGarland && !Christmas.present')
MEDIA_BULBS = _swapped('model: decor.showGarland ? decor.bulbs : []\n', 'model: decor.showGarland && !Christmas.present ? decor.bulbs : []')
PILL_BULBS = ('model: decor.showGarland ? Math.max(',
              f'model: /* {MARK} lights */ decor.showGarland && !Christmas.present ? Math.max(')
TIME_CANVAS = ('            anchors.fill: parent\n            onWidthChanged: requestPaint()\n',
               f'            anchors.fill: parent\n            visible: !Christmas.present /* {MARK} lights */\n            onWidthChanged: requestPaint()\n')
TIME_BULBS = _swapped('model: 5\n', 'model: Christmas.present ? 0 : 5')
SWAPS = (PANEL_BULBS, STRAND_CANVAS, STRAND_BULBS, MEDIA_CANVAS, MEDIA_BULBS, PILL_BULBS, TIME_CANVAS, TIME_BULBS)


def _swap(text, pair):
    old, new = pair
    if new in text:
        return text
    if text.count(old) != 1:
        raise ValueError(f'Christmas anchor changed: lights ({old.strip()})')
    return text.replace(old, new)


def _lights(text, anchor, geometry, unit, seed, active='Christmas.present'):
    return insert(text, anchor, 'strand lights', f'''
Loader {{
    {geometry}; z: 1; enabled: false
    active: {active}
    sourceComponent: ChristmasGarland {{ unit: {unit}; seed: {seed} }}
}}
''')


def _panel_strand(left, right, seed, unit='0.9 * decor.u'):
    def patch(text):
        text = _optional(text, '        id: garlandCanvas\n', 'strand off', 'visible: !Christmas.present\n')
        if '        id: garlandCanvas\n' not in text:
            return text
        text = _swap(text, PANEL_BULBS)
        geometry = (f'x: decor.{left}; y: decor.garlandHookY - decor.u; height: 24 * decor.u\n'
                    f'    width: decor.width - decor.{left} - decor.{right}')
        return _lights(text, '    id: decor\n', geometry, unit, seed)
    return patch


def patch_clock_strand(text):
    # The top of the clock panel carries no lights at all.
    text = insert(text, '        id: garlandCanvas\n', 'strand off', 'visible: false\n')
    return _swap(text, CLOCK_OFF)


CLOCK_OFF = ('model: decor.garlandBulbs\n', f'model: [] /* {MARK} lights */\n')
SWAPS += (CLOCK_OFF,)


FLOATING_NATIVE_GARLAND = _swapped('        visible: opacity > 0.01\n',
                                   '        visible: opacity > 0.01 && !Christmas.present')


def patch_floating_strand(text):
    # Serpantinum 2.6 draws Quick Actions garland bulbs in a shader layer and
    # no longer exposes the legacy `decor.garlandBulbs` repeater. The addon lights
    # replace that native top garland while the banner is on: its layer is hidden,
    # and the lights sit on `decor`, not inside the layer, so they stay visible.
    if 'id: wideGarlandLayer' in text and 'decor.garlandBulbs' not in text:
        text = _swap(text, FLOATING_NATIVE_GARLAND)
    else:
        text = insert(text, '            id: garlandCanvas\n', 'strand off', 'visible: !Christmas.present\n')
        text = _swap(text, PANEL_BULBS)
    geometry = ('x: decor.garlandLeftInset; y: decor.garlandHookY; height: 18 * decor.u\n'
                '    width: Math.max(0, decor.width - decor.garlandLeftInset - decor.garlandRightInset)')
    return _lights(text, '    id: decor\n', geometry, '0.7 * decor.u', 31)


def _bar_face_strand(seed):
    """Bar modules (actions, system monitor): the garland runs along the face while the banner is on, like the tray's."""
    def patch(text):
        return insert(text, '    id: root\n', 'face lights', f'''
Loader {{
    anchors.fill: parent
    z: 2
    enabled: false
    active: Christmas.present && root.isFaceVisible
    sourceComponent: ChristmasGarland {{
        edge: root.isVertical ? (root.barWindow && root.barWindow.barPosition === "right" ? "right" : "left") : "top"
        seed: {seed}
    }}
}}
''')
    return patch


def patch_widget_garland(text):
    text = _swap(_swap(text, STRAND_CANVAS), STRAND_BULBS)
    return insert(text, '    id: garland\n', 'strand lights', '''
property bool addonLights: true
readonly property bool addon: addonLights && Christmas.present
Loader {
    x: garland.inset; y: garland.hookY - garland.u; width: garland.span; height: 22 * garland.safeU
    enabled: false
    active: garland.addon && garland.activeStrand
    sourceComponent: ChristmasGarland { unit: 0.85 * garland.safeU; seed: garland.seed % 97 }
}
''')


def patch_lock_notifications(text):
    # Notifications keep the shell's own garland.
    return insert(text, '    WidgetGarland {\n', 'lock strand', '    addonLights: false\n')


def patch_music_panel_lights(text):
    return insert(text, '    id: popupRoot\n', 'music panel lights', """
Loader {
    parent: mainWrapper
    x: popupRoot.s(26); y: 0
    width: Math.max(0, mainWrapper.width - 2 * popupRoot.s(26)); height: popupRoot.s(32)
    z: 300; enabled: false
    active: Christmas.panels && popupRoot.visible
    sourceComponent: ChristmasGarland { unit: popupRoot.s(1.35); seed: 23 }
}
""")


def patch_music_decor(text):
    text = _panel_strand('garlandInset', 'garlandInset', 23)(text)
    return re.sub(r'^[ \t]*// BEGIN ' + MARK + r' strand lights\n.*?^[ \t]*// END ' + MARK + r' strand lights\n', '', text, flags=re.S | re.M)


def patch_media_strand(text):
    text = _swap(_swap(text, MEDIA_CANVAS), MEDIA_BULBS)
    geometry = ('x: decor.cornerInset; y: 0; height: 14 * decor.u\n'
                '    width: decor.width - 2 * decor.cornerInset')
    return _lights(text, '    id: decor\n', geometry, '0.75 * decor.u', 41, 'Christmas.present && decor.showGarland')


def patch_pill_strand(text):
    text = _swap(_swap(text, MEDIA_CANVAS), PILL_BULBS)
    geometry = ('x: decor.garlandInset; y: decor.garlandY - 2 * decor.u; height: 8 * decor.u\n'
                '    width: decor.width - 2 * decor.garlandInset')
    return _lights(text, '    id: decor\n', geometry, '0.5 * decor.u', 'decor.seed', 'Christmas.present && decor.showGarland')


def patch_notification_strand(text):
    text = re.sub(r'^[ \t]*// BEGIN ' + MARK + r' strand off\n.*?^[ \t]*// END ' + MARK + r' strand off\n', '', text, flags=re.S | re.M)
    text = _swap(text, PANEL_BULBS)
    geometry = ('x: decor.garlandInset; y: decor.garlandHookY - decor.card.s(1); height: decor.card.s(24)\n'
                '    width: Math.max(0, decor.width - 2 * decor.garlandInset)')
    return _lights(text, '    id: decor\n', geometry, 'decor.card.s(0.9)', 'decor.seed')


def patch_tray_strand(text):
    return insert(text, '    id: root\n', 'tray lights', """
Loader {
    anchors.fill: parent
    z: 2
    enabled: false
    active: Christmas.present && root.isFaceVisible
    sourceComponent: ChristmasGarland {
        edge: root.isVertical ? (root.barWindow && root.barWindow.barPosition === "right" ? "right" : "left") : "top"
        seed: 59
    }
}
""")


def patch_time_strand(text):
    text = _swap(_swap(text, TIME_CANVAS), TIME_BULBS)
    geometry = 'x: garland.startX; y: 0; width: garland.width - garland.startX; height: garland.height + face.px * 3'
    return _lights(text, '        id: garland\n', geometry, 'face.px * 0.8', 47)


def remove_blocks(text):
    return re.sub(r'^[ \t]*// BEGIN ' + MARK + r' ([^\n]+)\n.*?^[ \t]*// END ' + MARK + r' \1\n', '', text, flags=re.S | re.M)


def insert(text, anchor, name, block, *, before=False):
    """Insert `block` (written at indent 0) before or after the single line `anchor`, at the anchor's indentation."""
    text = re.sub(r'^[ \t]*// BEGIN ' + MARK + ' ' + re.escape(name) + r'\n.*?^[ \t]*// END ' + MARK + ' ' + re.escape(name) + r'\n',
                  '', text, flags=re.S | re.M)
    if text.count(anchor) != 1:
        raise ValueError(f'Christmas anchor changed: {name} ({anchor.strip()})')
    indent = anchor[:len(anchor) - len(anchor.lstrip(' '))]
    body = ''.join(indent + line if line.strip() else line for line in block.strip('\n').splitlines(keepends=True))
    marked = f'{indent}// BEGIN {MARK} {name}\n{body}\n{indent}// END {MARK} {name}\n'
    return text.replace(anchor, marked + anchor if before else anchor + marked, 1)


def patch_qmldir(text):
    text = re.sub(r'^\w+ 1\.0 christmas/(?:' + '|'.join(RETIRED) + r')\.qml\n', '', text, flags=re.M)
    for declaration in TYPES:
        if declaration not in text:
            text = text.rstrip('\n') + '\n' + declaration + '\n'
    return text


def patch_shell(text):
    # Window lights and the switch-on garland live in their own layer windows, one per screen.
    text = re.sub(r'^[ \t]*// BEGIN ' + MARK + r' host\n.*?^[ \t]*// END ' + MARK + r' host\n', '', text, flags=re.S | re.M)
    anchor = '    function ensureScreenshotOverlay() {\n'
    if text.count(anchor) != 1:
        raise ValueError('Christmas shell anchor changed')
    return text.replace(anchor, f'    // BEGIN {MARK} host\n    ChristmasHost {{}}\n    // END {MARK} host\n' + anchor, 1)


PANEL_EDGE = '''edge: {
    if (scene === "guide" || scene === "wallpaper") return "center";
    if (scene === "system") return masterWindow.barPosition === "right" ? "left" : "right";
    if (scene === "notifications") return "left";
    if (scene === "calendar" && (masterWindow.barPosition === "left" || masterWindow.barPosition === "right")) return "top";
    return masterWindow.barPosition;
}'''


def patch_main(text):
    # Window-sized layer over the panels: the gift unwrapping and the holly sit outside the panel's clipping.
    return insert(text, '    id: masterWindow\n', 'panel gift', '''
Loader {
    id: christmasGift; enabled: false; anchors.fill: parent; z: 11
    readonly property bool shown: masterWindow.isVisible && masterWindow.currentActive !== "hidden"
    // stays loaded a moment after the panel goes, for the outro (reading `item` in `active` would be a binding loop)
    property bool held: false
    property Timer linger: Timer { interval: 200; onTriggered: christmasGift.held = false }
    onShownChanged: if (shown) { linger.stop(); held = true; } else linger.restart()
    // The last panel shown, kept through "hidden": a layer created as the wallpaper picker closes would send it off.
    readonly property string current: masterWindow.currentActive
    property string last: ""
    onCurrentChanged: if (current !== "hidden") last = current
    active: Christmas.panels && held && last !== "wallpaper"
    sourceComponent: ChristmasPanel {
        open: christmasGift.shown && masterWindow.targetActive !== "hidden"
        panelRect: Qt.rect(masterWindow._animX, masterWindow._animY, masterWindow._animW, masterWindow._animH)
        scene: masterWindow.currentActive
        serial: masterWindow.switchGeneration
        screenName: masterWindow.screen ? masterWindow.screen.name : ""
        cornerRadius: ThemeBackend.borderRadius
''' + '\n'.join('        ' + line for line in PANEL_EDGE.splitlines()) + '''
    }
}
''')


def patch_launcher(text):
    return insert(text, '    id: launcherWindow\n', 'launcher gift', '''
Loader {
    id: christmasGift; enabled: false; anchors.fill: parent; z: 201
    readonly property bool shown: launcherWindow.isVisible
    property bool held: false
    property Timer linger: Timer { interval: 200; onTriggered: christmasGift.held = false }
    onShownChanged: if (shown) { linger.stop(); held = true; } else linger.restart()
    active: Christmas.panels && held
    sourceComponent: ChristmasPanel {
        panelRect: Qt.rect(container.x, container.y, container.width, container.height)
        scene: "launcher"
        edge: launcherWindow.attachEdge
        open: launcherWindow.isVisible
        screenName: launcherWindow.screen ? launcherWindow.screen.name : ""
        cornerRadius: container.dynamicCornerRadius
    }
}
Loader {
    // baubles hung as the query is written, in the same window-sized layer
    enabled: false; anchors.fill: parent; z: 202; opacity: container.opacity
    active: Christmas.launcher && launcherWindow.isVisible && container.animProgress > 0.85
    sourceComponent: ChristmasLauncher {
        panelRect: Qt.rect(container.x, container.y, container.width, container.height)
        query: searchInput.text
        resultsHeight: launcherWindow.targetLauncherHeight
        above: launcherWindow.attachEdge === "bottom"
    }
}
''')


def patch_draggable(text):
    text = insert(text, '    id: root\n', 'slider wheel option', '''
property bool christmasDisableWheel: false
''')
    return insert(text, '        onWheel: wheel => {\n', 'slider wheel guard', '''
if (root.christmasDisableWheel) { wheel.accepted = false; return; }
''')


def patch_settings_row(text):
    # Explicit parent/property: SettingsRow's default children are controls. Banner rows (custom content) stay clear.
    return insert(text, '    id: root\n', 'row frost', '''
readonly property bool christmasFrostEligible: root.customLeftContent === null && root.height <= root.s(110)
property HoverHandler christmasHover: HoverHandler {
    parent: root
    enabled: Christmas.settings && root.christmasFrostEligible && root.isOwnTabLive()
}
property Item christmasFrost: Loader {
    parent: root
    anchors.fill: parent
    enabled: false
    active: Christmas.settings && root.christmasFrostEligible
    sourceComponent: ChristmasFrost {
        visible: root.isOwnTabLive()
        active: Christmas.enabled
        engaged: root.enabled && !root.dimmed && (root.christmasHover.hovered || root.highlightFlash > 0.1)
        cornerRadius: root.cornerRadius
    }
}
''')


def _button(text, bell):
    return insert(text, '    id: root\n', 'button touch', '''
property Item christmasTouch: Loader {
    parent: root
    anchors.fill: parent
    z: 9
    enabled: false
    active: Christmas.buttons && root.visible
    sourceComponent: ChristmasTouch {
        cornerRadius: root.cornerRadius
        hovered: root.isHoveredOrHighlighted && root.enabled
        bell: BELL
    }
}
Connections {
    target: root
    function onClicked() { if (root.christmasTouch.item) root.christmasTouch.item.press(btnMa.mouseX, btnMa.mouseY); }
}
'''.replace('BELL', bell))


def patch_icon_button(text):
    return _button(text, 'btnContainer')


def patch_click_button(text):
    return _button(text, 'null')


def patch_fill_button(text):
    # A hold-to-confirm button pulls a cracker: drawn apart while held, snapping when it fires.
    text = insert(text, '    id: root\n', 'button hold', '''
property Item christmasHold: Loader {
    parent: root
    anchors.fill: parent
    z: 22
    enabled: false
    active: Christmas.buttons && root.visible && root.fillLevel > 0.001
    sourceComponent: ChristmasHold {
        charge: root.fillLevel
        done: root.isTriggered
        cornerRadius: root.effectiveRadius
    }
}
''')
    return insert(text, '    id: root\n', 'button cracker', '''
property Item christmasTouch: Loader {
    parent: root
    anchors.fill: parent
    z: 21
    enabled: false
    active: Christmas.buttons && root.visible
    sourceComponent: ChristmasTouch {
        cornerRadius: root.effectiveRadius
        hovered: root.isHoveredOrHighlighted && root.enabled
        cracker: true
    }
}
Connections {
    target: root
    function onTriggered() { if (root.christmasTouch.item) root.christmasTouch.item.press(root.width / 2, root.height / 2); }
}
''')


def patch_guide_lights(text):
    return insert(text, '        scale: 0.95 + (0.05 * introBase)\n', 'settings lights', """
Loader {
    x: Scaler.s(18); y: 0
    width: Math.max(0, parent.width - Scaler.s(36)); height: Scaler.s(32)
    z: 100; enabled: false
    active: Christmas.settings && root.visible
    sourceComponent: ChristmasGarland { unit: Scaler.s(1.2); seed: 67 }
}
""")


def patch_dashboard_lights(text):
    return insert(text, '        id: panel\n', 'clock panel lights', """
Loader {
    parent: content
    x: dashboardWindow.cornerRadius; y: 0
    width: Math.max(0, content.width - 2 * dashboardWindow.cornerRadius); height: Scaler.s(32)
    z: 23; enabled: false
    active: Christmas.calendar && dashboardWindow.visible && panel.width > 0 && panel.height > 0
    sourceComponent: ChristmasGarland { unit: Scaler.s(1.2); seed: 61 }
}
""")


def patch_calendar_wrapper(text):
    # Frost, the toy train and the sleigh over the clock panel and the calendar it morphs into.
    return insert(text, '    id: root\n', 'calendar garland', '''
Loader {
    anchors.fill: parent; z: 19; enabled: false
    active: Christmas.calendar && Christmas.freezing && root.visible
    sourceComponent: ChristmasFreeze { cornerRadius: root.panelRadius }
}
Loader {
    // along the bottom of the day stream under the clock; gone when there is no strip, or under the agenda
    x: frame.x + root.panelRadius; width: frame.width - 2 * root.panelRadius
    y: frame.y + frame.height - height; height: Scaler.s(52)
    z: 21; opacity: root.nativeOpacity; visible: opacity > 0.001
    active: Christmas.calendar && root.visible && root.addonHeight > Scaler.s(60)
    sourceComponent: ChristmasTrain {
        timelineStart: Scaler.s(22) - root.panelRadius      // the stream's margins
        timelineWidth: frame.width - Scaler.s(44)
    }
}
Loader {
    // over the full calendar, once the clock panel has morphed into it
    anchors.fill: parent; z: 22; enabled: false
    active: Christmas.calendar && root.visible && root.nativeOpacity < 0.05
    sourceComponent: ChristmasSleigh { clip: true }
}
''')


# The native clock panel's own decorations are optional, like the calendar addon's: a panel that changed shape keeps
# the garland of the wrapper and skips what no longer has its anchor.
CALENDAR_HOOKS = [
    ('                        SunArc {\n', 'clock arch', '''
Loader {
    id: christmasArch; anchors.fill: parent
    active: Christmas.calendar && window.visible
    sourceComponent: ChristmasClock { arc: christmasArch.parent }
}
'''),
    ('                id: calendarRect\n', 'month card', '''
Loader {
    anchors.fill: parent; z: 3; enabled: false
    active: Christmas.calendar && window.visible
    sourceComponent: Item {
        ChristmasGarland { anchors.fill: parent; cornerRadius: calendarRect.radius; seed: 11 }
        ChristmasHolly { width: window.s(40); height: width; x: parent.width - width * 0.65; y: -height * 0.35 }
    }
}
'''),
    ('                                buttonText: dayNum\n', 'month days', '''
Loader {
    anchors.fill: parent; enabled: false
    active: Christmas.calendar && isCurrentMonth && (Number(dayNum) === 24 || Number(dayNum) === 25)
        && new Date(window.currentTime.getFullYear(), window.currentTime.getMonth() + window.monthOffset, 1).getMonth() === 11
    sourceComponent: Item {
        Text {
            x: parent.width - width * 0.8; y: -height * 0.3
            text: "★"; color: Christmas.gold
            style: Text.Outline; styleColor: Christmas.deepRed
            font.pixelSize: window.s(11)
        }
    }
}
'''),
]


def patch_native_calendar(text):
    text = remove_blocks(text)
    for anchor, name, block in CALENDAR_HOOKS:
        if text.count(anchor) == 1:
            text = insert(text, anchor, name, block)
    return text


def patch_network(text):
    # Optional, like the native clock panel: a network panel without the split hub and card layers is left alone.
    anchor = '                id: cardLayer\n'
    text = remove_blocks(text).replace(BEAMS_OFF, '')
    if text.count(anchor) != 1:
        return text
    # The strings of lights take the place of the beams the shell draws from the hub to its cards.
    text = re.sub(r'(lightningStrikeProg > 0\.01\) \? 1\.0 : 0\.0\n[ \t]*visible: [^\n]*opacity > 0\.01)(?=\n)',
                  lambda match: match.group(1) + BEAMS_OFF, text)
    return insert(text, anchor, 'network garlands', '''
Loader {
    parent: cardLayer.parent; anchors.fill: parent; enabled: false
    active: Christmas.network && popupWindowRoot.visible && popupWindowRoot.currentPower
    sourceComponent: ChristmasNetwork {
        cores: coreLayer.repeater; nodes: cardLayer.repeater
        connected: popupWindowRoot.currentConn
    }
}
''')


def _optional(text, anchor, name, block):
    text = re.sub(r'^[ \t]*// BEGIN ' + MARK + ' ' + name + r'\n.*?^[ \t]*// END ' + MARK + ' ' + name + r'\n', '', text, flags=re.S | re.M)
    return insert(text, anchor, name, block) if text.count(anchor) == 1 else text


def _capsule(text, anchor, radius='radius'):
    # The power actions are hold buttons of their own, filling from the bottom.
    # The system panel capsule is a Rectangle; the user widget one is a FillButton.
    text = _optional(text, anchor, 'capsule hold', '''
property Item christmasHold: Loader {
    parent: actionCapsule
    anchors.fill: parent
    z: 8
    enabled: false
    active: Christmas.buttons && actionCapsule.visible && (actionCapsule.fillLevel > 0.001 || actionCapsule.triggered)
    sourceComponent: ChristmasHold {
        charge: actionCapsule.fillLevel
        done: actionCapsule.triggered
        upward: true
        confetti: true
        cornerRadius: actionCapsule.radius
    }
}
''')
    return text.replace('cornerRadius: actionCapsule.radius\n', 'cornerRadius: actionCapsule.' + radius + '\n') if radius != 'radius' else text


def patch_power_actions(text):
    return _capsule(text, '            id: actionCapsule\n')


def patch_user_face(text):
    return _capsule(text, '                        id: actionCapsule\n', 'effectiveRadius')


def patch_system_panel(text):
    return _optional(text, '                    id: batteryBox\n', 'hearth', '''
Loader {
    anchors.fill: parent; z: 1; enabled: false
    active: Christmas.system && root.visible
    sourceComponent: ChristmasHearth {
        profile: root.powerProfile
        charging: root.isCharging
        cornerRadius: batteryBox.radius
    }
}
''')


def patch_theme_tab(text):
    # The shell's decorations switch lives on the Christmas banner, with its scenery.
    if THEME_ROW_MOVED in text or text.count(THEME_ROW) != 1:
        return text
    return text.replace(THEME_ROW, THEME_ROW_MOVED, 1)


def patch_theme_state(text):
    # The theme grid lists the shell's Christmas preset, so it can be picked (again) like any other theme.
    return _optional(text, '                        themeTabRoot.userPresets = usr;\n', 'theme card', '''
if (Christmas.preset && !themeTabRoot.systemPresets.some(p => p.name === "Christmas")) {
    let cards = themeTabRoot.systemPresets.slice();
    const first = cards.findIndex(p => p.isMatugen !== true);
    cards.splice(first < 0 ? cards.length : first, 0, {
        name: "Christmas", colors: Christmas.preset.settings.theme.colors,
        previewArtwork: Christmas.themeArtwork
    });
    themeTabRoot.systemPresets = cards;
}
''')


def patch_presets_tab(text):
    settings_anchor = '        let finalSettings = CommunityPresets.withLocalMachineSettings(CommunityPresets.withInstalledDockApps(settings));\n'
    text = insert(text, settings_anchor, 'preset visual defaults', '''
// These are opt-in presentation features; apply only the values carried by this preset.
const presetSettings = preset.settings || {};
for (const key of ["addonsV2Christmas", "addonsV2Halloween", "addonsV2ColorMode"]) {
    if (!Object.prototype.hasOwnProperty.call(presetSettings, key))
        finalSettings[key] = key === "addonsV2ColorMode" ? "matugen" : false;
}
''')
    # Applying the shell's built-in Christmas preset switches the banner on with it.
    # Newer upstream builds queue preset writes. Queue the banner last so the
    # settings stage cannot override it, including when settings are unchanged.
    staged = re.findall(r'(?m)^[ \t]*CommunityPresets\.runStaged\(stages\);\n', text)
    if len(staged) == 1:
        return insert(text, staged[0], 'preset banner', """
if (preset.isSystem && preset.name === "Christmas") stages.push(function() {
    Christmas.presetApplied();
});
""", before=True)
    if staged:
        raise ValueError('Christmas anchor changed: preset banner (runStaged)')
    # Releases move the helpers wrapping `settings` around, so only the call itself identifies the line.
    lines = re.findall(r'(?m)^[ \t]*Config\.replaceSettings\([^\n]*\bsettings\b[^\n]*\);\n', text)
    if len(lines) != 1:
        raise ValueError('Christmas anchor changed: preset banner (Config.replaceSettings)')
    anchor = lines[0]
    return insert(text, anchor, 'preset banner', '''
if (preset.isSystem && preset.name === "Christmas") Christmas.presetApplied();
''')


def patch_christmas_update(text):
    # Same preset, offered by the what's-new popup.
    return _optional(text, '        Config.replaceSettings(root.mergeSettings(Config.rawSettings || {}, root.preset.settings));\n', 'update banner', '''
Christmas.presetApplied();
''')


def remove(text):
    for old, new in SWAPS:
        text = text.replace(new, old)
    text = remove_blocks(text).replace(THEME_ROW_MOVED, THEME_ROW).replace(BEAMS_OFF, '')
    return re.sub(r'^(?:singleton )?\w+ 1\.0 christmas/\w+\.qml\n', '', text, flags=re.M)


def resources(payload, qs):
    # Qt caches GPU programs by URL across hot reloads: each shader package is installed under its content hash and
    # every QML file using one is rewritten to it. A package that does not match its source stops the install.
    shaders = payload/'shaders'
    manifest = json.loads((shaders/'manifest.json').read_text())
    names = {}
    for source in sorted(shaders.glob('*.frag')):
        package = shaders/(source.name + '.qsb')
        record = {'source_sha256': hashlib.sha256(source.read_bytes()).hexdigest(), 'package_sha256': hashlib.sha256(package.read_bytes()).hexdigest()}
        if manifest.get(source.stem) != record:
            raise ValueError(f'Christmas shader {source.stem} source/package mismatch; run python3 scripts/christmas/shaders.py')
        names[package.name] = f"{source.stem}.{record['package_sha256'][:12]}.frag.qsb"
    out = []
    for source in sorted(payload.rglob('*')):
        if not source.is_file():
            continue
        path, blob = qs/'christmas'/source.relative_to(payload), source.read_bytes()
        if source.parent == shaders and source.name in names:
            path = path.with_name(names[source.name])
        elif source.suffix == '.qml':
            for plain, hashed in names.items():
                blob = blob.replace(f'shaders/{plain}'.encode(), f'shaders/{hashed}'.encode())
        out.append((path, blob))
    return out


def stale_shaders(qs, everything=False):
    # Superseded hashed packages (all of them when Christmas is removed), deleted once the new ones are in place.
    shaders = qs/'christmas/shaders'
    keep = set() if everything else {path.name for path, _ in resources(Path(__file__).resolve().parent/'payload/christmas', qs) if path.parent == shaders}
    stale = sorted(p for p in shaders.glob('*.frag.qsb') if p.name not in keep) if shaders.is_dir() else []
    return stale + [path for path in (qs/'christmas'/f'{name}.qml' for name in RETIRED) if path.is_file()]


def transformations(qs):
    result = {qs/'qmldir': patch_qmldir, qs/'Shell.qml': patch_shell, qs/'Main.qml': patch_main,
              qs/'launcher/Launcher.qml': patch_launcher,
              qs/'reusables/guide/SettingsRow.qml': patch_settings_row,
              qs/'reusables/behavior/Draggable.qml': patch_draggable,
              qs/'reusables/buttons/IconButton.qml': patch_icon_button,
              qs/'reusables/buttons/ClickButton.qml': patch_click_button,
              qs/'reusables/buttons/FillButton.qml': patch_fill_button,
              qs/'network/NetworkPopup.qml': patch_network,
              qs/'syspanel/SystemPanel.qml': patch_system_panel,
              qs/'syspanel/SystemPanelPowerActions.qml': patch_power_actions,
              qs/'widgets/faces/user/UserFace.qml': patch_user_face,
              qs/'guide/general/GeneralPresetsTab.qml': patch_presets_tab}
    optional = {qs/'whatsnew/ChristmasUpdate.qml': patch_christmas_update, qs/'guide/theme/ThemeTab.qml': patch_theme_tab, qs/'guide/theme/ThemeTabState.qml': patch_theme_state}
    # Retired effects: the bar, widget and notification hooks of an earlier install are taken out.
    optional.update({qs/name: remove_blocks for name in ('bar/BarModule.qml', 'bar/TopBar.qml', 'bar/SideBar.qml',
                                                          'widgets/Widget.qml', 'notifications/Notification.qml')})
    for name, strand in (('syspanel/SystemPanel', _panel_strand('garlandLeftInset', 'garlandRightInset', 5)),
                         ('network/Network', _panel_strand('garlandInset', 'garlandInset', 9)),
                         ('volume/Volume', _panel_strand('garlandInset', 'garlandInset', 13)),
                         ('wallpaper/WallpaperBar', _panel_strand('garlandInset', 'garlandInset', 17)),
                         ('clipboard/Clipboard', _panel_strand('garlandLeftInset', 'garlandRightInset', 19)),
                         ('media/Music', patch_music_decor),
                         ('launcher/Launcher', _panel_strand('garlandLeftInset', 'garlandRightInset', 29)),
                         ('calendar/Calendar', patch_clock_strand), ('quickactions/Floating', patch_floating_strand)):
        optional[qs/f'{name}ChristmasOver.qml'] = strand
    optional.update({qs/'media/MusicPopup.qml': patch_music_panel_lights,
                     qs/'guide/GuidePopup.qml': patch_guide_lights,
                     qs/'calendar/Dashboard.qml': patch_dashboard_lights,
                     qs/'widgets/faces/christmas/WidgetGarland.qml': patch_widget_garland,
                     qs/'lock/redactor/elements/LockNotificationsChristmasDecor.qml': patch_lock_notifications,
                     qs/'notifications/styles/ChristmasOver.qml': patch_notification_strand,
                     qs/'bar/faces/tray/TrayFace.qml': patch_tray_strand,
                     qs/'bar/faces/media/MediaChristmasDecor.qml': patch_media_strand,
                     qs/'bar/faces/christmas/FestivePillDecor.qml': patch_pill_strand,
                     qs/'bar/faces/timedate/ChristmasFace.qml': patch_time_strand,
                     qs/'bar/faces/sysmon/SysMonFace.qml': _bar_face_strand(61)})
    result.update({path: transform for path, transform in optional.items() if path.is_file()})
    return result
