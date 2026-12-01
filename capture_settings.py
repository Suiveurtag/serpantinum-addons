import re


def replace_once(text, anchor, replacement):
    if text.count(anchor) != 1:
        raise ValueError(f"Capture settings anchor changed: {anchor.splitlines()[0]}")
    return text.replace(anchor, replacement, 1)


def patch_overlay(text):
    marker = '            // serpantinum-addons-v2 capture settings'
    if marker in text:
        old_fps = 'const fps = ["30", "60"].includes(captureSettings.fps) ? captureSettings.fps : "default";'
        new_fps = 'const fps = ["15", "30", "60"].includes(captureSettings.fps) ? captureSettings.fps : "default";'
        if old_fps in text:
            text = replace_once(text, old_fps, new_fps)
        elif text.count(new_fps) != 1:
            raise ValueError("Capture settings fps anchor changed")
        return patch_shutter_morph(text)

    escape = '    function handleEscape() {\n'
    if escape in text:
        text = replace_once(text, escape, escape + """        if (captureSettings.opened) {
            captureSettings.opened = false;
            return true;
        }
""")
    elif '    Shortcut {\n        sequence: "Escape"\n' in text:
        escape_block = '    Shortcut {\n        sequence: "Escape"\n        onActivated: {\n            if (root.isColorPickerMode) {'
        replacement = '    Shortcut {\n        sequence: "Escape"\n        enabled: root.isActive\n        onActivated: {\n            if (captureSettings.opened) {\n                captureSettings.opened = false;\n                return;\n            }\n            if (root.isColorPickerMode) {'
        text = replace_once(text, escape_block, replacement)
    else:
        text = replace_once(text, 'onActivated: root.deactivate() }',
                            'onActivated: captureSettings.opened ? (captureSettings.opened = false) : root.deactivate() }')
    text = replace_once(text, '    function deactivate() {\n',
                        '    function deactivate() {\n        captureSettings.opened = false;\n')
    text = re.sub(r'(?m)^    Shortcut \{(?! sequence: "Escape")', '    Shortcut { enabled: !captureSettings.opened;', text)
    text = replace_once(text, '                        onClicked: root.executeCapture(false, root.isVideoMode)',
                        '''                        acceptedButtons: Qt.LeftButton | Qt.RightButton
                        onClicked: mouse => {
                            if (mouse.button === Qt.RightButton) {
                                micDropdown.showMenu = false;
                                backendDropdown.showMenu = false;
                                captureSettings.opened = true;
                            } else {
                                root.executeCapture(false, root.isVideoMode);
                            }
                        }''')
    anchor = '        Repeater {\n            model: qrModel\n            delegate: Rectangle {\n                id: qrPopupItem'
    text = replace_once(text, anchor, '''        AddonCaptureSettings {
            // serpantinum-addons-v2 capture settings
            id: captureSettings
            anchors.fill: parent
            z: 40
            anchorToolbar: toolbar
            unit: root.s(100) / 100
            recording: root.isVideoMode
        }

''' + anchor)
    anchor = '        if (openEditor) cmd += " --edit";'
    text = replace_once(text, anchor, '''        // Config writes asynchronously, so pass the current selection for this capture.
        const photo = ["compact", "jpeg"].includes(captureSettings.photo) ? captureSettings.photo : "default";
        const video = ["compact", "ultra", "lossless"].includes(captureSettings.video) ? captureSettings.video : "default";
        const fps = ["15", "30", "60"].includes(captureSettings.fps) ? captureSettings.fps : "default";
        cmd = `ADDONS_CAPTURE_PHOTO=${photo} ADDONS_CAPTURE_VIDEO=${video} ADDONS_CAPTURE_FPS=${fps} ${cmd}`;
''' + anchor)
    return patch_shutter_morph(text)


def patch_shutter_morph(text):
    if 'anchorShutter: captureShutter' in text:
        return text

    anchor = '                        width: actionArea.pressed ? s(32)'
    text = replace_once(text, anchor, '''                        id: captureShutter
                        opacity: captureSettings.morphing ? 0 : 1
''' + anchor)
    anchor = '            anchorToolbar: toolbar\n'
    return replace_once(text, anchor, anchor + '''            anchorShutter: captureShutter
            active: root.isActive
''')


