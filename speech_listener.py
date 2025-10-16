from __future__ import annotations
import json
import queue
import threading
from typing import Callable, Generator, Optional

# Try VOSK first
try:
    import sounddevice as sd  # type: ignore
    from vosk import Model, KaldiRecognizer  # type: ignore
    VOSK_AVAILABLE = True
except Exception:  # pragma: no cover - environment/mic dependent
    VOSK_AVAILABLE = False

# Fallback: SpeechRecognition
try:  # pragma: no cover - environment dependent
    import speech_recognition as sr  # type: ignore
    SR_AVAILABLE = True
except Exception:  # pragma: no cover
    SR_AVAILABLE = False

# Hotkey support for push-to-talk
try:  # pragma: no cover - OS/hardware dependent
    from pynput import keyboard  # type: ignore
    PYNPUT_AVAILABLE = True
except Exception:  # pragma: no cover
    PYNPUT_AVAILABLE = False


class SpeechListener:
    """Transcribes microphone audio to text lines.

    - Tries VOSK offline first (requires model path)
    - Fallback to SpeechRecognition with system microphone
    - Supports push-to-talk (Ctrl+Space) and a hotword toggle
    """

    def __init__(self, vosk_model_path: Optional[str] = None, hotword: Optional[str] = None):
        self.vosk_model_path = vosk_model_path
        self.hotword = hotword.lower() if hotword else None
        self.enabled = True
        self._ptt_pressed = False
        self._ctrl_down = False
        self._stop_event = threading.Event()
        self._keyboard_listener = None

    def start(self) -> None:
        self._stop_event.clear()
        if PYNPUT_AVAILABLE:
            self._keyboard_listener = keyboard.Listener(on_press=self._on_key_press, on_release=self._on_key_release)
            self._keyboard_listener.start()

    def stop(self) -> None:
        self._stop_event.set()
        if self._keyboard_listener:
            self._keyboard_listener.stop()
            self._keyboard_listener = None

    def _on_key_press(self, key):  # pragma: no cover - hardware dependent
        try:
            if key in (keyboard.Key.ctrl, getattr(keyboard.Key, 'ctrl_l', None), getattr(keyboard.Key, 'ctrl_r', None)):
                self._ctrl_down = True
            if key == keyboard.Key.space and self._ctrl_down:
                self._ptt_pressed = True
        except Exception:
            # Best-effort fallback: treat space as PTT
            try:
                if key == keyboard.Key.space:
                    self._ptt_pressed = True
            except Exception:
                pass

    def _on_key_release(self, key):  # pragma: no cover - hardware dependent
        try:
            if key in (keyboard.Key.ctrl, getattr(keyboard.Key, 'ctrl_l', None), getattr(keyboard.Key, 'ctrl_r', None)):
                self._ctrl_down = False
            if key == getattr(keyboard.Key, 'space', None):
                self._ptt_pressed = False
        except Exception:
            self._ptt_pressed = False

    def listen(self) -> Generator[str, None, None]:
        if VOSK_AVAILABLE and self.vosk_model_path:
            yield from self._listen_vosk(self.vosk_model_path)
        elif SR_AVAILABLE:
            yield from self._listen_sr()
        else:
            raise RuntimeError("No speech backend available. Install vosk+sounddevice or SpeechRecognition+pyaudio.")

    def _listen_vosk(self, model_path: str) -> Generator[str, None, None]:  # pragma: no cover - requires model/mic
        model = Model(model_path)
        samplerate = 16000
        rec = KaldiRecognizer(model, samplerate)
        rec.SetWords(True)

        q: "queue.Queue[bytes]" = queue.Queue()

        def callback(indata, frames, time, status):
            if status:
                pass
            q.put(bytes(indata))

        with sd.RawInputStream(samplerate=samplerate, blocksize=8000, dtype='int16', channels=1, callback=callback):
            while not self._stop_event.is_set():
                if not self.enabled:
                    continue
                data = q.get()
                if rec.AcceptWaveform(data):
                    result = rec.Result()
                    try:
                        j = json.loads(result)
                        text = j.get("text", "").strip()
                        if text:
                            # Gating: allow if hotword matches or PTT pressed (Ctrl+Space), else allow by default
                            if self.hotword:
                                if text.startswith(self.hotword + " "):
                                    yield text[len(self.hotword) + 1 :]
                                elif text == self.hotword:
                                    continue
                                elif self._ptt_pressed:
                                    yield text
                                else:
                                    continue
                            else:
                                if self._ptt_pressed or True:
                                    yield text
                    except Exception:
                        continue
                else:
                    partial = rec.PartialResult()
                    # We ignore partials for simplicity

    def _listen_sr(self) -> Generator[str, None, None]:  # pragma: no cover - requires mic
        r = sr.Recognizer()
        mic = sr.Microphone()
        with mic as source:
            r.adjust_for_ambient_noise(source)
            while not self._stop_event.is_set():
                if not self.enabled:
                    continue
                audio = r.listen(source, phrase_time_limit=5)
                try:
                    text = r.recognize_google(audio)  # offline unavail; document fallback
                    text = text.lower()
                    if self.hotword:
                        if text.startswith(self.hotword + " "):
                            yield text[len(self.hotword) + 1 :]
                        elif text == self.hotword:
                            continue
                        elif self._ptt_pressed:
                            yield text
                        else:
                            continue
                    else:
                        if self._ptt_pressed or True:
                            yield text
                except sr.UnknownValueError:
                    continue
                except sr.RequestError:
                    # No network? Inform caller via special token
                    yield "[speech_recognition_error]"
