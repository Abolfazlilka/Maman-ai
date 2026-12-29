import ctypes as ct
from ctypes import wintypes as win
from pathlib import PureWindowsPath

from suspicion import BROWSERS, suspect

user = ct.windll.user32
kernel = ct.windll.kernel32
user.GetForegroundWindow.restype = win.HWND
user.GetWindowThreadProcessId.argtypes = [win.HWND, ct.POINTER(win.DWORD)]
user.GetWindowTextW.argtypes = [win.HWND, win.LPWSTR, ct.c_int]
kernel.OpenProcess.argtypes = [win.DWORD, win.BOOL, win.DWORD]
kernel.OpenProcess.restype = win.HANDLE
kernel.QueryFullProcessImageNameW.argtypes = [
    win.HANDLE, win.DWORD, win.LPWSTR, ct.POINTER(win.DWORD)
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


def foreground():
    window = user.GetForegroundWindow()
    program = program_name(window) if window else ""
    title = ct.create_unicode_buffer(1024)
    if program.casefold() in BROWSERS:
        user.GetWindowTextW(window, title, len(title))

    return program, suspect(program, title.value)
