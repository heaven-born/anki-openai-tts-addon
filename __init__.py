from aqt import gui_hooks
from aqt.editor import Editor
from aqt.utils import getText, tooltip
from anki.utils import isMac
import os
from aqt import mw
import urllib.request
import json
import tempfile
from aqt.sound import play


def add_tts_button(buttons: list, editor: Editor) -> None:
    """Add a TTS button to the editor's button bar."""
    # Debug to confirm hook is called
    print("TTS Audio Add-on: Adding TTS button to editor")

    # Add the button to the buttons list
    buttons.append(
        editor.addButton(
            icon=None,  # Fallback to label; add icon file if desired
            cmd="add_tts",
            func=lambda e=editor: insert_tts_audio(e),
            tip="Add TTS Audio from Current Field (Ctrl+Shift+T)",
            keys="Ctrl+Shift+T",
            label="🎙️ TTS"  # Emoji to ensure visibility
        )
    )
    print(f"TTS Audio Add-on: Button added, buttons list: {buttons}")


def insert_tts_audio(editor: Editor) -> None:
    """Generate TTS audio from selected text or current field text."""
    def on_text_received(text):
        text = text.strip()
        if not text:
            # Если выделенного текста нет, берём весь текст текущего поля
            text = editor.note.fields[editor.currentField].strip()
            if not text:
                tooltip("No text to generate audio.")
                return
        generate_tts(editor, text)

    # Выполняем JS для получения выделенного текста
    editor.web.evalWithCallback("window.getSelection().toString();", on_text_received)


def generate_tts(editor: Editor, text: str) -> None:
    """Generate TTS audio for given text and insert [sound:filename]."""
    config = mw.addonManager.getConfig(__name__)
    api_key = config.get("openai_api_key", "")
    if not api_key:
        tooltip("OpenAI API key not set in add-on config.")
        key, ok = getText("Enter OpenAI API Key:", default="")
        if ok and key:
            config["openai_api_key"] = key
            mw.addonManager.writeConfig(__name__, config)
            api_key = key
        else:
            tooltip("Cannot generate TTS without an API key.")
            return

    # OpenAI TTS API call
    url = "https://api.openai.com/v1/audio/speech"
    headers = {
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json"
    }
    data = json.dumps({
        "model": "gpt-4o-mini-tts",
        "input": text,
        "voice": "alloy"
    }).encode('utf-8')

    req = urllib.request.Request(url, data=data, headers=headers, method='POST')
    try:
        with urllib.request.urlopen(req) as response:
            if response.getcode() == 200:
                audio_data = response.read()
                with tempfile.NamedTemporaryFile(suffix=".mp3", delete=False) as temp_file:
                    temp_file.write(audio_data)
                    temp_path = temp_file.name

                filename = editor.mw.col.media.addFile(temp_path)
                os.unlink(temp_path)

                if filename:
                    tag = f"[sound:{filename}]"
                    editor.web.eval(f"focusField({editor.currentField});")
                    editor.web.eval(f"pasteHTML('{tag}');")
                    tooltip("TTS audio added successfully.")
                    play(filename)
                else:
                    tooltip("Failed to add audio to media.")
            else:
                tooltip(f"OpenAI API error: {response.read().decode()}")
    except Exception as e:
        tooltip(f"Error generating TTS: {str(e)}")


# Append the hook to add the TTS button
gui_hooks.editor_did_init_buttons.append(add_tts_button)


# Append the hook to add the TTS button
gui_hooks.editor_did_init_buttons.append(add_tts_button)
