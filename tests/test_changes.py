import hashlib
import importlib.util
import json
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


control = load('control', ROOT/'scripts/control.py')
installer = load('installer', ROOT/'install.py')


class ChangeTests(unittest.TestCase):
    def test_widget_loader_keeps_visual_delegates_in_repeater(self):
        source = '''        PanelWindow {
        Repeater {
            id: widgetRepeater
            model: widgetsModel
            onItemAdded: hostWindow.queueSync()
            onItemRemoved: hostWindow.queueSync()
            function sync(i) { return widgetRepeater.itemAt(i); }
            delegate: Widget {
                z: index
            }
        }
'''

        patched = installer.patch_widget_loader_layering(source)

        self.assertIn('        Repeater {\n            id: widgetRepeater\n', patched)
        self.assertNotIn('Instantiator', patched)
        self.assertNotIn('onObjectAdded', patched)
        self.assertNotIn('objectAt(', patched)
        self.assertIn('delegate: Widget {\n                z: index', patched)
        self.assertEqual(patched, installer.patch_widget_loader_layering(patched))

        legacy = (source.replace('        Repeater {', '        Instantiator {')
                        .replace('onItemAdded', 'onObjectAdded')
                        .replace('onItemRemoved', 'onObjectRemoved')
                        .replace('itemAt', 'objectAt'))
        migrated = installer.patch_widget_loader_layering(legacy)
        self.assertIn('        Repeater {\n            id: widgetRepeater\n', migrated)
        self.assertIn('widgetRepeater.itemAt(i)', migrated)

    def test_settings_drag_patch_migrates_legacy_wrapper_and_permissions(self):
        handler = '''        DragHandler {
            id: windowDragHandler
            target: null
            acceptedButtons: Qt.LeftButton
            grabPermissions: PointerHandler.CanTakeOverFromHandlersOfSameType | PointerHandler.ApprovesTakeOverByAnything
            enabled: masterWindow.isCurrentDraggable
        }'''
        legacy = '''    Item {
        id: animContainer
        width: 1200
        height: 750

        // BEGIN serpantinum-addons-v2 drag area
        Item {
            width: masterWindow.currentActive === "guide" ? Scaler.s(260) : parent.width
            height: masterWindow.currentActive === "guide" ? Scaler.s(60) : parent.height
%s
        }
        // END serpantinum-addons-v2 drag area

        Item { id: contentStage }
    }
''' % handler

        patched = installer.patch_main(legacy)

        self.assertNotIn('serpantinum-addons-v2 drag area', patched)
        self.assertNotIn('Scaler.s(260)', patched)
        self.assertNotIn('grabPermissions:', patched)
        self.assertIn('''        DragHandler {
            id: windowDragHandler''', patched)
        self.assertEqual(patched, installer.patch_main(patched))

    def test_color_picker_hooks_are_idempotent(self):
        for file, patch in [('Shell.qml', installer.patch_shell), ('quickactions/Floating.qml', installer.patch_floating)]:
            original = (installer.QS/file).read_text()
            result = patch(original)
            self.assertEqual(result, patch(result))
        keys = 'hl.bind("SUPER + SHIFT + S", hl.dsp.exec_cmd("serpantinum screenshot"), { locked = true })\n'
        patched = installer.patch_keybinds(keys)
        self.assertEqual(patched, installer.patch_keybinds(patched))
        self.assertIn('addonColorPicker toggle', patched)
        for variant in ('hl.bind("SUPER + SHIFT + S", hl.dsp.exec_cmd("grim -g x"))\n', 'hl.bind("SUPER + SHIFT + Q", hl.dsp.exec_cmd("x"))\n',
                        keys + keys, keys.rstrip('\n'),
                        'hl.bind("SUPER + SHIFT + S", hl.dsp.exec_cmd("grim")\n  , { locked = true })\n',
                        '--[[\n' + keys + ']]\n', 'if x then\n  ' + keys + 'end\n'):
            result = installer.patch_keybinds(variant)
            self.assertEqual(result.count('SUPER + SHIFT + C'), 1)
            self.assertEqual(result, installer.patch_keybinds(result))
            self.assertIn('window switching', installer.patch_window_keybinds(result))
            self.assertTrue(result.endswith('\n'))
        inline = installer.patch_keybinds(keys + 'x = 1\n')
        self.assertLess(inline.index('SHIFT + S'), inline.index('SHIFT + C'))
        self.assertLess(inline.index('SHIFT + C'), inline.index('x = 1'))
        for bad in ('--[[\n' + keys + ']]\n', 'hl.bind("SUPER + SHIFT + S", hl.dsp.exec_cmd("grim")\n  , {})\n'):
            r = installer.patch_keybinds(bad)
            self.assertGreater(r.index('SHIFT + C'), r.rindex('\n', 0, r.index('-- BEGIN')) - 1)
            self.assertTrue(r.index('-- BEGIN') > bad.rstrip('\n').__len__() - 1)

    def test_window_switching_labels_migrate_to_english(self):
        old = '''-- BEGIN serpantinum-addons-v2 window switching
-- Super+Tab : écran suivant + souris au centre de cet écran
hl.bind("SUPER + Tab", hl.dsp.exec_cmd("/old/hypr/scripts/mouse-next-monitor-center.sh"))
-- Alt+Tab : fenêtre suivante dans l'écran et le workspace courants, mise au premier plan
hl.bind("ALT + Tab", hl.dsp.exec_cmd("hyprctl ..."))
-- END serpantinum-addons-v2 window switching
'''
        patched = installer.patch_window_keybinds(old)
        self.assertIn('-- Super+Tab: next screen + move pointer to the screen centre', patched)
        self.assertIn('-- Alt+Tab: next window on the current screen and workspace, bring it to the front', patched)
        self.assertNotIn('écran suivant', patched)
        self.assertNotIn('fenêtre suivante', patched)
        self.assertEqual(patched, installer.patch_window_keybinds(patched))

    def test_guide_idempotence_and_about_order(self):
        text = (installer.QS/'guide/GuidePopup.qml').read_text()
        patched = installer.patch_guide(text)
        self.assertEqual(patched, installer.patch_guide(patched))
        model = patched[patched.index('property var tabsModel:'):patched.index('    StackView.onStatusChanged:')]
        self.assertLess(model.index('id: "Keybinds"'), model.index('id: "About"'))
        self.assertIn('id: "Addons"', model)
        if '                                Rectangle {\n                                    id: tabAbout' in patched:
            self.assertEqual(patched.count('id: tabAddonMonitors\n'), 1)
            self.assertIn('tabAddonAddons, tabAddonMonitors, tabAddonKeybinds, tabAbout', patched)

    def test_addons_options_and_weather_patch_preserve_each_other(self):
        general = (ROOT/'payload/AddonsTab.qml').read_text()
        banners = (ROOT/'payload/AddonsBannersTab.qml').read_text()
        mouse = (ROOT/'payload/AddonsMouseTab.qml').read_text()
        for option in ('addonsV2ObfuscateWeatherCity',):
            with self.subTest(option=option):
                self.assertIn(option, general)
        self.assertNotIn('addons_mullvad_dns', general)
        self.assertNotIn('DnsControl', general)
        for option in ('HalloweenCard', 'CapriSettings', 'ClawdSettings'):
            with self.subTest(option=option):
                self.assertIn(option, banners)
        for option in ('addons_mouse_spotlight', 'addons_mouse_acceleration', 'addons_trackpad_speed',
                       'addons_trackpad_typing', 'addons_trackpad_clicks_typing'):
            with self.subTest(option=option):
                self.assertIn(option, mouse)
        self.assertNotIn('addons_legacy_clock', general)
        self.assertNotIn('addonsV2LegacyClock', general)
        self.assertIn('SettingsGroup {', mouse)
        self.assertIn('spacing: rootObj.s(8)', mouse)
        self.assertIn('Layout.bottomMargin: item ? root.rootObj.s(6) : 0', banners)
        self.assertIn('asynchronous: root.visible', banners)
        self.assertIn('opacity: root.noTrackpadDetected ? 0.38 : 1.0', mouse)
        self.assertEqual(mouse.count('settingId: "addons_trackpad_'), 3)

        weather_path = installer.QS/'widgets/faces/weather/WeatherFaceFull.qml'
        weather = installer.patch_weather_face(weather_path.read_text())
        self.assertIn('reshuffleCity()', weather)
        self.assertIn('interval: 90', weather)
        self.assertEqual(weather, installer.patch_weather_face(weather))

    def test_palette_overrides_sample_chosen_point(self):
        from PIL import Image
        colors = load('colors', ROOT/'scripts/colors.py')
        with tempfile.TemporaryDirectory() as directory:
            image = Path(directory)/'wall.png'
            wall = Image.new('RGB', (200, 100), (20, 60, 220))
            wall.paste((230, 20, 20), (100, 0, 200, 100))
            wall.save(image)
            auto, points = colors.palette(image, 'vibrant')
            self.assertEqual(auto['blue'], '#143cdc')
            self.assertFalse(points['blue']['manual'])
            moved, points = colors.palette(image, 'vibrant', {'blue': [0.9, 0.5]})
            self.assertEqual(moved['blue'], '#e61414')
            self.assertEqual((points['blue']['x'], points['blue']['manual']), (0.9, True))
            state = Path(directory)
            (state/colors.OVERRIDES).write_text(json.dumps({str(image): {'blue': [0.9, 0.5], 'bogus': [0, 0]}, 'other': {}}))
            self.assertEqual(colors.read_overrides(state, str(image)), {'blue': [0.9, 0.5]})
            (state/colors.OVERRIDES).write_text('{broken')
            self.assertEqual(colors.read_overrides(state, str(image)), {})

    def test_palette_editor_hook_is_idempotent(self):
        text = installer.patch_theme_view((installer.QS/'guide/theme/ThemeTab.qml').read_text())
        self.assertEqual(text, installer.patch_theme_view(text))
        self.assertEqual(text.count('AddonTerminal { tab: themeTabRoot }'), 1)
        self.assertEqual(text.count('AddonPaletteEditor { tab: themeTabRoot }'), 1)

    def test_palette_editor_supports_both_theme_layouts(self):
        for indent in ('        ', '            '):
            with self.subTest(indent=indent):
                original = f'GuideScrollView {{\n{indent}ThemeAppearanceSection {{ id: appearanceSection; tab: themeTabRoot }}\n}}\n'
                patched = installer.patch_theme_view(original)
                self.assertIn(f'{indent}AddonPaletteEditor {{ tab: themeTabRoot }}', patched)
                self.assertEqual(patched, installer.patch_theme_view(patched))

    def test_retired_desktop_glass_is_stripped(self):
        clean = 'Item {\n                    Rectangle {}\n}\n'
        block = ('                    // BEGIN serpantinum-addons-v2 desktop glass\n'
                 '                    Loader {}\n'
                 '                    // END serpantinum-addons-v2 desktop glass\n\n')
        old = clean.replace('                    Rectangle', block + '                    Rectangle')
        self.assertEqual(installer.remove_desktop_glass(old), clean)
        self.assertEqual(installer.remove_desktop_glass(clean), clean)

    def test_theme_uses_original_tile_delegate(self):
        theme = installer.QS/'guide/theme/ThemeTabState.qml'
        text = (theme if theme.exists() else installer.QS/'guide/theme/ThemeTab.qml').read_text()
        text = installer.patch_theme(text)
        self.assertEqual(text, installer.patch_theme(text))
        self.assertNotIn('options: ["Matugen", "Vibrant", "Vivid"]', text)
        self.assertIn('{name: "Vibrant", isMatugen: true', text)
        self.assertIn('systemPresets = sys.slice()', text)
        self.assertIn('addonPreviews[m.addonColorMode || "matugen"]', text)
        self.assertNotIn('return [themeTabRoot.prevMatugenBase', text)

    def test_matugen_dedupe_includes_color_mode(self):
        original = (installer.QS/'singletons/theme/Matugen.qml').read_text()
        patched = installer.patch_matugen(original)
        self.assertEqual(patched, installer.patch_matugen(patched))
        self.assertEqual(patched.count('Config.getSetting("addonsV2ColorMode", "matugen")'), 4)

    def test_settings_sidebar_resolves_addon_titles(self):
        # 2.6.0 names its entries tabDelegate/sub, 2.6.2 subRow.entry: any name gets the fallback.
        text = ''.join(f'    text: I18n.t("guide.tabs." + ({e}.key || {e}.id).toLowerCase(), {e}.name || {e}.id)\n'
                       for e in ('tabDelegate.modelData', 'subRow.entry'))
        patched = installer.patch_guide_sidebar(text)
        self.assertEqual(patched, installer.patch_guide_sidebar(patched))
        for entry in ('tabDelegate.modelData', 'subRow.entry'):
            self.assertIn(f'return label && label !== key ? label : ({entry}.name || {entry}.id);', patched)

    def test_remove_obsolete_inline_settings(self):
        for prefix in ('//', '--'):
            original = f'before\n{prefix} BEGIN serpantinum-addons-v2 inline settings\nold\n{prefix} END serpantinum-addons-v2 inline settings\nafter\n'
            cleaned = installer.remove_inline_settings(original, prefix)
            self.assertEqual(cleaned, 'before\nafter\n')
            self.assertEqual(cleaned, installer.remove_inline_settings(cleaned, prefix))

    def test_native_patches_do_not_change_on_reinstall(self):
        patches = {
            'guide/IdleTab.qml': installer.patch_idle_tab,
            'guide/theme/ThemeTabState.qml': installer.patch_theme,
            'widgets/faces/weather/WeatherFaceFull.qml': installer.patch_weather_face,
        }
        for path, patch in patches.items():
            with self.subTest(path=path):
                patched = patch((installer.QS/path).read_text())
                self.assertEqual(patched, patch(patched))

    def test_key_edits_preserve_action_flags_and_generated_bindings(self):
        old_config, old_state, old_run = control.CONFIG, control.STATE, control.run
        try:
            with tempfile.TemporaryDirectory() as directory:
                control.CONFIG = Path(directory)
                control.STATE = Path(directory)/'backups'
                control.run = lambda *args: 'ok' if args[-1] == 'configerrors' else ''
                path = control.CONFIG/'hypr/config/keybinds.lua'
                path.parent.mkdir(parents=True)
                original = 'local mainMod = "SUPER"\nhl.bind(mainMod .. " + T", hl.dsp.exec_cmd("kitty"), { locked = true })\nhl.bind("SUPER + Left", hl.dsp.focus({ direction = "left" }))\nfor i = 1, 10 do\n  hl.bind(mainMod .. " + " .. key, hl.dsp.exec_cmd("workspace " .. i))\nend\n'
                path.write_text(original)
                data = control.keybinds()
                self.assertEqual(len(data['rows']), 2)
                data['rows'][0]['key'] = 'SUPER + Y'
                data['rows'][0]['command'] = 'alacritty'
                control.save_keys(data)
                result = path.read_text()
                self.assertIn('hl.dsp.exec_cmd("alacritty"), { locked = true }', result)
                self.assertIn('hl.dsp.focus({ direction = "left" })', result)
                self.assertIn('hl.bind(mainMod .. " + " .. key,', result)
                with self.assertRaises(ValueError): control.save_keys(data)
        finally:
            control.CONFIG, control.STATE, control.run = old_config, old_state, old_run

    def test_restore_backup_puts_files_back(self):
        old_qs = installer.QS
        try:
            with tempfile.TemporaryDirectory() as directory:
                installer.QS = Path(directory)/'quickshell'
                installer.QS.mkdir()
                backup = Path(directory)/'backup'
                path = installer.QS/'file.qml'
                path.write_text('before')
                installer.save_backup(path, backup, None)
                path.write_text('after')
                installer.restore_backup(path, backup, None)
                self.assertEqual(path.read_text(), 'before')
                new = installer.QS/'new.qml'
                installer.save_backup(new, backup, None)
                new.write_text('created')
                installer.restore_backup(new, backup, None)
                self.assertFalse(new.exists())
        finally:
            installer.QS = old_qs

    def test_adding_a_layout_adds_the_missing_comma(self):
        old_config, old_state, old_run, old_layouts = control.CONFIG, control.STATE, control.run, control.keyboard_layouts
        try:
            with tempfile.TemporaryDirectory() as directory:
                control.CONFIG = Path(directory)
                control.STATE = Path(directory)/'backups'
                control.run = lambda *args: 'ok' if args[-1] == 'configerrors' else ''
                control.keyboard_layouts = lambda: {'selected': ['us', 'de'], 'layouts': [
                    {'code': 'us', 'name': 'English'}, {'code': 'de', 'name': 'German'}]}
                path = control.CONFIG/'hypr/config/settings.lua'
                path.parent.mkdir(parents=True)
                original = 'hl.config({\n    kb_layout = "us"\n})\n'
                path.write_text(original)
                revision = hashlib.sha256(original.encode()).hexdigest()
                control.save_keyboard_layout({'revision': revision, 'layouts': ['us', 'de']})
                updated = path.read_text()
                self.assertIn('kb_layout = "us,de",', updated)
                self.assertIn('kb_options = "grp:alt_shift_toggle",', updated)
        finally:
            control.CONFIG, control.STATE, control.run, control.keyboard_layouts = old_config, old_state, old_run, old_layouts


if __name__ == '__main__':
    unittest.main()