def patch_script(text):
    marker = '# serpantinum-addons-v2 capture settings'
    if marker in text:
        for old, new in (
            ('                30|60) WF_ARGS+=(-r "$CAPTURE_FPS") ;;',
             '                15|30|60) WF_ARGS+=(-r "$CAPTURE_FPS") ;;'),
            ('                30|60) ;;', '                15|30|60) ;;'),
        ):
            if old in text:
                text = replace_once(text, old, new)
            elif text.count(new) != 1:
                raise ValueError(f"Capture settings fps anchor changed: {old.strip()}")
        return text

    # Resolve the backend before its dependency and audio checks.
    audio = '''if [ "$VIDEO_BACKEND" = "wf-recorder" ]; then
    is_zero_volume "$DESK_VOL" && DESK_MUTE="true"
    is_zero_volume "$MIC_VOL" && MIC_MUTE="true"
fi
'''
    text = replace_once(text, audio, '')
    anchor = 'source "$SCRIPT_DIR/config.sh"\n'
    text = replace_once(text, anchor, anchor + '''
# serpantinum-addons-v2 capture settings
CAPTURE_PHOTO="${ADDONS_CAPTURE_PHOTO:-$(get_setting addonsV2CapturePhoto default)}"
CAPTURE_VIDEO="${ADDONS_CAPTURE_VIDEO:-$(get_setting addonsV2CaptureVideo default)}"
CAPTURE_FPS="${ADDONS_CAPTURE_FPS:-$(get_setting addonsV2CaptureFps default)}"
if [ "$RECORD_MODE" = true ] && [ "$CAPTURE_VIDEO" = lossless ]; then
    VIDEO_BACKEND="wf-recorder"
fi
''' + audio)
    anchor = 'VID_FILENAME="$RECORD_DIR/Recording_$time.mp4"\n'
    text = replace_once(text, anchor, anchor + '''if [ "$CAPTURE_VIDEO" = lossless ]; then
    VID_FILENAME="$RECORD_DIR/Recording_$time.mkv"
fi
''')
    anchor = '            WF_ARGS=(-f "$VID_FILENAME")\n'
    text = replace_once(text, anchor, anchor + '''            case "$CAPTURE_VIDEO" in
                compact) WF_ARGS+=(-c libx264 -p crf=28) ;;
                ultra) WF_ARGS+=(-c libx264 -p crf=14) ;;
                lossless) WF_ARGS+=(-c ffv1 -x bgr0 -C flac) ;;
            esac
            case "$CAPTURE_FPS" in
                15|30|60) WF_ARGS+=(-r "$CAPTURE_FPS") ;;
            esac
''')
    anchor = '            GSR_ARGS=(-w "${TARGET_MON:-screen}" -c "mp4" -f "60" -ac "aac")\n'
    text = replace_once(text, anchor, '''            case "$CAPTURE_FPS" in
                15|30|60) ;;
                *) CAPTURE_FPS=60 ;;
            esac
            GSR_ARGS=(-w "${TARGET_MON:-screen}" -c "mp4" -f "$CAPTURE_FPS" -ac "aac")
            case "$CAPTURE_VIDEO" in
                compact) GSR_ARGS+=(-q medium) ;;
                ultra) GSR_ARGS+=(-q ultra) ;;
            esac
''')
    anchor = '    if [ -s "$FILENAME" ]; then\n        wl-copy --type image/png < "$FILENAME"'
    text = replace_once(text, anchor, '''    IMAGE_MIME=image/png
    if [ -s "$FILENAME" ]; then
        case "$CAPTURE_PHOTO" in
            compact)
                # Re-encode to a temporary file so a failure preserves the original.
                COMPACT_FILE="$SAVE_DIR/.capture_$$.png"
                if python3 -c 'from PIL import Image; import sys; Image.open(sys.argv[1]).save(sys.argv[2], compress_level=9)' "$FILENAME" "$COMPACT_FILE" &&
                    [ "$(stat -c %s -- "$COMPACT_FILE")" -lt "$(stat -c %s -- "$FILENAME")" ]; then
                    mv -f -- "$COMPACT_FILE" "$FILENAME"
                fi
                rm -f -- "$COMPACT_FILE"
                ;;
            jpeg)
                JPEG_FILE="${FILENAME%.png}.jpg"
                if python3 -c 'from PIL import Image; import sys; Image.open(sys.argv[1]).convert("RGB").save(sys.argv[2], quality=90)' "$FILENAME" "$JPEG_FILE"; then
                    rm -f -- "$FILENAME"
                    FILENAME="$JPEG_FILE"
                    IMAGE_MIME=image/jpeg
                else
                    rm -f -- "$JPEG_FILE"
                fi
                ;;
        esac
    fi
    if [ -s "$FILENAME" ]; then
        wl-copy --type "$IMAGE_MIME" < "$FILENAME"''')
    return replace_once(text, '"file=Screenshot_$time.png"', '"file=$(basename "$FILENAME")"')
