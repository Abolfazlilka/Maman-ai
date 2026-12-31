import ctypes as ct
import os
from ctypes import wintypes as win
from pathlib import PureWindowsPath

from maman.core.coach import Window
from maman.core.suspicion import BROWSERS

user = ct.windll.user32
kernel = ct.windll.kernel32
user.GetForegroundWindow.restype = win.HWND
user.GetWindowThreadProcessId.argtypes = [win.HWND, ct.POINTER(win.DWORD)]
user.GetWindowTextW.argtypes = [win.HWND, win.LPWSTR, ct.c_int]
kernel.OpenProcess.argtypes = [win.DWORD, win.BOOL, win.DWORD]
kernel.OpenProcess.restype = win.HANDLE
kernel.QueryFullProcessImageNameW.argtypes = [
    win.HANDLE,
    win.DWORD,
    win.LPWSTR,
    ct.POINTER(win.DWORD),
]
kernel.CloseHandle.argtypes = [win.HANDLE]
PROCESS_QUERY_LIMITED_INFORMATION = 0x1000


def program_name(window):
    pid = win.DWORD()
    user.GetWindowThreadProcessId(window, ct.byref(pid))
    handle = kernel.OpenProcess(PROCESS_QUERY_LIMITED_INFORMATION, False, pid.value)
    if not handle:
        return ""
    try:
        path = ct.create_unicode_buffer(32768)
        size = win.DWORD(len(path))
        if kernel.QueryFullProcessImageNameW(handle, 0, path, ct.byref(size)):
            return PureWindowsPath(path.value).name
        return ""
    finally:
        kernel.CloseHandle(handle)


class LastInput(ct.Structure):
    _fields_ = [("size", win.UINT), ("tick", win.DWORD)]


def foreground():
    hwnd = user.GetForegroundWindow()
    pid = win.DWORD()
    user.GetWindowThreadProcessId(hwnd, ct.byref(pid))
    if pid.value == os.getpid():
        return None
    program = program_name(hwnd) if hwnd else ""
    title = ct.create_unicode_buffer(512)
    if program.casefold() in BROWSERS | {
        "code.exe",
        "devenv.exe",
        "acrord32.exe",
        "sumatrapdf.exe",
        "winword.exe",
        "notepad.exe",
        "obsidian.exe",
        "pycharm64.exe",
    }:
        user.GetWindowTextW(hwnd, title, len(title))
    return Window(program, title.value, idle_seconds())


def idle_seconds():
    """Query idle duration without reading a foreground window or title."""
    info = LastInput(ct.sizeof(LastInput), 0)
    idle = 0
    if user.GetLastInputInfo(ct.byref(info)):
        idle = ((kernel.GetTickCount() - info.tick) & 0xFFFFFFFF) // 1000
    return idle
