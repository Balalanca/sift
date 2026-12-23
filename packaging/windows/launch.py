"""Portable launcher. Startup registration is opt-in and per Windows user."""

import os
import sys
import threading
import time
import tkinter as tk
import winreg
from pathlib import Path
from tkinter import ttk

import uvicorn
from sift.api import ORIGIN, app

RUN = r"Software\Microsoft\Windows\CurrentVersion\Run"
COMMAND = f'"{sys.executable}" --auto'


def launch() -> None:
    root = tk.Tk()
    root.title("Sift • Local engine")
    root.resizable(False, False)
    panel = ttk.Frame(root, padding=22)
    panel.pack()
    status = tk.StringVar(value="Starting…")
    ttk.Label(panel, text="Sift", font=("Georgia", 24)).pack(anchor="w")
    ttk.Label(panel, textvariable=status, wraplength=340).pack(anchor="w", pady=12)
    server = None
    thread = None

    def start():
        nonlocal server, thread
        if thread and thread.is_alive():
            return
        server = uvicorn.Server(
            uvicorn.Config(
                app,
                host="127.0.0.1",
                port=49321,
                proxy_headers=False,
                access_log=False,
                log_config=None,
            )
        )
        thread = threading.Thread(target=server.run, daemon=True)
        thread.start()

    def stop():
        if server:
            server.should_exit = True

    def monitor():
        if thread and thread.is_alive():
            status.set(
                "Running locally. Open the Sift extension."
                if server.started
                else "Starting…"
            )
        else:
            status.set(
                "Stopped."
                if server and server.should_exit
                else "Could not start. Check whether port 49321 is in use."
            )
        root.after(600, monitor)

    def close():
        stop()
        if thread and thread.is_alive():
            root.after(200, close)
        else:
            root.destroy()

    def toggle():
        with winreg.CreateKeyEx(
            winreg.HKEY_CURRENT_USER, RUN, 0, winreg.KEY_ALL_ACCESS
        ) as key:
            if startup.get():
                winreg.SetValueEx(key, "Sift", 0, winreg.REG_SZ, COMMAND)
            else:
                try:
                    if winreg.QueryValueEx(key, "Sift")[0] == COMMAND:
                        winreg.DeleteValue(key, "Sift")
                except FileNotFoundError:
                    pass

    startup = tk.BooleanVar(value=False)
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, RUN) as key:
            startup.set(winreg.QueryValueEx(key, "Sift")[0] == COMMAND)
    except FileNotFoundError:
        pass
    ttk.Checkbutton(
        panel, text="Start at Windows sign-in", variable=startup, command=toggle
    ).pack(anchor="w")
    folder = Path(sys.executable).parent / "extension"
    if folder.is_dir():
        ttk.Button(
            panel, text="Show extension folder", command=lambda: os.startfile(folder)
        ).pack(anchor="w", pady=6)
        ttk.Label(
            panel,
            text="In Chrome or Edge, open Extensions, enable Developer\nmode and select Load unpacked. Choose that folder.",
        ).pack(anchor="w")
    ttk.Label(panel, text="Minimize to keep running. Closing stops Sift.").pack(pady=8)
    ttk.Button(panel, text="Start", command=start).pack(side="left")
    ttk.Button(panel, text="Stop", command=stop).pack(side="right")
    root.protocol("WM_DELETE_WINDOW", close)
    start()
    monitor()
    root.mainloop()


if __name__ == "__main__":
    import multiprocessing

    multiprocessing.freeze_support()
    if sys.argv[1:2] in ([ORIGIN + "/"], ["--auto"]):

        class IdleServer(uvicorn.Server):
            async def on_tick(self, counter: int) -> bool:
                if (
                    not getattr(app.state, "inflight", 0)
                    and not app.state.refill.locked()
                    and time.monotonic() - app.state.last_request > 120
                ):
                    return True
                return await super().on_tick(counter)

        app.state.last_request = time.monotonic()
        IdleServer(
            uvicorn.Config(
                app,
                host="127.0.0.1",
                port=49321,
                proxy_headers=False,
                access_log=False,
                log_config=None,
            )
        ).run()
    elif "--smoke" in sys.argv:
        uvicorn.run(
            app,
            host="127.0.0.1",
            port=49321,
            proxy_headers=False,
            access_log=False,
            log_config=None,
        )
    else:
        launch()
