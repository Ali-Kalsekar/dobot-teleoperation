"""Entry point of the installed app (the Start menu shortcut runs: pythonw.exe botswain_launcher.py).

pythonw has no console, so sys.stdout / sys.stderr are None. uvicorn (phone and VR teleop) calls
sys.stdout.isatty() and would crash, so both go to logs/console.log here. A failed start shows a message box.
"""

import ctypes
import logging
import os
import sys
import threading
import traceback
from pathlib import Path

ROOT = Path(__file__).resolve().parent
LOGS = ROOT / "logs"
APP_ID = "Botswain.DobotController"  # same id as the shortcuts, so the taskbar shows the app's icon


def main() -> int:
    LOGS.mkdir(exist_ok=True)
    if sys.stdout is None or sys.stderr is None:
        console = open(LOGS / "console.log", "w", encoding="utf-8", buffering=1)  # noqa: SIM115 -- open for the whole run
        sys.stdout = sys.stdout or console
        sys.stderr = sys.stderr or console
    os.chdir(ROOT)
    ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID(APP_ID)
    # Held until exit: setup and uninstall ask to close the app first when they see it (AppMutex in the .iss).
    ctypes.windll.kernel32.CreateMutexW(None, False, "BotswainRunning")
    try:
        from botswain.__main__ import main as botswain_main

        code = botswain_main(sys.argv[1:])
    except Exception:
        traceback.print_exc()
        code = 1
    if code:
        ctypes.windll.user32.MessageBoxW(None, f"Botswain stopped with an error. Details are in:\n{LOGS}",
                                         "Botswain", 0x10)
    return code


def end_process(code: int) -> None:
    """End for real. Once the Blocks page was opened, Qt's web engine hangs while Python shuts down (sys.exit and
    os._exit both), leaving an invisible process behind. By now run() has returned: the robot is stopped and
    disconnected and the servers are closed, so nothing is lost by skipping that shutdown."""
    for t in threading.enumerate():
        if t is not threading.current_thread() and not t.daemon:
            t.join(5.0)
    logging.shutdown()
    sys.stdout.flush()
    sys.stderr.flush()
    kernel32 = ctypes.WinDLL("kernel32")
    kernel32.GetCurrentProcess.restype = ctypes.c_void_p
    kernel32.TerminateProcess.argtypes = (ctypes.c_void_p, ctypes.c_uint)
    kernel32.TerminateProcess(kernel32.GetCurrentProcess(), code)


if __name__ == "__main__":
    end_process(main())
