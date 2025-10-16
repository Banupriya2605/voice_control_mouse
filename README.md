# Voice-Controlled Desktop Assistant (Windows Prototype)

A minimal Python prototype for controlling mouse, keyboard, and windows using voice commands. Designed for Windows 10/11 with offline speech-to-text via VOSK, and a fallback to SpeechRecognition if VOSK is unavailable.

## Features
- Offline STT with VOSK (requires model download).
- Fallback to SpeechRecognition + system microphone.
- Control mouse and keyboard via `pyautogui`.
- Window management via `pygetwindow` (fallback to `pywinauto`).
- Push-to-talk (Ctrl+Space) and optional hotword.
- Tkinter GUI with Start/Stop, enable toggle, confirmation for closing windows.
- Rotating log file `assistant.log` and in-GUI log console.

## Requirements
- Windows 10/11
- Python 3.10+

## Installation
```bash
python -m venv .venv
. .venv/Scripts/activate  # PowerShell: .venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

### VOSK Model (Offline STT)
1. Download a small English model, e.g. `vosk-model-small-en-us-0.15` from the official site: `https://alphacephei.com/vosk/models`
2. Unzip it somewhere on your disk (e.g., `C:\models\vosk-model-small-en-us-0.15`).
3. In the app GUI, paste this path into the "VOSK model path" field.

If you omit the model path or VOSK cannot be imported, the app falls back to SpeechRecognition using the system microphone (online Google recognizer by default). This requires network access. You can switch later by providing the model path and restarting listening.

## Running
```bash
python main.py
```
- Click "Start Listening".
- Optionally set a hotword (e.g., `computer`). Then say `computer click`, `computer move mouse to 400 300`, etc.
- Use push-to-talk by holding Ctrl and pressing Space (best-effort; hardware dependent). If push-to-talk isn't detected on your machine, disable it and rely on hotword or Start/Stop.
- Toggle "Enable actions" to allow or block execution (safe dry-run mode when disabled).
- Keep "Confirm closing windows" checked to prevent accidental closes.

## Supported Commands
Examples (case-insensitive):
- `move mouse to 400 300`
- `move mouse left by 100` / `move mouse down 50`
- `click` / `double click` / `right click`
- `scroll up 200` / `scroll down 100`
- `press ctrl c` / `press alt f4`
- `switch to chrome` / `focus window chrome`
- `minimize this window` / `maximize this window` / `close window` / `close firefox`
- `move this window left by 100` / `resize window to 800 by 600`

## Safety Notes
- The app can control your system. Keep "Enable actions" off until ready.
- Closing windows is blocked unless you enable confirmation.
- `pyautogui` has a failsafe: slam mouse to top-left to abort.

## Packaging (Optional)
Create a single-file executable with PyInstaller:
```bash
pyinstaller --onefile --noconsole main.py
```
You may need to include VOSK model path configuration externally; models are large and not bundled.

## Troubleshooting
- Microphone errors: ensure correct default input device in Windows Sound settings.
- VOSK not found: `pip install vosk sounddevice` and provide model path.
- SpeechRecognition fallback requires `pyaudio`. On Windows, install via wheels if needed. If `pip install pyaudio` fails, download from `https://www.lfd.uci.edu/~gohlke/pythonlibs/`.
- Window control may require running Python as Administrator for some apps.

## Development & Tests
- Parser unit tests with `pytest`:
```bash
pip install -r requirements.txt
pytest -q
```

## Project Structure
- `main.py` — Tkinter GUI and orchestration
- `speech_listener.py` — Microphone capture and transcription (VOSK + fallback)
- `command_parser.py` — Rule-based parsing to intents
- `executor.py` — Execute intents using `pyautogui` / window APIs
- `tests/test_parser.py` — Parser tests
- `requirements.txt` — Dependencies
