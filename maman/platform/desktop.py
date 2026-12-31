import json
import re
import subprocess
import sys
from pathlib import Path
from urllib.request import Request, urlopen

from maman import VERSION


def startup(root, enable=None):
    import winreg

    path = r"Software\Microsoft\Windows\CurrentVersion\Run"
    with winreg.CreateKey(winreg.HKEY_CURRENT_USER, path) as key:
        if enable is None:
            try:
                winreg.QueryValueEx(key, "MamanAI")
                return True
            except FileNotFoundError:
                return False
        if enable:
            args = (
                [sys.executable]
                if getattr(sys, "frozen", False)
                else [
                    str(Path(sys.executable).with_name("pythonw.exe")),
                    str(root / "run.py"),
                ]
            )
            winreg.SetValueEx(
                key, "MamanAI", 0, winreg.REG_SZ, subprocess.list2cmdline(args)
            )
        else:
            try:
                winreg.DeleteValue(key, "MamanAI")
            except FileNotFoundError:
                pass


def latest():
    request = Request(
        "https://api.github.com/repos/Abolfazlilka/Maman-ai/releases/latest",
        headers={"User-Agent": "MamanAI/" + VERSION},
    )
    with urlopen(request, timeout=6) as response:
        tag = json.loads(response.read(512000))["tag_name"]
    if not isinstance(tag, str) or not re.fullmatch(r"v?\d+\.\d+\.\d+", tag):
        raise ValueError("tag")
    release = tuple(map(int, tag.lstrip("v").split(".")))
    current = tuple(map(int, VERSION.split("-")[0].split(".")))
    return tag if release > current or (release == current and "-" in VERSION) else ""
