import os
import subprocess
import sys
from pathlib import Path

PROJECT = Path(__file__).parent.resolve()
PYTHONW = PROJECT / ".venv" / "Scripts" / "pythonw.exe"
MAIN = PROJECT / "main.py"
STARTUP_FOLDER = (
    Path(os.environ["APPDATA"]) / "Microsoft" / "Windows" / "Start Menu" / "Programs" / "Startup"
)
SHORTCUT = STARTUP_FOLDER / "VARIS.lnk"


def create():
    if not PYTHONW.exists():
        print("Could not find", PYTHONW)
        return
    script = (
        f"$s = (New-Object -ComObject WScript.Shell).CreateShortcut('{SHORTCUT}'); "
        f"$s.TargetPath = '{PYTHONW}'; "
        f"$s.Arguments = '\"{MAIN}\"'; "
        f"$s.WorkingDirectory = '{PROJECT}'; "
        "$s.Save()"
    )
    subprocess.run(["powershell", "-NoProfile", "-Command", script], check=True)
    print("Auto-start created:", SHORTCUT)


def remove():
    if SHORTCUT.exists():
        SHORTCUT.unlink()
        print("Auto-start removed.")
    else:
        print("Nothing to remove.")


if len(sys.argv) > 1 and sys.argv[1] == "remove":
    remove()
else:
    create()