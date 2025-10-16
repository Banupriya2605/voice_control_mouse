from __future__ import annotations
import os
import threading
import tkinter as tk
from tkinter import scrolledtext, messagebox
from typing import Optional
from loguru import logger

from speech_listener import SpeechListener
from command_parser import parse_command
from executor import execute_command

LOG_FILE = "assistant.log"

logger.add(LOG_FILE, rotation="500 KB")


class App:
    def __init__(self, root: tk.Tk):
        self.root = root
        self.root.title("Voice Control Assistant (Prototype)")
        self.enabled = tk.BooleanVar(value=False)
        self.listening = False

        # VOSK model path entry
        self.model_path_var = tk.StringVar()
        tk.Label(root, text="VOSK model path (optional):").grid(row=0, column=0, sticky="w")
        tk.Entry(root, textvariable=self.model_path_var, width=50).grid(row=0, column=1, columnspan=3, sticky="we")

        # Hotword
        self.hotword_var = tk.StringVar()
        tk.Label(root, text="Hotword (optional):").grid(row=1, column=0, sticky="w")
        tk.Entry(root, textvariable=self.hotword_var, width=20).grid(row=1, column=1, sticky="we")

        # Buttons
        self.start_button = tk.Button(root, text="Start Listening", command=self.start_listening)
        self.start_button.grid(row=2, column=0)
        tk.Button(root, text="Stop Listening", command=self.stop_listening).grid(row=2, column=1)
        self.enable_check = tk.Checkbutton(root, text="Enable actions", variable=self.enabled)
        self.enable_check.grid(row=2, column=2)

        # Info: Closing windows will always prompt for confirmation
        tk.Label(root, text="Closing windows requires confirmation").grid(row=2, column=3)

        # Status
        self.status_var = tk.StringVar(value="Idle")
        tk.Label(root, textvariable=self.status_var).grid(row=3, column=0, columnspan=4, sticky="w")

        # Log console
        self.log = scrolledtext.ScrolledText(root, width=80, height=20, state="disabled")
        self.log.grid(row=4, column=0, columnspan=4, sticky="nsew")

        root.grid_columnconfigure(1, weight=1)
        root.grid_rowconfigure(4, weight=1)

        self.listener: Optional[SpeechListener] = None
        self.thread: Optional[threading.Thread] = None
        self.stop_event = threading.Event()

    def start_listening(self) -> None:
        if self.listening:
            return
        model_path = self.model_path_var.get().strip() or None
        hotword = self.hotword_var.get().strip() or None
        self.listener = SpeechListener(vosk_model_path=model_path, hotword=hotword)
        self.listener.start()
        self.listening = True
        self.status_var.set("Listening...")
        self.stop_event.clear()
        self.thread = threading.Thread(target=self._run_listener, daemon=True)
        self.thread.start()
        self._log("Started listening")

    def stop_listening(self) -> None:
        if not self.listening:
            return
        if self.listener:
            self.listener.stop()
        self.listening = False
        self.status_var.set("Stopped")
        self.stop_event.set()
        self._log("Stopped listening")

    def _run_listener(self) -> None:
        assert self.listener is not None
        try:
            for text in self.listener.listen():
                if self.stop_event.is_set():
                    break
                self._log(f"Heard: {text}")
                logger.info(f"Heard: {text}")
                if not self.enabled.get():
                    continue
                cmd = parse_command(text)
                if not cmd:
                    continue
                if cmd.get("intent") == "close_window":
                    if not messagebox.askyesno(
                        "Confirm",
                        "Are you sure you want to close the window?",
                        icon=messagebox.WARNING,
                        default=messagebox.NO,
                    ):
                        self._log("Close window canceled by user")
                        continue
                result = execute_command(cmd)
                self._log(f"Executed: {result}")
                logger.info(f"Executed: {result}")
        except Exception as e:
            self._log(f"Error: {e}")
            logger.exception("Listener error")
        finally:
            self.listening = False
            self.status_var.set("Idle")

    def _log(self, line: str) -> None:
        self.log.configure(state="normal")
        self.log.insert(tk.END, line + "\n")
        self.log.see(tk.END)
        self.log.configure(state="disabled")


if __name__ == "__main__":
    root = tk.Tk()
    app = App(root)
    root.mainloop()
