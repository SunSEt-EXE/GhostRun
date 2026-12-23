"""
GhostRun 1.0 — плавающая консоль для Windows 10/11.
Один exe, данные в системе, оболочки по .имя, алиасы, закладки, калькулятор,
скриншот и пипетка через GDI, таймеры, заметки, буфер, плагины, автообновление.
Зависимости: customtkinter, keyboard.
"""
import os
import re
import sys
import ast
import json
import glob
import math
import time
import zlib
import queue
import ctypes
import struct
import random
import shutil
import hashlib
import platform
import operator
import threading
import subprocess
import traceback
import importlib.util
import webbrowser
import urllib.parse
import tkinter as tk
from shutil import which
from collections import deque

import customtkinter as ctk
import keyboard
from tkinter import colorchooser, filedialog, messagebox, font as tkfont

APP_NAME = "GhostRun"
__version__ = "1.0.5"
UPDATE_REPO = "SunSet-EXE/GhostRun"
APP_URL = "https://github.com/" + UPDATE_REPO
UPDATE_API = "https://api.github.com/repos/%s/releases/latest" % UPDATE_REPO
UPDATE_ASSET = "GhostRun.exe"
UPDATE_CHECK_INTERVAL = 24 * 3600

MUTEX_NAME = r"Local\GhostRun.SingleInstance"
SHOW_EVENT_NAME = r"Local\GhostRun.ShowWindow"

# подсказки ротационные: каждая ссылается только на реально существующие команды
PLACEHOLDERS = (
    "Команда · .help — все команды",
    ".shells — оболочки · Tab — пути",
    "Ctrl+R — история · .j имя — папка",
    "= 200 + 15% · = 255 to hex",
    ".shot · .pick 3 · .timer 5m чай",
)
PLACEHOLDER = PLACEHOLDERS[0]

FROZEN = getattr(sys, "frozen", False)
APP_DIR = os.path.dirname(sys.executable if FROZEN else os.path.abspath(__file__))

# скан-коды ] и \ на американской раскладке, символы — для русской
HOTKEY_SCAN = (27, 43)
HOTKEY_CHARS = "]ъЪ\\|/"

ERROR_ALREADY_EXISTS = 183
ERROR_CLASS_ALREADY_EXISTS = 1410
EVENT_MODIFY_STATE = 0x0002
WAIT_OBJECT_0 = 0
SYNCHRONIZE = 0x00100000

GWL_EXSTYLE = -20
WS_EX_TOOLWINDOW = 0x00000080
WS_EX_APPWINDOW = 0x00040000
SWP_FLAGS = 0x0001 | 0x0002 | 0x0004 | 0x0010 | 0x0020
HWND_TOPMOST = ctypes.c_void_p(-1)
HWND_NOTOPMOST = ctypes.c_void_p(-2)
SW_SHOW = 5
SWP_RAISE = 0x0001 | 0x0002 | 0x0010


WM_NULL = 0x0000
WM_CLOSE = 0x0010
WM_DESTROY = 0x0002
WM_DPICHANGED = 0x02E0
WM_SYSCOMMAND = 0x0112
SC_MONITORPOWER = 0xF170
HWND_BROADCAST = 0xFFFF
WM_LBUTTONUP = 0x0202
WM_LBUTTONDBLCLK = 0x0203
WM_RBUTTONUP = 0x0205
WM_TRAYICON = 0x8001
WM_APP_UPDATE = 0x8002

NIM_ADD, NIM_MODIFY, NIM_DELETE = 0, 1, 2
NIF_MESSAGE, NIF_ICON, NIF_TIP, NIF_INFO = 0x01, 0x02, 0x04, 0x10
NIIF_INFO = 0x01
MF_STRING, MF_SEPARATOR, MF_CHECKED, MF_GRAYED, MF_POPUP = 0x0, 0x800, 0x8, 0x1, 0x10
TPM_RIGHTBUTTON, TPM_RETURNCMD = 0x0002, 0x0100
IMAGE_ICON, LR_LOADFROMFILE = 1, 0x0010
SM_CXSMICON, SM_CYSMICON = 49, 50
SRCCOPY, CAPTUREBLT = 0x00CC0020, 0x40000000

INTERNET_OPEN_TYPE_PRECONFIG = 0
INTERNET_OPTION_CONNECT_TIMEOUT = 2
INTERNET_OPTION_SEND_TIMEOUT = 5
INTERNET_OPTION_RECEIVE_TIMEOUT = 6
INTERNET_FLAG_RELOAD = 0x80000000
INTERNET_FLAG_NO_CACHE_WRITE = 0x04000000
INTERNET_FLAG_SECURE = 0x00800000
HTTP_QUERY_STATUS_CODE = 19
HTTP_QUERY_CONTENT_LENGTH = 5
HTTP_QUERY_FLAG_NUMBER = 0x20000000

LRESULT = ctypes.c_ssize_t
WPARAM = ctypes.c_size_t
LPARAM = ctypes.c_ssize_t
HWND = ctypes.c_void_p
HANDLE = ctypes.c_void_p
WNDPROC = ctypes.WINFUNCTYPE(LRESULT, HWND, ctypes.c_uint, WPARAM, LPARAM)


class POINT(ctypes.Structure):
    _fields_ = [("x", ctypes.c_long), ("y", ctypes.c_long)]


class RECT(ctypes.Structure):
    _fields_ = [("left", ctypes.c_long), ("top", ctypes.c_long),
                ("right", ctypes.c_long), ("bottom", ctypes.c_long)]


class MONITORINFO(ctypes.Structure):
    _fields_ = [("cbSize", ctypes.c_ulong), ("rcMonitor", RECT),
                ("rcWork", RECT), ("dwFlags", ctypes.c_ulong)]


class MEMORYSTATUSEX(ctypes.Structure):
    _fields_ = [("dwLength", ctypes.c_ulong), ("dwMemoryLoad", ctypes.c_ulong),
                ("ullTotalPhys", ctypes.c_ulonglong), ("ullAvailPhys", ctypes.c_ulonglong),
                ("ullTotalPageFile", ctypes.c_ulonglong), ("ullAvailPageFile", ctypes.c_ulonglong),
                ("ullTotalVirtual", ctypes.c_ulonglong), ("ullAvailVirtual", ctypes.c_ulonglong),
                ("ullAvailExtendedVirtual", ctypes.c_ulonglong)]


class BMIH(ctypes.Structure):
    _fields_ = [("biSize", ctypes.c_ulong), ("biWidth", ctypes.c_long),
                ("biHeight", ctypes.c_long), ("biPlanes", ctypes.c_ushort),
                ("biBitCount", ctypes.c_ushort), ("biCompression", ctypes.c_ulong),
                ("biSizeImage", ctypes.c_ulong), ("biXPelsPerMeter", ctypes.c_long),
                ("biYPelsPerMeter", ctypes.c_long), ("biClrUsed", ctypes.c_ulong),
                ("biClrImportant", ctypes.c_ulong)]


class MSG(ctypes.Structure):
    _fields_ = [("hWnd", HWND), ("message", ctypes.c_uint),
                ("wParam", WPARAM), ("lParam", LPARAM),
                ("time", ctypes.c_ulong), ("pt", POINT)]


class WNDCLASSEXW(ctypes.Structure):
    _fields_ = [("cbSize", ctypes.c_uint), ("style", ctypes.c_uint),
                ("lpfnWndProc", WNDPROC), ("cbClsExtra", ctypes.c_int),
                ("cbWndExtra", ctypes.c_int), ("hInstance", ctypes.c_void_p),
                ("hIcon", ctypes.c_void_p), ("hCursor", ctypes.c_void_p),
                ("hbrBackground", ctypes.c_void_p), ("lpszMenuName", ctypes.c_wchar_p),
                ("lpszClassName", ctypes.c_wchar_p), ("hIconSm", ctypes.c_void_p)]


class NOTIFYICONDATAW(ctypes.Structure):
    _fields_ = [("cbSize", ctypes.c_ulong), ("hWnd", HWND), ("uID", ctypes.c_uint),
                ("uFlags", ctypes.c_uint), ("uCallbackMessage", ctypes.c_uint),
                ("hIcon", ctypes.c_void_p), ("szTip", ctypes.c_wchar * 128),
                ("dwState", ctypes.c_ulong), ("dwStateMask", ctypes.c_ulong),
                ("szInfo", ctypes.c_wchar * 256), ("uVersion", ctypes.c_uint),
                ("szInfoTitle", ctypes.c_wchar * 64), ("dwFlags", ctypes.c_ulong),
                ("guidItem", ctypes.c_byte * 16), ("hBalloonIcon", ctypes.c_void_p)]


_k32 = ctypes.WinDLL("kernel32", use_last_error=True)
_u32 = ctypes.WinDLL("user32", use_last_error=True)
_s32 = ctypes.WinDLL("shell32", use_last_error=True)
_g32 = ctypes.WinDLL("gdi32", use_last_error=True)
_inet = ctypes.WinDLL("wininet", use_last_error=True)

_u32.GetParent.argtypes = [HWND]
_u32.GetParent.restype = HWND
_u32.GetWindowLongW.argtypes = [HWND, ctypes.c_int]
_u32.GetWindowLongW.restype = ctypes.c_long
_u32.SetWindowLongW.argtypes = [HWND, ctypes.c_int, ctypes.c_long]
_u32.SetWindowLongW.restype = ctypes.c_long
_u32.SetWindowPos.argtypes = [HWND, HWND, ctypes.c_int, ctypes.c_int,
                            ctypes.c_int, ctypes.c_int, ctypes.c_uint]
_u32.GetForegroundWindow.restype = HWND
_u32.GetWindowRect.argtypes = [HWND, ctypes.c_void_p]
_u32.GetWindowRect.restype = ctypes.c_int
_u32.MonitorFromWindow.argtypes = [HWND, ctypes.c_uint]
_u32.MonitorFromWindow.restype = ctypes.c_void_p
_u32.GetMonitorInfoW.argtypes = [ctypes.c_void_p, ctypes.c_void_p]
_u32.GetMonitorInfoW.restype = ctypes.c_int
_u32.GetClassNameW.argtypes = [HWND, ctypes.c_wchar_p, ctypes.c_int]
_u32.GetClassNameW.restype = ctypes.c_int
_u32.GetWindowThreadProcessId.argtypes = [HWND, ctypes.c_void_p]
_u32.GetWindowThreadProcessId.restype = ctypes.c_ulong
_u32.GetSystemMetrics.argtypes = [ctypes.c_int]
_u32.GetSystemMetrics.restype = ctypes.c_int
_u32.RegisterClassExW.argtypes = [ctypes.POINTER(WNDCLASSEXW)]
_u32.RegisterClassExW.restype = ctypes.c_ushort
_u32.CreateWindowExW.argtypes = [ctypes.c_ulong, ctypes.c_wchar_p, ctypes.c_wchar_p,
                               ctypes.c_ulong, ctypes.c_int, ctypes.c_int, ctypes.c_int,
                               ctypes.c_int, HWND, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p]
_u32.CreateWindowExW.restype = HWND
_u32.DefWindowProcW.argtypes = [HWND, ctypes.c_uint, WPARAM, LPARAM]
_u32.DefWindowProcW.restype = LRESULT
_u32.GetMessageW.argtypes = [ctypes.POINTER(MSG), HWND, ctypes.c_uint, ctypes.c_uint]
_u32.GetMessageW.restype = ctypes.c_int
_u32.TranslateMessage.argtypes = [ctypes.POINTER(MSG)]
_u32.DispatchMessageW.argtypes = [ctypes.POINTER(MSG)]
_u32.DispatchMessageW.restype = LRESULT
_u32.PostMessageW.argtypes = [HWND, ctypes.c_uint, WPARAM, LPARAM]
_u32.PostMessageW.restype = ctypes.c_int
_u32.SendMessageW.argtypes = [HWND, ctypes.c_uint, WPARAM, LPARAM]
_u32.SendMessageW.restype = LRESULT
_u32.PostQuitMessage.argtypes = [ctypes.c_int]
_u32.DestroyWindow.argtypes = [HWND]
_u32.DestroyWindow.restype = ctypes.c_int
_u32.LoadImageW.argtypes = [ctypes.c_void_p, ctypes.c_wchar_p, ctypes.c_uint,
                            ctypes.c_int, ctypes.c_int, ctypes.c_uint]
_u32.LoadImageW.restype = ctypes.c_void_p
_u32.DestroyIcon.argtypes = [ctypes.c_void_p]
_u32.DestroyIcon.restype = ctypes.c_int
_u32.CreatePopupMenu.restype = ctypes.c_void_p
_u32.AppendMenuW.argtypes = [ctypes.c_void_p, ctypes.c_uint, ctypes.c_size_t, ctypes.c_wchar_p]
_u32.AppendMenuW.restype = ctypes.c_int
_u32.TrackPopupMenuEx.argtypes = [ctypes.c_void_p, ctypes.c_uint, ctypes.c_int,
                                 ctypes.c_int, HWND, ctypes.c_void_p]
_u32.TrackPopupMenuEx.restype = ctypes.c_int
_u32.DestroyMenu.argtypes = [ctypes.c_void_p]
_u32.DestroyMenu.restype = ctypes.c_int
_u32.SetForegroundWindow.argtypes = [HWND]
_u32.GetCursorPos.argtypes = [ctypes.POINTER(POINT)]
_u32.LockWorkStation.restype = ctypes.c_int
_u32.RegisterWindowMessageW.argtypes = [ctypes.c_wchar_p]
_u32.RegisterWindowMessageW.restype = ctypes.c_uint
_u32.MessageBoxW.argtypes = [HWND, ctypes.c_wchar_p, ctypes.c_wchar_p, ctypes.c_uint]
_u32.GetDC.argtypes = [HWND]
_u32.GetDC.restype = ctypes.c_void_p
_u32.ReleaseDC.argtypes = [HWND, ctypes.c_void_p]
_u32.ReleaseDC.restype = ctypes.c_int
_u32.AttachThreadInput.argtypes = [ctypes.c_ulong, ctypes.c_ulong, ctypes.c_int]
_u32.AttachThreadInput.restype = ctypes.c_int
_u32.BringWindowToTop.argtypes = [HWND]
_u32.BringWindowToTop.restype = ctypes.c_int
_u32.SetActiveWindow.argtypes = [HWND]
_u32.SetActiveWindow.restype = HWND
_u32.ShowWindow.argtypes = [HWND, ctypes.c_int]
_u32.ShowWindow.restype = ctypes.c_int
_k32.GetCurrentThreadId.restype = ctypes.c_ulong


_s32.Shell_NotifyIconW.argtypes = [ctypes.c_ulong, ctypes.POINTER(NOTIFYICONDATAW)]
_s32.Shell_NotifyIconW.restype = ctypes.c_int
_s32.ShellExecuteW.argtypes = [HWND, ctypes.c_wchar_p, ctypes.c_wchar_p,
                              ctypes.c_wchar_p, ctypes.c_wchar_p, ctypes.c_int]
_s32.IsUserAnAdmin.restype = ctypes.c_int

_k32.CreateMutexW.argtypes = [ctypes.c_void_p, ctypes.c_bool, ctypes.c_wchar_p]
_k32.CreateMutexW.restype = ctypes.c_void_p
_k32.CreateEventW.argtypes = [ctypes.c_void_p, ctypes.c_bool, ctypes.c_bool, ctypes.c_wchar_p]
_k32.CreateEventW.restype = ctypes.c_void_p
_k32.OpenEventW.argtypes = [ctypes.c_ulong, ctypes.c_bool, ctypes.c_wchar_p]
_k32.OpenEventW.restype = ctypes.c_void_p
_k32.SetEvent.argtypes = [ctypes.c_void_p]
_k32.WaitForSingleObject.argtypes = [ctypes.c_void_p, ctypes.c_ulong]
_k32.WaitForSingleObject.restype = ctypes.c_ulong
_k32.CloseHandle.argtypes = [ctypes.c_void_p]
_k32.GetModuleHandleW.argtypes = [ctypes.c_wchar_p]
_k32.GetModuleHandleW.restype = ctypes.c_void_p
_k32.GetOEMCP.restype = ctypes.c_uint
_k32.GetTickCount64.restype = ctypes.c_ulonglong
_k32.GlobalMemoryStatusEx.argtypes = [ctypes.POINTER(MEMORYSTATUSEX)]
_k32.GlobalMemoryStatusEx.restype = ctypes.c_int
_k32.OpenProcess.argtypes = [ctypes.c_ulong, ctypes.c_bool, ctypes.c_ulong]
_k32.OpenProcess.restype = ctypes.c_void_p

# без прототипов указатели на 64 битах обрежутся до 32 бит и вызовы упадут
_g32.CreateCompatibleDC.argtypes = [ctypes.c_void_p]
_g32.CreateCompatibleDC.restype = ctypes.c_void_p
_g32.CreateCompatibleBitmap.argtypes = [ctypes.c_void_p, ctypes.c_int, ctypes.c_int]
_g32.CreateCompatibleBitmap.restype = ctypes.c_void_p
_g32.SelectObject.argtypes = [ctypes.c_void_p, ctypes.c_void_p]
_g32.SelectObject.restype = ctypes.c_void_p
_g32.DeleteObject.argtypes = [ctypes.c_void_p]
_g32.DeleteObject.restype = ctypes.c_int
_g32.DeleteDC.argtypes = [ctypes.c_void_p]
_g32.DeleteDC.restype = ctypes.c_int
_g32.BitBlt.argtypes = [ctypes.c_void_p, ctypes.c_int, ctypes.c_int, ctypes.c_int,
                        ctypes.c_int, ctypes.c_void_p, ctypes.c_int, ctypes.c_int, ctypes.c_uint]
_g32.BitBlt.restype = ctypes.c_int
_g32.GetDIBits.argtypes = [ctypes.c_void_p, ctypes.c_void_p, ctypes.c_uint, ctypes.c_uint,
                           ctypes.c_void_p, ctypes.c_void_p, ctypes.c_uint]
_g32.GetDIBits.restype = ctypes.c_int
_g32.GetPixel.argtypes = [ctypes.c_void_p, ctypes.c_int, ctypes.c_int]
_g32.GetPixel.restype = ctypes.c_uint

# HTTPS делает сама Windows, поэтому OpenSSL в сборку не тащим
_inet.InternetOpenW.argtypes = [ctypes.c_wchar_p, ctypes.c_ulong, ctypes.c_wchar_p,
                                ctypes.c_wchar_p, ctypes.c_ulong]
_inet.InternetOpenW.restype = HANDLE
_inet.InternetSetOptionW.argtypes = [HANDLE, ctypes.c_ulong, ctypes.c_void_p, ctypes.c_ulong]
_inet.InternetSetOptionW.restype = ctypes.c_int
_inet.InternetOpenUrlW.argtypes = [HANDLE, ctypes.c_wchar_p, ctypes.c_wchar_p,
                                   ctypes.c_ulong, ctypes.c_ulong, ctypes.c_size_t]
_inet.InternetOpenUrlW.restype = HANDLE
_inet.InternetReadFile.argtypes = [HANDLE, ctypes.c_void_p, ctypes.c_ulong,
                                   ctypes.POINTER(ctypes.c_ulong)]
_inet.InternetReadFile.restype = ctypes.c_int
_inet.HttpQueryInfoW.argtypes = [HANDLE, ctypes.c_ulong, ctypes.c_void_p,
                                 ctypes.POINTER(ctypes.c_ulong), ctypes.POINTER(ctypes.c_ulong)]
_inet.HttpQueryInfoW.restype = ctypes.c_int
_inet.InternetCloseHandle.argtypes = [HANDLE]
_inet.InternetCloseHandle.restype = ctypes.c_int

# Настройку "где лежат данные" нельзя хранить внутри самих данных, поэтому
# в APPDATA лежит только указатель, а всё остальное — там, куда укажет пользователь.
_CONFIG_DIR = None
_BOOTSTRAP = os.path.join(os.getenv("APPDATA") or os.path.expanduser("~"), APP_NAME)
_POINTER = os.path.join(_BOOTSTRAP, "datadir.txt")


def _read_data_dir():
    env = os.getenv("GHOSTRUN_DATA")
    if env:
        return env
    try:
        with open(_POINTER, "r", encoding="utf-8") as f:
            p = f.read().strip()
        if p:
            return p
    except OSError:
        pass
    return _BOOTSTRAP


def config_dir():
    global _CONFIG_DIR
    if _CONFIG_DIR is None:
        path = os.path.abspath(os.path.expandvars(os.path.expanduser(_read_data_dir())))
        try:
            os.makedirs(path, exist_ok=True)
        except OSError:
            # указатель мог остаться на флешке, которой сейчас нет
            path = _BOOTSTRAP
            os.makedirs(path, exist_ok=True)
        _CONFIG_DIR = path
    return _CONFIG_DIR


def move_data_dir(new_path):
    global _CONFIG_DIR
    new_path = os.path.abspath(os.path.expandvars(os.path.expanduser(new_path)))
    old = config_dir()
    if os.path.normcase(new_path) == os.path.normcase(old):
        return old
    if os.path.normcase(new_path).startswith(os.path.normcase(old) + os.sep):
        raise ValueError("новая папка внутри текущей — выбери другую")
    os.makedirs(new_path, exist_ok=True)
    for name in os.listdir(old):
        src, dst = os.path.join(old, name), os.path.join(new_path, name)
        try:
            if os.path.isdir(src):
                shutil.copytree(src, dst, dirs_exist_ok=True)
                shutil.rmtree(src, ignore_errors=True)
            else:
                if os.path.exists(dst):
                    os.remove(dst)
                shutil.move(src, dst)
        except OSError:
            log(f"перенос: не смог перенести {name}")
    os.makedirs(_BOOTSTRAP, exist_ok=True)
    with open(_POINTER, "w", encoding="utf-8") as f:
        f.write(new_path)
    _CONFIG_DIR = new_path
    return new_path


def get_config_path():
    return os.path.join(config_dir(), "config.json")


def get_history_path():
    return os.path.join(config_dir(), "history.txt")


def get_pending_path():
    return os.path.join(config_dir(), "pending.json")


def get_log_path():
    return os.path.join(config_dir(), "ghost.log")


def get_updates_dir():
    path = os.path.join(config_dir(), "updates")
    os.makedirs(path, exist_ok=True)
    return path


def resource_path(name):
    for base in (getattr(sys, "_MEIPASS", None), APP_DIR,
                 os.path.dirname(os.path.abspath(__file__))):
        if base:
            path = os.path.join(base, name)
            if os.path.isfile(path):
                return path
    return os.path.join(APP_DIR, name)


def log(msg):
    text = str(msg)
    try:
        print("[GhostRun] " + text)
    except Exception:
        pass
    try:
        path = get_log_path()
        if os.path.exists(path) and os.path.getsize(path) > 512 * 1024:
            os.replace(path, path + ".1")
        with open(path, "a", encoding="utf-8") as f:
            f.write(time.strftime("%Y-%m-%d %H:%M:%S") + "  " + text + "\n")
    except Exception:
        pass


def fatal(text):
    log("FATAL:\n" + text)
    try:
        _u32.MessageBoxW(None, text[:1500], "GhostRun — ошибка запуска", 0x10)
    except Exception:
        pass


def write_json_atomic(path, data):
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, ensure_ascii=False)
    os.replace(tmp, path)


def dir_writable(path):
    probe = os.path.join(path, ".gr_write_probe")
    try:
        with open(probe, "w", encoding="utf-8") as f:
            f.write("x")
        os.remove(probe)
        return True
    except OSError:
        return False


def sha256_file(path):
    # В сборке нет OpenSSL, hashlib берёт встроенный _sha256. Если его нет — вернём None.
    try:
        h = hashlib.sha256()
    except Exception:
        return None
    try:
        with open(path, "rb") as f:
            for chunk in iter(lambda: f.read(1024 * 1024), b""):
                h.update(chunk)
        return h.hexdigest()
    except OSError:
        return None


def oem_codepage():
    try:
        return "cp%d" % _k32.GetOEMCP()
    except Exception:
        return "cp866"


OEM_CP = oem_codepage()


def is_user_admin():
    try:
        return _s32.IsUserAnAdmin() != 0
    except Exception:
        return False


def virtual_screen():
    try:
        g = _u32.GetSystemMetrics
        return g(76), g(77), g(78), g(79)
    except Exception:
        return 0, 0, 1920, 1080


def foreground_is_fullscreen():
    try:
        hwnd = _u32.GetForegroundWindow()
        if not hwnd:
            return False
        pid = ctypes.c_ulong()
        _u32.GetWindowThreadProcessId(hwnd, ctypes.byref(pid))
        if pid.value == os.getpid():
            return False
        buf = ctypes.create_unicode_buffer(256)
        _u32.GetClassNameW(hwnd, buf, 256)
        if buf.value in ("Progman", "WorkerW", "Shell_TrayWnd", "Shell_SecondaryTrayWnd"):
            return False
        rect = RECT()
        if not _u32.GetWindowRect(hwnd, ctypes.byref(rect)):
            return False
        hmon = _u32.MonitorFromWindow(hwnd, 2)
        mi = MONITORINFO()
        mi.cbSize = ctypes.sizeof(MONITORINFO)
        if not _u32.GetMonitorInfoW(hmon, ctypes.byref(mi)):
            return False
        m = mi.rcMonitor
        return (rect.left <= m.left and rect.top <= m.top
                and rect.right >= m.right and rect.bottom >= m.bottom)
    except Exception:
        return False


def acquire_single_instance():
    for _ in range(20):
        mutex = _k32.CreateMutexW(None, False, MUTEX_NAME)
        exists = ctypes.get_last_error() == ERROR_ALREADY_EXISTS
        if mutex and not exists:
            event = _k32.CreateEventW(None, False, False, SHOW_EVENT_NAME)
            log("копия: мьютекс наш, работаем")
            return (mutex, event), True
        if mutex:
            _k32.CloseHandle(mutex)
        ev = _k32.OpenEventW(EVENT_MODIFY_STATE, False, SHOW_EVENT_NAME)
        if ev:
            _k32.SetEvent(ev)
            _k32.CloseHandle(ev)
            log("копия: уже запущена, послал 'покажись', выхожу")
            return None, False
        time.sleep(0.2)
    log("копия: другая копия есть, достучаться не смог — выхожу")
    return None, False


def wait_process_exit(pid, timeout=12.0):
    """Новая копия ждёт смерти старой: иначе упрётся в мьютекс и просто выйдет."""
    try:
        h = _k32.OpenProcess(SYNCHRONIZE, False, int(pid))
    except Exception:
        return
    if not h:
        # доступ могут не дать (старая копия была от админа) — страхует цикл
        # повторных попыток в acquire_single_instance
        return
    try:
        _k32.WaitForSingleObject(h, int(timeout * 1000))
    finally:
        _k32.CloseHandle(h)


def update_configured():
    return bool(UPDATE_REPO) and "USERNAME" not in UPDATE_REPO and "/" in UPDATE_REPO


class DownloadCancelled(Exception):
    pass


def _inet_query_number(hurl, what):
    value = ctypes.c_ulong(0)
    size = ctypes.c_ulong(ctypes.sizeof(value))
    index = ctypes.c_ulong(0)
    ok = _inet.HttpQueryInfoW(hurl, what | HTTP_QUERY_FLAG_NUMBER,
                              ctypes.byref(value), ctypes.byref(size), ctypes.byref(index))
    return value.value if ok else 0


def http_get(url, timeout=15, limit=64 * 1024 * 1024, headers=None,
             on_progress=None, should_cancel=None):
    """Один GET через WinINet. Возвращает (http_код, тело). Таймауты в секундах."""
    h_inet = _inet.InternetOpenW(f"{APP_NAME}/{__version__}",
                                 INTERNET_OPEN_TYPE_PRECONFIG, None, None, 0)
    if not h_inet:
        raise OSError("WinINet не открылся, код %s" % ctypes.get_last_error())
    try:
        ms = ctypes.c_ulong(int(timeout * 1000))
        for opt in (INTERNET_OPTION_CONNECT_TIMEOUT,
                    INTERNET_OPTION_SEND_TIMEOUT,
                    INTERNET_OPTION_RECEIVE_TIMEOUT):
            _inet.InternetSetOptionW(h_inet, opt, ctypes.byref(ms), ctypes.sizeof(ms))
        hdr = headers or "Accept: */*\r\n"
        flags = INTERNET_FLAG_RELOAD | INTERNET_FLAG_NO_CACHE_WRITE | INTERNET_FLAG_SECURE
        h_url = _inet.InternetOpenUrlW(h_inet, url, hdr, len(hdr), flags, 0)
        if not h_url:
            raise OSError("соединение не удалось, код %s" % ctypes.get_last_error())
        try:
            status = _inet_query_number(h_url, HTTP_QUERY_STATUS_CODE)
            total = _inet_query_number(h_url, HTTP_QUERY_CONTENT_LENGTH)
            buf = ctypes.create_string_buffer(65536)
            got = ctypes.c_ulong(0)
            out = bytearray()
            while True:
                if should_cancel is not None and should_cancel():
                    raise DownloadCancelled("отменено пользователем")
                if not _inet.InternetReadFile(h_url, buf, len(buf), ctypes.byref(got)):
                    raise OSError("чтение оборвалось, код %s" % ctypes.get_last_error())
                if got.value == 0:
                    break
                out += buf.raw[:got.value]
                if len(out) > limit:
                    raise OSError("ответ больше разрешённого размера")
                if on_progress is not None:
                    on_progress(len(out), total)
            return status, bytes(out)
        finally:
            _inet.InternetCloseHandle(h_url)
    finally:
        _inet.InternetCloseHandle(h_inet)


def _write_fallback_ico(path, size=32):
    # Запасная иконка рисуется попиксельно, чтобы не тянуть Pillow ради трёх линий.
    px = [[None] * size for _ in range(size)]

    def line(x0, y0, x1, y1, c, w=3):
        n = max(abs(x1 - x0), abs(y1 - y0)) or 1
        for i in range(n + 1):
            x = round(x0 + (x1 - x0) * i / n)
            y = round(y0 + (y1 - y0) * i / n)
            for dx in range(-(w // 2), w // 2 + 1):
                for dy in range(-(w // 2), w // 2 + 1):
                    if 0 <= x + dx < size and 0 <= y + dy < size:
                        px[y + dy][x + dx] = c

    green = (0x80, 0xDE, 0x4A, 255)   # порядок байт в BMP — BGRA
    white = (255, 255, 255, 255)
    line(5, 8, 15, 16, green, 4)
    line(15, 16, 5, 24, green, 4)
    line(17, 24, 28, 24, white, 4)

    xor = bytearray()
    for y in range(size - 1, -1, -1):   # BMP хранит строки снизу вверх
        for x in range(size):
            xor += bytes(px[y][x] or (0, 0, 0, 0))
    and_mask = bytes(size // 8 * size)
    hdr = struct.pack("<IiiHHIIiiII", 40, size, size * 2, 1, 32, 0,
                      len(xor) + len(and_mask), 0, 0, 0, 0)
    bmp = hdr + bytes(xor) + and_mask
    ico = struct.pack("<HHH", 0, 1, 1)
    ico += struct.pack("<BBBBHHII", size, size, 0, 0, 1, 32, len(bmp), 22)
    with open(path, "wb") as f:
        f.write(ico + bmp)


def prepare_tray_icon(preferred, cache_path):
    if preferred and os.path.isfile(preferred):
        return preferred
    try:
        _write_fallback_ico(cache_path)
        return cache_path
    except Exception:
        log("запасная иконка не сохранилась:\n" + traceback.format_exc())
        return None


def grab_screen_bgra():
    """Снимок всех мониторов сразу. Возвращает (ширина, высота, байты BGRA сверху вниз)."""
    x, y, w, h = virtual_screen()
    if w <= 0 or h <= 0:
        raise RuntimeError("не удалось определить размер экрана")
    hdc = _u32.GetDC(None)
    if not hdc:
        raise RuntimeError("GetDC не сработал")
    mem = _g32.CreateCompatibleDC(hdc)
    bmp = _g32.CreateCompatibleBitmap(hdc, w, h)
    old = _g32.SelectObject(mem, bmp)
    try:
        if not _g32.BitBlt(mem, 0, 0, w, h, hdc, x, y, SRCCOPY | CAPTUREBLT):
            raise RuntimeError("BitBlt не сработал")
        _g32.SelectObject(mem, old)   # bitmap не должен лежать в DC во время GetDIBits
        old = None
        bmi = BMIH()
        bmi.biSize = ctypes.sizeof(BMIH)
        bmi.biWidth, bmi.biHeight = w, -h   # отрицательная высота даёт строки сверху вниз
        bmi.biPlanes, bmi.biBitCount = 1, 32
        bmi.biCompression = 0
        buf = ctypes.create_string_buffer(w * h * 4)
        if not _g32.GetDIBits(mem, bmp, 0, h, buf, ctypes.byref(bmi), 0):
            raise RuntimeError("GetDIBits не сработал")
        return w, h, buf.raw
    finally:
        if old:
            _g32.SelectObject(mem, old)
        _g32.DeleteObject(bmp)
        _g32.DeleteDC(mem)
        _u32.ReleaseDC(None, hdc)


def save_png(path, w, h, bgra):
    """PNG своими руками: BGRA превращаем в RGB и жмём zlib. Pillow для этого не нужен."""
    raw = bytearray()
    stride = w * 4
    view = memoryview(bgra)
    for y in range(h):
        row = view[y * stride:(y + 1) * stride]
        rgb = bytearray(w * 3)
        rgb[0::3] = row[2::4]
        rgb[1::3] = row[1::4]
        rgb[2::3] = row[0::4]
        raw.append(0)      # фильтр строки: none
        raw += rgb

    def chunk(tag, data):
        return (struct.pack(">I", len(data)) + tag + data +
                struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF))

    with open(path, "wb") as f:
        f.write(b"\x89PNG\r\n\x1a\n")
        f.write(chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0)))
        f.write(chunk(b"IDAT", zlib.compress(bytes(raw), 6)))
        f.write(chunk(b"IEND", b""))


_BIN_OPS = {ast.Add: operator.add, ast.Sub: operator.sub, ast.Mult: operator.mul,
            ast.Div: operator.truediv, ast.Mod: operator.mod, ast.FloorDiv: operator.floordiv,
            ast.BitAnd: operator.and_, ast.BitOr: operator.or_, ast.BitXor: operator.xor,
            ast.LShift: operator.lshift, ast.RShift: operator.rshift}
_UNARY_OPS = {ast.UAdd: operator.pos, ast.USub: operator.neg, ast.Invert: operator.invert}
_CMP_OPS = {ast.Lt: operator.lt, ast.LtE: operator.le, ast.Gt: operator.gt,
            ast.GtE: operator.ge, ast.Eq: operator.eq, ast.NotEq: operator.ne}
_CALC_CONSTS = {"pi": math.pi, "e": math.e, "tau": math.tau,
                "inf": math.inf, "nan": math.nan}


def _sign(x):
    return (x > 0) - (x < 0)


def _frac(x):
    return x - int(x)


def _clamp(x, lo, hi):
    return max(lo, min(hi, x))


def _root(x, n=2):
    if x < 0 and int(n) % 2:
        return -((-x) ** (1.0 / n))
    return x ** (1.0 / n)


def _cbrt(x):
    return math.copysign(abs(x) ** (1.0 / 3), x)


def _log(x, base=None):
    return math.log(x) if base is None else math.log(x, base)


def _avg(*a):
    return sum(a) / len(a)


def _median(*a):
    s, n = sorted(a), len(a)
    return s[n // 2] if n % 2 else (s[n // 2 - 1] + s[n // 2]) / 2


def _stdev(*a):
    if len(a) < 2:
        return 0.0
    m = _avg(*a)
    return math.sqrt(sum((x - m) ** 2 for x in a) / (len(a) - 1))


def _pct(part, whole):
    return whole * part / 100.0


def _fact(n):
    if n > 2000:
        raise ValueError("factorial только до 2000")
    return math.factorial(int(n))


def _iif(cond, a, b):
    return a if cond else b


_CALC_FUNCS = {
    "abs": abs, "round": round, "int": int, "float": float,
    "min": min, "max": max, "sum": sum,
    "sqrt": math.sqrt, "cbrt": _cbrt, "root": _root, "pow": pow, "hypot": math.hypot,
    "exp": math.exp, "expm1": math.expm1, "log": _log, "log2": math.log2,
    "log10": math.log10, "log1p": math.log1p,
    "sin": math.sin, "cos": math.cos, "tan": math.tan,
    "asin": math.asin, "acos": math.acos, "atan": math.atan, "atan2": math.atan2,
    "sinh": math.sinh, "cosh": math.cosh, "tanh": math.tanh,
    "degrees": math.degrees, "radians": math.radians,
    "floor": math.floor, "ceil": math.ceil, "trunc": math.trunc,
    "frac": _frac, "sign": _sign, "clamp": _clamp,
    "fmod": math.fmod, "copysign": math.copysign, "isqrt": math.isqrt,
    "factorial": _fact, "gcd": math.gcd, "lcm": math.lcm,
    "comb": math.comb, "perm": math.perm,
    "avg": _avg, "mean": _avg, "median": _median, "stdev": _stdev,
    "pct": _pct, "iif": _iif,
    "rand": random.random, "randint": random.randint, "uniform": random.uniform,
}

# переводы: размерность -> множитель к базовой единице
_UNITS = {
    "mm": ("len", 0.001), "cm": ("len", 0.01), "m": ("len", 1.0), "km": ("len", 1000.0),
    "in": ("len", 0.0254), "ft": ("len", 0.3048), "yd": ("len", 0.9144), "mi": ("len", 1609.344),
    "mg": ("mass", 1e-6), "g": ("mass", 0.001), "kg": ("mass", 1.0), "t": ("mass", 1000.0),
    "oz": ("mass", 0.028349523125), "lb": ("mass", 0.45359237),
    "ms": ("time", 0.001), "s": ("time", 1.0), "min": ("time", 60.0),
    "h": ("time", 3600.0), "d": ("time", 86400.0), "w": ("time", 604800.0),
    "bit": ("data", 0.125), "b": ("data", 1.0), "kb": ("data", 1e3), "mb": ("data", 1e6),
    "gb": ("data", 1e9), "tb": ("data", 1e12),
    "kib": ("data", 1024.0), "mib": ("data", 1048576.0), "gib": ("data", 1073741824.0),
    "deg": ("angle", 1.0), "rad": ("angle", 180 / math.pi),
    "c": ("temp", 0), "f": ("temp", 0), "k": ("temp", 0),
}

_CONV_RE = re.compile(r"^(.+?)\s*(?:->|→|\bto\b|\bв\b)\s*([A-Za-z]+)$", re.IGNORECASE)


def calc_prepare(raw):
    """Причёсываем ввод: знаки, разделители тысяч, проценты."""
    s = raw.strip()
    s = (s.replace("×", "*").replace("÷", "/").replace("−", "-").replace("–", "-")
         .replace("^", "**").replace("π", "pi").replace("τ", "tau"))
    s = re.sub(r"√\s*\(", "sqrt(", s)
    s = re.sub(r"√\s*([\d.]+)", r"sqrt(\1)", s)
    s = re.sub(r"(?<=\d)[\s\u00A0](?=\d{3}(?!\d))", "", s)
    # запятую как десятичную точку принимаем только там, где нет списка аргументов
    if "(" not in s and s.count(",") == 1 and re.fullmatch(r"[\d\s.,+*/%-]+", s):
        s = s.replace(",", ".")
    s = re.sub(r"([\d.]+)\s*%\s*(?:of|от)\s*([\d.]+)", r"pct(\1,\2)", s, flags=re.IGNORECASE)
    m = re.fullmatch(r"(.+?)\s*([+-])\s*([\d.]+)\s*%", s)
    if m:
        base, op, p = m.groups()
        return f"({base}) {op} (({base})*{p}/100)"
    m = re.fullmatch(r"(.+?)\s*%", s)
    if m:
        return f"({m.group(1)})/100"
    return s.strip()


def calc(expr, variables=None):
    """Разбор через AST по белому списку: ни eval, ни доступа к чему-либо снаружи."""
    env = dict(_CALC_CONSTS)
    env.update(variables or {})
    node = ast.parse(expr, mode="eval")

    def ev(n):
        if isinstance(n, ast.Expression):
            return ev(n.body)
        if isinstance(n, ast.Constant):
            if isinstance(n.value, (int, float)):
                return n.value
            raise ValueError("только числа")
        if isinstance(n, ast.Name):
            if n.id in env:
                return env[n.id]
            raise ValueError(f"неизвестное имя '{n.id}'")
        if isinstance(n, ast.BinOp):
            if isinstance(n.op, ast.Pow):
                b, p = ev(n.left), ev(n.right)
                if abs(p) > 1000:
                    raise ValueError("степень больше 1000")
                r = b ** p
                if isinstance(r, int) and r.bit_length() > 4096:
                    raise ValueError("слишком длинное число")
                return r
            if type(n.op) in _BIN_OPS:
                return _BIN_OPS[type(n.op)](ev(n.left), ev(n.right))
        if isinstance(n, ast.UnaryOp) and type(n.op) in _UNARY_OPS:
            return _UNARY_OPS[type(n.op)](ev(n.operand))
        if isinstance(n, ast.Compare) and len(n.ops) == 1 and type(n.ops[0]) in _CMP_OPS:
            return _CMP_OPS[type(n.ops[0])](ev(n.left), ev(n.comparators[0]))
        if isinstance(n, ast.Call) and isinstance(n.func, ast.Name) and not n.keywords:
            f = _CALC_FUNCS.get(n.func.id)
            if f is None:
                raise ValueError(f"нет функции '{n.func.id}' — .calc funcs")
            return f(*[ev(a) for a in n.args])
        raise ValueError("выражение не поддерживается")

    return ev(node)


def calc_convert(raw, variables):
    """Обрабатывает '255 to hex' и '5 km to m'. None — значит это не перевод."""
    m = _CONV_RE.match(raw.strip())
    if not m:
        return None
    left, unit = m.group(1).strip(), m.group(2).lower()
    if unit in ("hex", "bin", "oct", "dec"):
        v = int(calc(calc_prepare(left), variables))
        return {"hex": hex(v), "bin": bin(v), "oct": oct(v), "dec": str(v)}[unit]
    m2 = re.fullmatch(r"(.+?)\s*([A-Za-z]+)", left)
    if not m2:
        return None
    src = m2.group(2).lower()
    if src not in _UNITS or unit not in _UNITS:
        return None
    val = calc(calc_prepare(m2.group(1)), variables)
    (k1, f1), (k2, f2) = _UNITS[src], _UNITS[unit]
    if k1 != k2:
        raise ValueError(f"{src} и {unit} — разные размерности")
    if k1 == "temp":
        c = {"c": val, "f": (val - 32) * 5 / 9, "k": val - 273.15}[src]
        return {"c": c, "f": c * 9 / 5 + 32, "k": c + 273.15}[unit]
    return val * f1 / f2


def _plain_num(v):
    if isinstance(v, bool):
        return "true" if v else "false"
    if isinstance(v, float) and v.is_integer():
        return str(int(v))
    return str(v)


def _fmt_num(v):
    if isinstance(v, bool):
        return "true" if v else "false"
    if isinstance(v, int):
        s = f"{v:,}".replace(",", " ") if abs(v) >= 10000 else str(v)
        extra = ""
        if 0 <= v <= 0xFFFFFFFF:
            extra = f"   {hex(v)} · {bin(v)}" if v <= 255 else f"   {hex(v)}"
        return s + extra
    if isinstance(v, float):
        if math.isnan(v) or math.isinf(v):
            return str(v)
        if v.is_integer():
            return _fmt_num(int(v))
        return f"{v:.12g}"
    return str(v)


SHELL_CATALOG = [
    {"key": "cmd", "title": "Командная строка Windows", "color": "#4ade80",
     "args": ["/c"], "encoding": "oem", "aliases": [], "candidates": [("cmd.exe", None)]},
    {"key": "ps", "title": "Windows PowerShell 5.1", "color": "#38bdf8",
     "args": ["-NoProfile", "-Command"], "encoding": "oem",
     "aliases": ["powershell", "ps5"], "candidates": [("powershell.exe", None)]},
    {"key": "pwsh", "title": "PowerShell 7", "color": "#60a5fa",
     "args": ["-NoProfile", "-Command"], "encoding": "utf-8",
     "aliases": ["pwsh7", "powershell7"], "fallback": "ps",
     "candidates": [("pwsh", None), (r"%ProgramFiles%\PowerShell\7\pwsh.exe", None),
                    (r"%LOCALAPPDATA%\Microsoft\powershell\pwsh.exe", None)],
     "install": "winget install Microsoft.PowerShell", "url": "https://aka.ms/powershell"},
    {"key": "bash", "title": "Bash (Git for Windows)", "color": "#facc15",
     "args": ["-c"], "aliases": ["gitbash"],
     "candidates": [(r"%ProgramFiles%\Git\bin\bash.exe", None),
                    (r"%LOCALAPPDATA%\Programs\Git\bin\bash.exe", None), ("bash", None)],
     "install": "winget install Git.Git", "url": "https://git-scm.com/download/win"},
    {"key": "sh", "title": "sh (Git for Windows)", "color": "#eab308",
     "args": ["-c"], "aliases": [],
     "candidates": [(r"%ProgramFiles%\Git\bin\sh.exe", None), ("sh", None)],
     "install": "winget install Git.Git", "url": "https://git-scm.com/download/win"},
    {"key": "wsl", "title": "WSL (Linux в Windows)", "color": "#fb923c",
     "args": ["bash", "-c"], "aliases": ["linux"], "candidates": [("wsl", None)],
     "install": "wsl --install -d Ubuntu", "url": "https://learn.microsoft.com/windows/wsl/install"},
    {"key": "node", "title": "Node.js", "color": "#a3e635",
     "args": ["-e"], "aliases": ["js", "nodejs"],
     "candidates": [("node", None), (r"%ProgramFiles%\nodejs\node.exe", None),
                    (r"%APPDATA%\nvm*\node.exe", None)],
     "install": "winget install OpenJS.NodeJS.LTS", "url": "https://nodejs.org"},
    {"key": "python", "title": "Python", "color": "#60a5fa",
     "args": ["-c"], "encoding": "utf-8", "aliases": ["py", "py3", "python3"],
     "candidates": [("python", None), ("python3", None),
                    (r"%LOCALAPPDATA%\Programs\Python\Python3*\python.exe", None),
                    (r"%ProgramFiles%\Python3*\python.exe", None), ("py", ["-3", "-c"])],
     "install": "winget install Python.Python.3.12", "url": "https://python.org/downloads"},
    {"key": "php", "title": "PHP", "color": "#c084fc", "args": ["-r"], "aliases": [],
     "candidates": [("php", None), (r"%SystemDrive%\php\php.exe", None)],
     "url": "https://windows.php.net/download"},
    {"key": "lua", "title": "Lua", "color": "#818cf8", "args": ["-e"], "aliases": [],
     "candidates": [("lua", None), ("lua54", None)], "url": "https://luabinaries.sourceforge.net"},
    {"key": "ruby", "title": "Ruby", "color": "#fb7185", "args": ["-e"], "aliases": [],
     "candidates": [("ruby", None), (r"%SystemDrive%\Ruby*\bin\ruby.exe", None)],
     "url": "https://rubyinstaller.org"},
    {"key": "perl", "title": "Perl", "color": "#2dd4bf", "args": ["-e"], "aliases": [],
     "candidates": [("perl", None), (r"%SystemDrive%\Strawberry\perl\bin\perl.exe", None)],
     "url": "https://strawberryperl.com"},
]

CATALOG_BY_KEY = {e["key"]: e for e in SHELL_CATALOG}
ALIAS_MAP = {a: e["key"] for e in SHELL_CATALOG for a in e.get("aliases", [])}


def canon_shell(key):
    key = (key or "").lower().strip()
    return ALIAS_MAP.get(key, key)


def is_store_stub(path):
    # заглушки из Microsoft Store весят ноль байт и только открывают магазин
    try:
        return os.path.getsize(path) == 0
    except OSError:
        return True


def resolve_candidate(spec):
    name, args_override = spec
    path = os.path.expandvars(os.path.expanduser(name))
    if any(ch in path for ch in "*?"):
        for match in sorted(glob.glob(path), reverse=True):
            if os.path.isfile(match) and not is_store_stub(match):
                return match, args_override
        return None, args_override
    if os.path.sep in path:
        if os.path.isfile(path) and not is_store_stub(path):
            return path, args_override
        return None, args_override
    found = which(path)
    if found and not is_store_stub(found):
        return found, args_override
    return None, args_override


def detect_shells():
    found = {}
    for entry in SHELL_CATALOG:
        for spec in entry["candidates"]:
            path, args_override = resolve_candidate(spec)
            if not path:
                continue
            info = {"exe": path, "args": list(args_override or entry["args"]),
                    "color": entry["color"], "title": entry["title"], "auto": True}
            if entry.get("encoding"):
                info["encoding"] = entry["encoding"]
            found[entry["key"]] = info
            break
    return found


def wsl_has_distro(exe):
    try:
        res = subprocess.run([exe, "-l", "-q"], capture_output=True, timeout=8,
                             creationflags=subprocess.CREATE_NO_WINDOW)
    except Exception:
        return True
    if res.returncode != 0:
        return False
    out = res.stdout or b""
    text = out.decode("utf-16-le", "ignore") if b"\x00" in out else out.decode(OEM_CP, "ignore")
    return bool([ln for ln in text.splitlines() if ln.strip()])


DEFAULT_CONFIG = {
    "alpha": 0.90,
    "bg_color": "#18181b", "output_bg_color": "#121214",
    "input_text_color": "#ffffff", "output_text_color": "#d4d4d8",
    "placeholder_color": "#9494a0", "admin_color": "#f87171", "accent_color": "#4ade80",
    "font_family": "Consolas", "input_font_size": 13, "output_font_size": 12,
    "width": 620, "collapsed_height": 46, "expanded_height": 320,
    "topmost": True, "auto_expand": True, "center_on_open": True,
    "start_hidden": False, "hide_on_focus_loss": False, "esc_collapses_first": True,
    "autoscroll": True, "hotkey_enabled": True, "hotkey_pause_fullscreen": True,
    "hotkey_chord_ms": 600, "shell_switch_info": "short", "shell_switch_expand": False,
    "shells_auto": True, "last_x": None, "last_y": None,
    "default_shell": "cmd", "work_dir": "", "command_timeout": 0,
    "max_output_lines": 5000, "history_size": 300, "output_encoding": "auto",
    "shells": {}, "aliases": {}, "bookmarks": {}, "bookmark_hits": {},
    "notify_seconds": 5, "ghost_hint": True,
    "clipboard_history": True, "copy_on_select": False,
    "auto_update_check": True, "update_last_check": 0, "update_declined": "",
    "web_engines": {
        "g": "https://www.google.com/search?q=",
        "yt": "https://www.youtube.com/results?search_query=",
        "w": "https://ru.wikipedia.org/w/index.php?search=",
        "gh": "https://github.com/search?q=",
        "so": "https://stackoverflow.com/search?q=",
        "maps": "https://www.google.com/maps/search/",
    },
}

COLOR_KEYS = ("bg_color", "output_bg_color", "input_text_color", "output_text_color",
              "placeholder_color", "admin_color", "accent_color")
BOOL_KEYS = ("topmost", "auto_expand", "center_on_open", "start_hidden", "hide_on_focus_loss",
             "esc_collapses_first", "autoscroll", "hotkey_enabled", "hotkey_pause_fullscreen",
             "shell_switch_expand", "shells_auto", "ghost_hint",
             "clipboard_history", "copy_on_select", "auto_update_check")
INT_LIMITS = {"width": (360, 3000), "collapsed_height": (36, 120), "expanded_height": (140, 2000),
              "input_font_size": (8, 32), "output_font_size": (8, 32),
              "command_timeout": (0, 3600), "max_output_lines": (200, 100000),
              "history_size": (20, 5000), "hotkey_chord_ms": (80, 3000),
              "notify_seconds": (0, 3600)}
SWITCH_INFO_LABELS = {"off": "ничего", "short": "кратко (строка)", "full": "полно (как .shells)"}


def normalize_commands(cfg):
    for key in ("aliases", "bookmarks", "web_engines"):
        raw = cfg.get(key)
        clean = {}
        if isinstance(raw, dict):
            for name, value in raw.items():
                if not isinstance(name, str) or not isinstance(value, str):
                    continue
                name, value = name.strip().lower(), value.strip()
                if name and value and not name.startswith(".") and " " not in name:
                    clean[name] = value
        cfg[key] = clean
    return cfg


def normalize_config(raw):
    base = json.loads(json.dumps(DEFAULT_CONFIG))
    if not isinstance(raw, dict):
        return normalize_commands(base)
    clean = {}
    for k, v in raw.items():
        if isinstance(k, str):
            clean[k.strip()] = v.strip() if isinstance(v, str) else v
    for key in COLOR_KEYS:
        val = clean.get(key, base[key])
        base[key] = val if isinstance(val, str) and re.fullmatch(r"#[0-9a-fA-F]{6}", val) else base[key]
    # старый цвет подсказок давал контраст 3.7:1 — поднимаем до читаемых 5.9:1
    if base["placeholder_color"].lower() == "#71717a":
        base["placeholder_color"] = "#9494a0"
    for key in BOOL_KEYS:
        if key in clean:
            base[key] = bool(clean[key])
    for key, (lo, hi) in INT_LIMITS.items():
        if key in clean:
            try:
                base[key] = max(lo, min(hi, int(clean[key])))
            except (TypeError, ValueError):
                pass
    if "alpha" in clean:
        try:
            base["alpha"] = round(max(0.20, min(1.0, float(clean["alpha"]))), 2)
        except (TypeError, ValueError):
            pass
    for key in ("font_family", "default_shell", "work_dir", "output_encoding",
                "shell_switch_info", "update_declined"):
        if isinstance(clean.get(key), str):
            base[key] = clean[key]
    try:
        base["update_last_check"] = max(0.0, float(clean.get("update_last_check", 0)))
    except (TypeError, ValueError):
        base["update_last_check"] = 0.0
    base["default_shell"] = (base["default_shell"] or "cmd").lower().strip()
    if base["output_encoding"] not in ("auto", "oem", "utf-8", "cp866", "cp1251"):
        base["output_encoding"] = "auto"
    if base["shell_switch_info"] not in SWITCH_INFO_LABELS:
        base["shell_switch_info"] = "short"
    for key in ("last_x", "last_y"):
        try:
            base[key] = int(clean[key]) if clean.get(key) is not None else None
        except (TypeError, ValueError):
            base[key] = None
    for key in ("aliases", "bookmarks", "web_engines"):
        if isinstance(clean.get(key), dict):
            base[key] = clean[key]
    hits = clean.get("bookmark_hits")
    if isinstance(hits, dict):
        good = {}
        for k, v in hits.items():
            if isinstance(k, str):
                try:
                    good[k.strip().lower()] = max(0, int(v))
                except (TypeError, ValueError):
                    pass
        base["bookmark_hits"] = good
    shells = clean.get("shells")
    if isinstance(shells, dict):
        result = {}
        for name, info in shells.items():
            if not isinstance(name, str) or not isinstance(info, dict):
                continue
            name = name.strip().lower()
            exe = str(info.get("exe", name)).strip()
            if not name or not exe:
                continue
            args = info.get("args", ["-c"])
            if isinstance(args, str):
                args = args.split()
            args = [str(a).strip() for a in args] if isinstance(args, list) else ["-c"]
            color = info.get("color", "#e879f9")
            if not isinstance(color, str) or not re.fullmatch(r"#[0-9a-fA-F]{6}", color):
                color = "#e879f9"
            item = {"exe": exe, "args": args, "color": color}
            for opt in ("encoding", "cwd", "title"):
                if info.get(opt):
                    item[opt] = str(info[opt]).strip()
            result[name] = item
        base["shells"] = result
    return normalize_commands(base)


def migrate_old_shells(cfg, raw):
    # в ранних версиях все оболочки лежали в конфиге; теперь они находятся сами
    if "shells_auto" in raw:
        return cfg
    kept = {}
    for name, info in cfg.get("shells", {}).items():
        entry = CATALOG_BY_KEY.get(name)
        if entry is None:
            kept[name] = info
            continue
        exe = str(info.get("exe", "")).lower()
        standard = [c[0].lower() for c in entry["candidates"]] + [entry["key"]]
        if exe in standard and list(info.get("args", [])) == list(entry["args"]):
            continue
        kept[name] = info
    cfg["shells"] = kept
    cfg["shells_auto"] = True
    log(f"конфиг: старый список оболочек перенесён, своих осталось {len(kept)}")
    return cfg


def decode_bytes(raw, preferred):
    for enc in (preferred, "utf-8", OEM_CP, "cp1251"):
        if not enc:
            continue
        try:
            return raw.decode(enc)
        except (UnicodeDecodeError, LookupError):
            continue
    return raw.decode("utf-8", errors="replace")


HELP_GROUPS = ("Оболочки", "Ввод и история", "Папки", "Вывод и копирование",
               "Калькулятор", "Утилиты", "Веб", "Данные и обновления", "Плагины", "Прочее")

HELP = {
    ".shells": ("Оболочки", ".shells | .list | .",
                "Все найденные оболочки: путь, аргументы, кодировка. Ниже — чего нет в системе и как поставить.",
                (".shells",)),
    ".rescan": ("Оболочки", ".rescan | .scan",
                "Пересканировать систему после установки Python/Node/Git. Перезапуск не нужен.",
                (".rescan",)),
    ".имя": ("Оболочки", ".cmd .ps .pwsh .bash .sh .wsl .node .py .php .lua .ruby .perl",
             "Переключить оболочку. Псевдонимы: .powershell, .gitbash, .linux, .js, .py3. Ctrl+Tab — следующая, ПКМ по имени — меню.",
             (".py", ".bash", ".ps")),
    "!!": ("Ввод и история", "!! | !подстрока",
           "Повтор последней команды или последней, содержащей подстроку.",
           ("!!", "!git")),
    ".history": ("Ввод и история", ".history",
                 "Последние 50 команд. Стрелки листают историю, Ctrl+R ищет по ней.",
                 (".history",)),
    ".alias": ("Ввод и история", ".alias [add имя команда] | .alias del имя",
               "Алиасы. {args} — аргументы, {cwd} — текущая папка. Без аргумента — список. "
               "Имя алиаса перебивает веб-движок с тем же именем, поэтому для git лучше gg, а не g.",
               (".alias add gg git {args}", ".alias add ll dir /w", ".alias del gg")),
    ".mark": ("Ввод и история", ".mark имя",
              "Запомнить текущую папку под коротким именем.",
              (".mark work",)),
    ".marks": ("Ввод и история", ".marks",
               "Список закладок с числом переходов.",
               (".marks",)),
    ".j": ("Ввод и история", ".j имя | .jump имя",
           "Прыгнуть в закладку. Без аргумента — самые частые папки. Tab дополняет имена.",
           (".j work", ".j")),
    "cd": ("Папки", "cd путь | .cd путь | .. | ... | cd -",
           "Сменить папку, она запоминается между запусками. .. — вверх, ... — на два уровня, cd - — назад.",
           ("cd C:\\Projects", "..", "cd -")),
    ".pwd": ("Папки", ".pwd", "Показать текущую папку.", (".pwd",)),
    ".open": ("Папки", ".open [путь] | .o [путь]",
              "Открыть папку или файл тем, чем откроет Windows. Без аргумента — текущая папка.",
              (".open", ".open report.xlsx")),
    ".data": ("Папки", ".data",
              "Открыть папку данных: конфиг, история, лог, заметки, скриншоты, плагины, загрузки обновлений.",
              (".data",)),
    ".clear": ("Вывод и копирование", ".clear | cls | clear", "Очистить вывод.", (".clear",)),
    ".log": ("Вывод и копирование", ".log | .out",
             "Свернуть или развернуть панель вывода. Кнопка ▼/▲ делает то же.",
             (".log",)),
    ".grep": ("Вывод и копирование", ".grep текст | .find текст",
              "Фильтр по текущему выводу без учёта регистра, последние 200 совпадений.",
              (".grep error",)),
    ".copy": ("Вывод и копирование", ".copy [sel|last|cmd|N]",
              "Без аргумента — весь вывод, sel — выделенное, last — вывод последней команды, cmd — сама команда, N — последние N строк. В выводе работает обычный Ctrl+C.",
              (".copy last", ".copy 20", ".copy cmd")),
    ".save": ("Вывод и копирование", ".save [файл]",
              "Сохранить вывод в текст. По умолчанию ghostrun_output.txt в текущей папке.",
              (".save log.txt",)),
    ".scroll": ("Вывод и копирование", ".scroll", "Автопрокрутка вывода вкл/выкл.", (".scroll",)),
    ".center": ("Вывод и копирование", ".center",
                "Вернуть окно в центр экрана и забыть сохранённую позицию.",
                (".center",)),
    "=": ("Калькулятор", "= выражение",
          "Считает и копирует результат в буфер. Проценты, переводы единиц и систем счисления, переменные. Подробно: .help calc",
          ("= 2+2*10", "= 200 + 15%", "= 255 to hex", "= x := 5; x*3")),
    ".calc": ("Калькулятор", ".calc выражение | funcs | vars | clear | help",
              "То же, что =. funcs — список функций, vars — переменные, clear — сбросить их.",
              (".calc sqrt(2)*pi", ".calc funcs")),
    ".shot": ("Утилиты", ".shot [open]",
              "Скриншот всех мониторов в PNG внутри папки данных. open — сразу открыть папку.",
              (".shot", ".shot open")),
    ".pick": ("Утилиты", ".pick [секунды]",
              "Пипетка: цвет пикселя под курсором в HEX в буфер. С задержкой успеешь навести курсор.",
              (".pick 3",)),
    ".timer": ("Утилиты", ".timer 5m текст | .timer list | .timer stop N",
               "Таймер с уведомлением в трей. Единицы: s/с, m/м, h/ч, без буквы — минуты. .timers — список.",
               (".timer 25m перерыв", ".timer 90s", ".timer stop 2")),
    ".note": ("Утилиты", ".note [текст]",
              "Без текста — последние 10 заметок, с текстом — добавить с датой. Лежат в notes.txt в папке данных.",
              (".note купить молоко", ".note")),
    ".notes": ("Утилиты", ".notes", "Открыть файл заметок в редакторе по умолчанию.", (".notes",)),
    ".clip": ("Утилиты", ".clip [N|clear]",
              "История буфера обмена, до 30 записей, только в памяти. N — вернуть запись в буфер.",
              (".clip", ".clip 3", ".clip clear")),
    ".sys": ("Утилиты", ".sys",
             "ОС, uptime, память, диск, процессор, текущая оболочка и папки.",
             (".sys",)),
    ".pin": ("Утилиты", ".pin", "Переключить: скрывать ли окно при потере фокуса.", (".pin",)),
    ".lock": ("Утилиты", ".lock", "Заблокировать рабочую станцию.", (".lock",)),
    ".monoff": ("Утилиты", ".monoff", "Погасить монитор, движение мыши вернёт его.", (".monoff",)),
    "web": ("Веб", "g запрос | yt | w | gh | so | maps",
            "Открыть браузер с поиском. Движки правятся в .cfg → Команды. Алиас с тем же именем имеет приоритет.",
            ("g python ast", "yt lofi", "w Байкал")),
    ".cfg": ("Данные и обновления", ".cfg | .settings | .config",
             "Окно настроек: вид, окно, выполнение, команды, оболочки, обновления. Там же перенос папки данных.",
             (".cfg",)),
    ".update": ("Данные и обновления", ".update | .update auto on | .update auto off",
                "Проверить обновления прямо сейчас. auto on/off — фоновая проверка при запуске, не чаще раза в сутки.",
                (".update", ".update auto off")),
    ".restart": ("Данные и обновления", ".restart | .re",
                 "Перезапустить без прав администратора: окно закроется и откроется снова, "
                 "оболочка и папка сохранятся. То же — пунктом «Перезапустить» в трее.",
                 (".restart", ".re")),
    ".autostart": ("Данные и обновления", ".autostart [on|off]",
                   "Автозапуск вместе с Windows через ключ в HKCU. Без аргумента — текущее состояние.",
                   (".autostart on", ".autostart off")),
    ".admin": ("Данные и обновления", ".admin | Ctrl+Shift+Enter",
               "Перезапустить от администратора. Ctrl+Shift+Enter на набранной команде — выполнить её после перезапуска.",
               (".admin",)),
    ".kill": ("Данные и обновления", ".kill | .stop | ■ | Ctrl+Shift+K",
              "Прервать текущую команду вместе с дочерними процессами.",
              (".kill",)),
    ".hide": ("Данные и обновления", ".hide", "Спрятать в трей, вернуть — ] + \\ или клик по иконке.", (".hide",)),
    ".exit": ("Данные и обновления", ".exit | .quit",
              "Выйти: сохранить конфиг и историю, снять иконку трея.",
              (".exit",)),
    ".plugins": ("Плагины", ".plugins [reload]",
                 "Список своих команд из папки данных\\plugins. reload — перечитать файлы без перезапуска.",
                 (".plugins", ".plugins reload")),
    ".help": ("Прочее", ".help [команда|all|keys|calc] | .?",
              "Оглавление, карточка команды, полный дамп, горячие клавиши, справочник калькулятора.",
              (".help shot", ".help keys", ".help all")),
    ".keys": ("Прочее", ".keys", "Шпаргалка по горячим клавишам.", (".keys",)),
    ".about": ("Прочее", ".about | .version",
               "Версия, сборка, пути, зависимости, лицензия, что с сетью и приватностью.",
               (".about",)),
}

HELP_KEYS = (
    ("] + \\", "показать / спрятать, в полноэкранных молчит"),
    ("Enter", "выполнить"),
    ("Ctrl+Shift+Enter", "выполнить от администратора"),
    ("↑ / ↓", "история команд"),
    ("Ctrl+R", "живой поиск по истории"),
    ("Tab", "дополнение: пути, .команды, алиасы, закладки"),
    ("→ / Ctrl+E", "принять серую подсказку из истории"),
    ("Ctrl+Tab", "следующая оболочка"),
    ("Ctrl+C в выводе", "копировать выделенное, иначе последний вывод"),
    ("Ctrl+A в выводе", "выделить всё"),
    ("ПКМ в выводе", "меню: копировать, найти, сохранить, очистить"),
    ("Ctrl+Shift+C", "копировать из любого места"),
    ("Ctrl+Shift+K", "прервать команду"),
    ("Ctrl+L / Ctrl+U", "очистить строку ввода"),
    ("Ctrl+Backspace", "удалить слово назад"),
    ("Ctrl+колесо", "прозрачность окна"),
    ("Esc", "свернуть вывод, затем спрятать"),
    ("ПКМ по имени оболочки", "меню оболочек"),
    ("тянуть панель", "двигать окно, ◢ — менять размер"),
)

HELP_CALC = """
Калькулятор: всё после '=' считается и копируется в буфер.

Операторы:   + - * / // % **   ^ (степень)   & | ~ << >>   > < >= <= == !=
Литералы:    42   3.14   .5   1e6   0xff   0b1010   0o777   1_000_000   1 000 000
Замены:      × ÷ − √ π τ        2,5 (если в выражении нет скобок)
Цепочки:     = 2+2 ; ans*33 ; ans*10

Проценты:    = 20% от 500      -> 100     (или 20% of 500)
             = 200 + 15%       -> 230     (процент от того, что слева)
             = 200 - 15%       -> 170
             = 50%             -> 0.5

Системы:     = 255 to hex      -> 0xff    (bin / oct / dec тоже)
Единицы:     = 5 km to m       = 100 c to f    = 1 gb to mib    = 90 min to h
             длина mm cm m km in ft yd mi · масса mg g kg t oz lb
             время ms s min h d w · данные bit b kb mb gb tb kib mib gib
             температура c f k · углы deg rad

Переменные:  = x := 5          присвоить
             = x*2 + 1         использовать
             = ans             результат предыдущего вычисления
             .calc vars / .calc clear

Функции:     sqrt cbrt root pow hypot exp log log2 log10 log1p
             sin cos tan asin acos atan atan2 sinh cosh tanh degrees radians
             abs round int floor ceil trunc frac sign clamp fmod copysign
             min max sum avg mean median stdev isqrt factorial gcd lcm comb perm
             pct(часть, целое)  iif(условие, a, b)  rand randint uniform
Константы:   pi e tau inf nan
Список:      .calc funcs

Разбор идёт через AST по белому списку: ни eval, ни доступа к файлам,
процессам и сети. Степень ограничена 1000, factorial — 2000.
"""

_VER_RE = re.compile(
    r"^v?(\d+)(?:\.(\d+))?(?:\.(\d+))?(?:[.-]?(alpha|beta|rc|pre|preview)[.-]?(\d+)?)?$",
    re.IGNORECASE)
_PRE_STAGE = {"alpha": 0, "beta": 1, "pre": 1, "preview": 1, "rc": 2}


def parse_version(tag):
    """v1.2.3 -> (1,2,3,3,0). Последний разряд 3 означает релиз, у beta/rc он меньше."""
    m = _VER_RE.match((tag or "").strip())
    if not m:
        return None
    major, minor, patch = int(m.group(1)), int(m.group(2) or 0), int(m.group(3) or 0)
    pre = (m.group(4) or "").lower()
    stage = _PRE_STAGE.get(pre, 3)
    return major, minor, patch, stage, int(m.group(5) or 0)


def version_newer(candidate, current):
    a, b = parse_version(candidate), parse_version(current)
    if a is None or b is None:
        return False
    return a > b


def human_size(n):
    n = float(n or 0)
    for unit in ("Б", "КБ", "МБ", "ГБ"):
        if n < 1024:
            return f"{n:.0f} {unit}" if unit == "Б" else f"{n:.1f} {unit}"
        n /= 1024.0
    return f"{n:.1f} ТБ"


def fetch_latest_release(timeout=12):
    """GitHub /releases/latest сам отсекает черновики и предрелизы."""
    if not update_configured():
        raise RuntimeError("репозиторий не настроен в UPDATE_REPO")
    status, raw = http_get(
        UPDATE_API, timeout=timeout, limit=2 * 1024 * 1024,
        headers="Accept: application/vnd.github+json\r\nX-GitHub-Api-Version: 2022-11-28\r\n")
    if status == 404:
        raise RuntimeError("релизов нет или репозиторий приватный")
    if status == 403:
        raise RuntimeError("GitHub ограничил частоту запросов, попробуй через час")
    if status != 200:
        raise RuntimeError(f"GitHub ответил кодом {status}")
    try:
        data = json.loads(raw.decode("utf-8", "replace"))
    except Exception:
        raise RuntimeError("GitHub вернул непонятный ответ")
    tag = str(data.get("tag_name") or "").strip()
    if parse_version(tag) is None:
        raise RuntimeError(f"не разобрал версию релиза: '{tag}'")
    exe_url, exe_size, sha_url = "", 0, ""
    for asset in data.get("assets") or []:
        name = str(asset.get("name") or "")
        low = name.lower()
        if low == UPDATE_ASSET.lower():
            exe_url = asset.get("browser_download_url") or ""
            exe_size = int(asset.get("size") or 0)
        elif low == (UPDATE_ASSET + ".sha256").lower():
            sha_url = asset.get("browser_download_url") or ""
    if not exe_url:
        raise RuntimeError(f"в релизе {tag} нет файла {UPDATE_ASSET}")
    return {
        "version": tag.lstrip("vV"),
        "tag": tag,
        "name": str(data.get("name") or tag),
        "body": str(data.get("body") or "").strip(),
        "published": str(data.get("published_at") or "")[:10],
        "page": data.get("html_url") or (APP_URL + "/releases/latest"),
        "exe_url": exe_url,
        "exe_size": exe_size,
        "sha_url": sha_url,
    }


def download_update(rel, on_progress=None, should_cancel=None):
    status, body = http_get(rel["exe_url"], timeout=30, limit=200 * 1024 * 1024,
                            on_progress=on_progress, should_cancel=should_cancel)
    if status != 200:
        raise RuntimeError(f"скачивание не удалось, HTTP {status}")
    if len(body) < 512 * 1024:
        raise RuntimeError("файл подозрительно маленький, это не сборка")
    if body[:2] != b"MZ":
        raise RuntimeError("скачался не exe: нет заголовка MZ")
    path = os.path.join(get_updates_dir(), f"GhostRun-{rel['version']}.exe")
    tmp = path + ".part"
    with open(tmp, "wb") as f:
        f.write(body)
    os.replace(tmp, path)
    return path


def fetch_expected_sha(rel):
    if not rel.get("sha_url"):
        return None
    try:
        status, raw = http_get(rel["sha_url"], timeout=15, limit=64 * 1024)
        if status != 200:
            return None
        m = re.search(r"\b([0-9a-fA-F]{64})\b", raw.decode("utf-8", "replace"))
        return m.group(1).lower() if m else None
    except Exception:
        return None


def verify_update(path, expected):
    actual = sha256_file(path)
    if actual is None:
        return "nohash"
    if not expected:
        return "nosum"
    if actual.lower() != expected.lower():
        try:
            os.remove(path)
        except OSError:
            pass
        raise RuntimeError("контрольная сумма не совпала: файл битый или подменён")
    return "ok"


_k32.GetShortPathNameW.argtypes = [ctypes.c_wchar_p, ctypes.c_wchar_p, ctypes.c_ulong]
_k32.GetShortPathNameW.restype = ctypes.c_ulong


def short_path(path):
    """Короткое имя 8.3 — чтобы в .bat не попали кириллица и пробелы."""
    try:
        buf = ctypes.create_unicode_buffer(32768)
        n = _k32.GetShortPathNameW(path, buf, len(buf))
        if n and n < len(buf):
            return buf.value
    except Exception:
        pass
    return path


def _bat_safe(path):
    if os.path.exists(path):
        return short_path(path)
    parent = os.path.dirname(path)
    if os.path.isdir(parent):
        return os.path.join(short_path(parent), os.path.basename(path))
    return path


def apply_update(new_exe, restart_hidden=False):
    """Подменить работающий exe нельзя, поэтому это делает внешний .bat после нашего выхода."""
    if not FROZEN:
        raise RuntimeError("обновление работает только у собранного exe")
    target = sys.executable
    target_dir = os.path.dirname(target)
    backup_dir = os.path.join(get_updates_dir(), "backup")
    os.makedirs(backup_dir, exist_ok=True)
    backup = os.path.join(backup_dir, f"GhostRun-{__version__}.exe")
    log_path = os.path.join(get_updates_dir(), "apply.log")
    bat_dir = os.getenv("TEMP") or get_updates_dir()
    bat = os.path.join(bat_dir, f"ghostrun_update_{os.getpid()}.bat")
    t_new, t_dst = _bat_safe(new_exe), _bat_safe(target)
    t_bak, t_log = _bat_safe(backup), _bat_safe(log_path)
    args = "--updated-from " + __version__ + (" --hidden" if restart_hidden else "")
    # tasklist ждёт именно наш PID: иначе новая копия упрётся в мьютекс старой
    lines = [
        "@echo off",
        "setlocal",
        f'set "LOG={t_log}"',
        'echo update start %DATE% %TIME% > "%LOG%"',
        "set /a WAIT=0",
        ":waitpid",
        f'tasklist /fi "PID eq {os.getpid()}" /nh 2>nul | findstr /i "{os.getpid()}" >nul',
        "if errorlevel 1 goto backup",
        "set /a WAIT+=1",
        "if %WAIT% GEQ 60 goto backup",
        "ping -n 2 127.0.0.1 >nul",
        "goto waitpid",
        ":backup",
        f'copy /y "{t_dst}" "{t_bak}" >> "%LOG%" 2>&1',
        "set /a TRY=0",
        ":copytry",
        f'copy /y "{t_new}" "{t_dst}" >> "%LOG%" 2>&1',
        "if not errorlevel 1 goto copied",
        "set /a TRY+=1",
        "if %TRY% GEQ 20 goto failed",
        "ping -n 2 127.0.0.1 >nul",
        "goto copytry",
        ":copied",
        'echo replaced ok >> "%LOG%"',
        f'del /f /q "{t_new}" >nul 2>nul',
        'set "_PYI_PARENT_PROCESS_LEVEL="',
        'set "_PYI_SPLASH_IPC="',
        f'runas /trustlevel:0x20000 "\\"{t_dst}\\" {args}" >nul 2>&1',
        f'if errorlevel 1 start "" "{t_dst}" {args}',
        "goto finish",
        ":failed",
        'echo replace FAILED >> "%LOG%"',
        f'start "" "{t_dst}"',
        ":finish",
        'del /f /q "%~f0" >nul 2>nul',
    ]
    text = "\r\n".join(lines) + "\r\n"
    if all(ord(c) < 128 for c in text):
        with open(bat, "w", encoding="ascii", newline="") as f:
            f.write(text)
    else:
        # короткие имена не получились, значит путь с не-ASCII: отдаём bat в UTF-8
        text = text.replace("@echo off", "@echo off\r\nchcp 65001 >nul", 1)
        with open(bat, "w", encoding="utf-8", newline="") as f:
            f.write(text)
    log(f"обновление: bat={bat}, цель={target}")
    if dir_writable(target_dir):
        subprocess.Popen(["cmd.exe", "/c", bat], creationflags=subprocess.CREATE_NO_WINDOW,
                         close_fds=True)
    else:
        # exe лежит в защищённой папке — поднимаем только установщик, не всё приложение
        res = _s32.ShellExecuteW(None, "runas", "cmd.exe", f'/c "{bat}"', None, 0)
        if res <= 32:
            raise RuntimeError("установщик не запущен: нет прав на папку с exe")
    return bat


def cleanup_updates(current_version=None):
    folder = get_updates_dir()
    removed = 0
    try:
        names = os.listdir(folder)
    except OSError:
        return 0
    for name in names:
        path = os.path.join(folder, name)
        if not os.path.isfile(path):
            continue
        junk = name.endswith(".part")
        if name.lower().endswith(".exe") and current_version and current_version not in name:
            junk = True
        if junk:
            try:
                os.remove(path)
                removed += 1
            except OSError:
                pass
    backup = os.path.join(folder, "backup")
    if os.path.isdir(backup):
        try:
            files = sorted((os.path.join(backup, n) for n in os.listdir(backup)),
                           key=os.path.getmtime, reverse=True)
        except OSError:
            files = []
        for path in files[2:]:
            try:
                os.remove(path)
            except OSError:
                pass
    return removed


class WinTray:
    def __init__(self, tooltip, icon_path, on_toggle, on_command):
        self.tooltip = (tooltip or APP_NAME)[:127]
        self.icon_path = icon_path
        self.on_toggle = on_toggle
        self.on_command = on_command
        self.hwnd = None
        self.hicon = None
        self.ok = False
        self._added = False
        self._thread = None
        self._ready = threading.Event()
        self._menu_spec = []
        self._lock = threading.Lock()
        self._id_map = {}
        self._id_counter = 1000
        self._proc_ref = WNDPROC(self._wndproc)
        self._taskbar_msg = _u32.RegisterWindowMessageW("TaskbarCreated")
        self._class_name = "GhostRunTrayWndClass"

    def start(self):
        self._thread = threading.Thread(target=self._run, daemon=True, name="gh-tray")
        self._thread.start()
        self._ready.wait(4.0)
        return self.ok

    def stop(self):
        if self.hwnd:
            _u32.PostMessageW(self.hwnd, WM_CLOSE, 0, 0)
        if self._thread is not None:
            self._thread.join(timeout=2.0)

    def set_tooltip(self, text):
        text = (text or APP_NAME)[:127]
        if text == self.tooltip:
            return
        self.tooltip = text
        if self.hwnd and self._added:
            _u32.PostMessageW(self.hwnd, WM_APP_UPDATE, 0, 0)

    def set_menu(self, spec):
        with self._lock:
            self._menu_spec = list(spec)

    def balloon(self, title, text):
        if not (self.hwnd and self._added):
            return
        nid = self._nid()
        nid.uFlags = NIF_INFO
        nid.szInfoTitle = title[:63]
        nid.szInfo = text[:255]
        nid.dwFlags = NIIF_INFO
        nid.uVersion = 0
        _s32.Shell_NotifyIconW(NIM_MODIFY, ctypes.byref(nid))

    def _run(self):
        try:
            hinst = _k32.GetModuleHandleW(None)
            wc = WNDCLASSEXW()
            wc.cbSize = ctypes.sizeof(WNDCLASSEXW)
            wc.lpfnWndProc = self._proc_ref
            wc.hInstance = hinst
            wc.lpszClassName = self._class_name
            atom = _u32.RegisterClassExW(ctypes.byref(wc))
            if not atom and ctypes.get_last_error() != ERROR_CLASS_ALREADY_EXISTS:
                log("трей: RegisterClassExW провалился, код %s" % ctypes.get_last_error())
                return
            self.hwnd = _u32.CreateWindowExW(0, self._class_name, "GhostRun tray", 0,
                                             0, 0, 0, 0, None, None, hinst, None)
            if not self.hwnd:
                log("трей: CreateWindowExW провалился, код %s" % ctypes.get_last_error())
                return
            self._add_icon()
            self.ok = self._added
            self._ready.set()   # иначе start() ждёт все 4 секунды впустую
            log(f"трей: окно={self.hwnd}, иконка добавлена={self._added}")
            msg = MSG()
            while True:
                res = _u32.GetMessageW(ctypes.byref(msg), None, 0, 0)
                if res in (0, -1):
                    break
                _u32.TranslateMessage(ctypes.byref(msg))
                _u32.DispatchMessageW(ctypes.byref(msg))
        except Exception:
            log("трей: поток упал\n" + traceback.format_exc())
        finally:
            self._remove_icon()
            if self.hwnd:
                _u32.DestroyWindow(self.hwnd)
                self.hwnd = None
            self.ok = False
            self._ready.set()
            log("трей: поток завершён")

    def _load_icon(self):
        if self.hicon:
            _u32.DestroyIcon(self.hicon)
            self.hicon = None
        cx = _u32.GetSystemMetrics(SM_CXSMICON) or 16
        cy = _u32.GetSystemMetrics(SM_CYSMICON) or 16
        if self.icon_path and os.path.isfile(self.icon_path):
            self.hicon = _u32.LoadImageW(None, self.icon_path, IMAGE_ICON, cx, cy, LR_LOADFROMFILE)
        if not self.hicon:
            log("трей: LoadImageW не дал иконку, код %s" % ctypes.get_last_error())

    def _nid(self):
        nid = NOTIFYICONDATAW()
        nid.cbSize = ctypes.sizeof(NOTIFYICONDATAW)
        nid.hWnd = self.hwnd
        nid.uID = 1
        nid.uFlags = NIF_MESSAGE | NIF_TIP | (NIF_ICON if self.hicon else 0)
        nid.uCallbackMessage = WM_TRAYICON
        nid.hIcon = self.hicon
        nid.szTip = self.tooltip
        return nid

    def _add_icon(self):
        self._load_icon()
        nid = self._nid()
        for _ in range(5):
            if _s32.Shell_NotifyIconW(NIM_ADD, ctypes.byref(nid)):
                self._added = True
                return
            time.sleep(0.3)
        log("трей: NIM_ADD провалился, код %s" % ctypes.get_last_error())

    def _modify_icon(self):
        if self._added:
            _s32.Shell_NotifyIconW(NIM_MODIFY, ctypes.byref(self._nid()))

    def _remove_icon(self):
        if self._added and self.hwnd:
            _s32.Shell_NotifyIconW(NIM_DELETE, ctypes.byref(self._nid()))
            self._added = False
        if self.hicon:
            _u32.DestroyIcon(self.hicon)
            self.hicon = None

    def _build_menu(self, spec):
        hmenu = _u32.CreatePopupMenu()
        for entry in spec:
            if entry[0] == "sep":
                _u32.AppendMenuW(hmenu, MF_SEPARATOR, 0, None)
            elif entry[0] == "popup":
                sub = self._build_menu(entry[2])
                _u32.AppendMenuW(hmenu, MF_POPUP, sub, entry[1])
            else:
                _, key, label, checked, enabled = entry
                flags = MF_STRING | (MF_CHECKED if checked else 0) | (0 if enabled else MF_GRAYED)
                self._id_counter += 1
                self._id_map[self._id_counter] = key
                _u32.AppendMenuW(hmenu, flags, self._id_counter, label)
        return hmenu

    def _show_menu(self):
        with self._lock:
            spec = list(self._menu_spec)
        self._id_map = {}
        self._id_counter = 1000
        hmenu = self._build_menu(spec)
        pt = POINT()
        _u32.GetCursorPos(ctypes.byref(pt))
        _u32.SetForegroundWindow(self.hwnd)
        cmd = _u32.TrackPopupMenuEx(hmenu, TPM_RIGHTBUTTON | TPM_RETURNCMD,
                                    pt.x, pt.y, self.hwnd, None)
        _u32.PostMessageW(self.hwnd, WM_NULL, 0, 0)
        _u32.DestroyMenu(hmenu)
        key = self._id_map.get(cmd)
        if key:
            self.on_command(key)

    def _wndproc(self, hwnd, msg, wparam, lparam):
        try:
            if msg == WM_TRAYICON:
                event = lparam & 0xFFFF
                if event in (WM_LBUTTONUP, WM_LBUTTONDBLCLK):
                    self.on_toggle()
                    return 0
                if event == WM_RBUTTONUP:
                    self._show_menu()
                    return 0
            elif msg == WM_APP_UPDATE:
                self._modify_icon()
                return 0
            elif msg == WM_DPICHANGED:
                self._load_icon()
                self._modify_icon()
                return 0
            elif msg == self._taskbar_msg:
                log("трей: проводник перезапустился, возвращаю иконку")
                self._added = False
                self._add_icon()
                return 0
            elif msg == WM_CLOSE:
                _u32.DestroyWindow(hwnd)
                return 0
            elif msg == WM_DESTROY:
                self._remove_icon()
                _u32.PostQuitMessage(0)
                return 0
        except Exception:
            log("трей: wndproc\n" + traceback.format_exc())
        return _u32.DefWindowProcW(hwnd, msg, wparam, lparam)


class SettingsWindow(ctk.CTkToplevel):
    def __init__(self, master):
        super().__init__(master)
        self.master_app = master
        self.entries = {}
        self.switches = {}
        self.combos = {}
        self.title("GhostRun — настройки")
        # CTkToplevel.geometry умножает размеры на масштаб, а winfo_screenheight
        # возвращает физические пиксели: делим, иначе на 125% окно снова уедет за экран
        try:
            s = master._scale() or 1.0
        except Exception:
            s = 1.0
        try:
            sh = int(self.winfo_screenheight() / s)
        except Exception:
            sh = 900
        self.geometry(f"700x{max(520, min(740, sh - 120))}")
        self.configure(fg_color="#18181b")
        self.resizable(False, True)
        self.attributes("-topmost", True)
        self.withdraw()
        try:
            self.attributes("-toolwindow", True)
        except Exception:
            pass
        self.protocol("WM_DELETE_WINDOW", self.close)
        self.bind("<Escape>", lambda e: self.close())
        self.tabview = ctk.CTkTabview(self, fg_color="#121214",
                                      segmented_button_selected_color="#27272a")
        self.tabview.pack(fill="both", expand=True, padx=12, pady=(8, 4))
        self.tab_visual = self.tabview.add("Вид")
        self.tab_behavior = self.tabview.add("Окно")
        self.tab_run = self.tabview.add("Выполнение")
        self.tab_cmds = self.tabview.add("Команды")
        self.tab_shells = self.tabview.add("Оболочки")
        self.tab_updates = self.tabview.add("Обновления")
        self._build_visual_tab()
        self._build_behavior_tab()
        self._build_run_tab()
        self._build_cmds_tab()
        self._build_shells_tab()
        self._build_updates_tab()
        self.error_lbl = ctk.CTkLabel(self, text="", font=("Consolas", 11),
                                      text_color="#f87171", justify="left", wraplength=660)
        self.error_lbl.pack(fill="x", padx=14, pady=(0, 4))
        bar = ctk.CTkFrame(self, fg_color="transparent")
        bar.pack(fill="x", padx=12, pady=(0, 6))
        for text, cmd in (("Сброс", self.reset_defaults), ("Экспорт", self.export_config),
                          ("Импорт", self.import_config)):
            ctk.CTkButton(bar, text=text, width=80, fg_color="#27272a", hover_color="#3f3f46",
                          font=("Consolas", 12), command=cmd).pack(side="left", padx=(0, 6))
        ctk.CTkButton(bar, text="Сохранить и закрыть", width=160, fg_color="#22c55e",
                      hover_color="#16a34a", text_color="#000000", font=("Consolas", 12, "bold"),
                      command=lambda: self.apply(True)).pack(side="right")
        ctk.CTkButton(bar, text="Применить", width=100, fg_color="#27272a", hover_color="#3f3f46",
                      font=("Consolas", 12), command=lambda: self.apply(False)).pack(side="right", padx=6)
        ctk.CTkButton(bar, text="Отмена", width=80, fg_color="#27272a", hover_color="#3f3f46",
                      font=("Consolas", 12), command=self.close).pack(side="right")
        ctk.CTkLabel(self, text="Хоткей:  ] + \\   ·   ПКМ по имени оболочки — список   ·   Ctrl+Tab — следующая",
                     font=("Consolas", 11), text_color="#9494a0").pack(pady=(0, 8))
        self.after(120, self._finish_init)

    def _finish_init(self):
        try:
            icon = self.master_app._icon_file or resource_path("icon.ico")
            if icon and os.path.isfile(icon):
                self.iconbitmap(icon)
        except Exception:
            pass
        self.withdraw()
        self.update_idletasks()
        self.master_app._apply_tool_style(self)
        self.deiconify()
        self.lift()
        self.focus_force()

    def close(self):
        self.master_app.settings_win = None
        self.destroy()

    def _scroll(self, parent):
        frame = ctk.CTkScrollableFrame(parent, fg_color="transparent")
        frame.pack(fill="both", expand=True)
        return frame

    def _entry_row(self, parent, key, label, value, width=150):
        row = ctk.CTkFrame(parent, fg_color="transparent")
        row.pack(fill="x", pady=4, padx=8)
        ctk.CTkLabel(row, text=label, font=("Consolas", 12), anchor="w").pack(side="left")
        ent = ctk.CTkEntry(row, width=width, font=("Consolas", 12),
                           fg_color="#18181b", border_color="#3f3f46")
        ent.insert(0, str(value))
        ent.pack(side="right")
        self.entries[key] = ent

    def _color_row(self, parent, key, label):
        cfg = self.master_app.cfg
        row = ctk.CTkFrame(parent, fg_color="transparent")
        row.pack(fill="x", pady=4, padx=8)
        ctk.CTkLabel(row, text=label, font=("Consolas", 12), anchor="w").pack(side="left")
        ent = ctk.CTkEntry(row, width=100, font=("Consolas", 12),
                           fg_color="#18181b", border_color="#3f3f46")
        ent.insert(0, str(cfg[key]))
        ent.pack(side="right", padx=(6, 0))
        self.entries[key] = ent

        def pick():
            _, hexval = colorchooser.askcolor(color=ent.get(), parent=self, title=label)
            if hexval:
                ent.delete(0, "end")
                ent.insert(0, hexval)
                swatch.configure(fg_color=hexval, hover_color=hexval)

        # обводка обязательна: плашка «Фон панели» иначе сливается с фоном окна
        swatch = ctk.CTkButton(row, text="", width=28, height=24,
                               fg_color=cfg[key], hover_color=cfg[key],
                               border_width=1, border_color="#52525b", command=pick)
        swatch.pack(side="right")

    def _switch_row(self, parent, key, label, value):
        row = ctk.CTkFrame(parent, fg_color="transparent")
        row.pack(fill="x", pady=6, padx=8)
        ctk.CTkLabel(row, text=label, font=("Consolas", 12), anchor="w").pack(side="left")
        sw = ctk.CTkSwitch(row, text="", progress_color="#22c55e")
        if value:
            sw.select()
        sw.pack(side="right")
        self.switches[key] = sw

    def _combo_row(self, parent, key, label, values, value):
        row = ctk.CTkFrame(parent, fg_color="transparent")
        row.pack(fill="x", pady=4, padx=8)
        ctk.CTkLabel(row, text=label, font=("Consolas", 12), anchor="w").pack(side="left")
        cb = ctk.CTkComboBox(row, width=200, values=values, font=("Consolas", 12),
                             fg_color="#18181b", border_color="#3f3f46", button_color="#3f3f46")
        cb.set(value)
        cb.pack(side="right")
        self.combos[key] = cb

    def _build_visual_tab(self):
        cfg = self.master_app.cfg
        s = self._scroll(self.tab_visual)
        row = ctk.CTkFrame(s, fg_color="transparent")
        row.pack(fill="x", pady=6, padx=8)
        self.alpha_lbl = ctk.CTkLabel(row, text=f"Прозрачность окна: {int(cfg['alpha'] * 100)}%",
                                      font=("Consolas", 12))
        self.alpha_lbl.pack(side="left")
        self.alpha_slider = ctk.CTkSlider(
            row, from_=0.30, to=1.0, width=180, progress_color="#22c55e",
            command=lambda v: self.alpha_lbl.configure(text=f"Прозрачность окна: {int(v * 100)}%"))
        self.alpha_slider.set(cfg["alpha"])
        self.alpha_slider.pack(side="right")
        for key, label in (("bg_color", "Фон панели"), ("output_bg_color", "Фон вывода"),
                           ("input_text_color", "Текст ввода"), ("output_text_color", "Текст вывода"),
                           ("placeholder_color", "Подсказки и статусы"),
                           ("admin_color", "Admin / ошибки"),
                           ("accent_color", "Акцент (успешная команда)")):
            self._color_row(s, key, label)
        try:
            families = sorted(set(tkfont.families(self)))
        except Exception:
            families = ["Consolas", "Cascadia Mono", "Courier New"]
        self._combo_row(s, "font_family", "Шрифт", families, cfg["font_family"])
        self._entry_row(s, "input_font_size", "Размер шрифта ввода (8–32)", cfg["input_font_size"])
        self._entry_row(s, "output_font_size", "Размер шрифта вывода (8–32)", cfg["output_font_size"])

    def _build_behavior_tab(self):
        cfg = self.master_app.cfg
        s = self._scroll(self.tab_behavior)
        self._entry_row(s, "width", "Ширина окна (360–3000)", cfg["width"])
        self._entry_row(s, "collapsed_height", "Высота строки (36–120)", cfg["collapsed_height"])
        self._entry_row(s, "expanded_height", "Высота с выводом (140–2000)", cfg["expanded_height"])
        for key, label in (("topmost", "Поверх всех окон"),
                           ("auto_expand", "Раскрывать вывод при команде"),
                           ("center_on_open", "Открывать по центру экрана"),
                           ("start_hidden", "Стартовать скрытым в трей"),
                           ("hide_on_focus_loss", "Скрывать при потере фокуса"),
                           ("esc_collapses_first", "Esc сначала сворачивает вывод"),
                           ("autoscroll", "Автопрокрутка вывода"),
                           ("hotkey_enabled", "Хоткей ] + \\ включён"),
                           ("hotkey_pause_fullscreen", "Молчать в полноэкранных приложениях")):
            self._switch_row(s, key, label, cfg[key])
        self._entry_row(s, "hotkey_chord_ms", "Макс. пауза между ] и \\, мс", cfg["hotkey_chord_ms"])
        ctk.CTkButton(s, text="Сбросить положение окна", fg_color="#27272a", hover_color="#3f3f46",
                      font=("Consolas", 12), command=self.reset_position).pack(anchor="w", padx=8, pady=6)

    def _build_run_tab(self):
        cfg = self.master_app.cfg
        s = self._scroll(self.tab_run)
        self._combo_row(s, "default_shell", "Оболочка при старте",
                        sorted(self.master_app.shells) or ["cmd"], cfg["default_shell"])
        self._combo_row(s, "shell_switch_info", "Показ при смене оболочки",
                        [SWITCH_INFO_LABELS[k] for k in ("off", "short", "full")],
                        SWITCH_INFO_LABELS[cfg["shell_switch_info"]])
        self._switch_row(s, "shell_switch_expand", "Раскрывать вывод при смене оболочки",
                         cfg["shell_switch_expand"])
        self._combo_row(s, "output_encoding", "Кодировка вывода",
                        ["auto", "oem", "utf-8", "cp866", "cp1251"], cfg["output_encoding"])
        self._entry_row(s, "command_timeout", "Таймаут команды, сек (0 — выкл)", cfg["command_timeout"])
        self._entry_row(s, "max_output_lines", "Хранить строк вывода", cfg["max_output_lines"])
        self._entry_row(s, "history_size", "Размер истории", cfg["history_size"])
        self._entry_row(s, "work_dir", "Рабочая папка",
                        cfg["work_dir"] or os.path.expanduser("~"), width=230)
        row = ctk.CTkFrame(s, fg_color="transparent")
        row.pack(fill="x", pady=4, padx=8)
        ctk.CTkLabel(row, text="Папка данных (config, история, лог, плагины, скриншоты)",
                     font=("Consolas", 12)).pack(side="left")
        self.data_dir_ent = ctk.CTkEntry(row, width=230, font=("Consolas", 12),
                                         fg_color="#18181b", border_color="#3f3f46")
        self.data_dir_ent.insert(0, config_dir())
        self.data_dir_ent.pack(side="right")

        def browse():
            p = filedialog.askdirectory(parent=self, initialdir=config_dir())
            if p:
                self.data_dir_ent.delete(0, "end")
                self.data_dir_ent.insert(0, p)

        ctk.CTkButton(row, text="…", width=28, fg_color="#27272a", hover_color="#3f3f46",
                      command=browse).pack(side="right", padx=4)
        ctk.CTkButton(s, text="Перенести данные в указанную папку", fg_color="#27272a",
                      hover_color="#3f3f46", font=("Consolas", 12),
                      command=self._move_data).pack(anchor="w", padx=8, pady=6)
        ctk.CTkLabel(s, text="cd / .cd меняют папку прямо в строке, она запоминается.\n"
                             "■ или .kill прерывает команду вместе с дочерними процессами.\n"
                             "Рядом с exe ничего не хранится. Переменная GHOSTRUN_DATA перебивает путь.",
                     font=("Consolas", 11), text_color="#a1a1aa",
                     justify="left").pack(anchor="w", padx=8, pady=8)

    def _move_data(self):
        p = self.data_dir_ent.get().strip()
        if not p:
            return
        try:
            new = self.master_app.move_data(p)
        except Exception as exc:
            self.error_lbl.configure(text=f"Перенос: {exc}", text_color="#f87171")
            return
        self.data_dir_ent.delete(0, "end")
        self.data_dir_ent.insert(0, new)
        self.error_lbl.configure(text=f"Данные теперь в {new}", text_color="#4ade80")

    def _build_cmds_tab(self):
        cfg = self.master_app.cfg
        s = self._scroll(self.tab_cmds)
        self._entry_row(s, "notify_seconds",
                        "Уведомлять, если команда дольше N сек (0 — выкл)", cfg["notify_seconds"])
        self._switch_row(s, "ghost_hint", "Подсказка из истории (→ принять)", cfg["ghost_hint"])
        self._switch_row(s, "clipboard_history", "История буфера обмена (.clip)", cfg["clipboard_history"])
        self._switch_row(s, "copy_on_select", "Копировать сразу при выделении мышью", cfg["copy_on_select"])
        ctk.CTkLabel(s, text="Алиасы: имя -> команда. {args} — аргументы, {cwd} — папка",
                     font=("Consolas", 11), text_color="#a1a1aa").pack(anchor="w", padx=8, pady=(6, 2))
        self.alias_box = ctk.CTkTextbox(s, font=("Consolas", 11), height=110,
                                        fg_color="#18181b", text_color="#e4e4e7")
        self.alias_box.pack(fill="x", padx=8)
        self.alias_box.insert("1.0", json.dumps(cfg["aliases"], indent=2, ensure_ascii=False))
        ctk.CTkLabel(s, text="Закладки папок: имя -> путь (.mark / .j имя)",
                     font=("Consolas", 11), text_color="#a1a1aa").pack(anchor="w", padx=8, pady=(8, 2))
        self.mark_box = ctk.CTkTextbox(s, font=("Consolas", 11), height=110,
                                       fg_color="#18181b", text_color="#e4e4e7")
        self.mark_box.pack(fill="x", padx=8)
        self.mark_box.insert("1.0", json.dumps(cfg["bookmarks"], indent=2, ensure_ascii=False))
        ctk.CTkLabel(s, text="Веб-поиск: имя -> URL-префикс (g запрос, yt запрос, …)",
                     font=("Consolas", 11), text_color="#a1a1aa").pack(anchor="w", padx=8, pady=(8, 2))
        self.web_box = ctk.CTkTextbox(s, font=("Consolas", 11), height=100,
                                      fg_color="#18181b", text_color="#e4e4e7")
        self.web_box.pack(fill="x", padx=8)
        self.web_box.insert("1.0", json.dumps(cfg["web_engines"], indent=2, ensure_ascii=False))
        # gg, а не g: алиас с именем веб-движка перебивает поиск, пример не должен учить конфликту
        ctk.CTkLabel(s, text='пример: {"gg": "git {args}", "ll": "dir /w"}',
                     font=("Consolas", 10), text_color="#9494a0").pack(anchor="w", padx=8, pady=(4, 6))

    def _build_shells_tab(self):
        cfg = self.master_app.cfg
        ctk.CTkLabel(self.tab_shells, text="Найдено в системе:", font=("Consolas", 11),
                     text_color="#a1a1aa").pack(anchor="w", padx=8, pady=(6, 2))
        self.detected_box = ctk.CTkTextbox(self.tab_shells, font=("Consolas", 11), height=130,
                                           fg_color="#18181b", text_color="#a1a1aa")
        self.detected_box.pack(fill="x", padx=8)
        self.refresh_detected()
        row = ctk.CTkFrame(self.tab_shells, fg_color="transparent")
        row.pack(fill="x", padx=8, pady=6)
        ctk.CTkButton(row, text="Пересканировать систему", width=200, fg_color="#27272a",
                      hover_color="#3f3f46", font=("Consolas", 12),
                      command=self.rescan).pack(side="left")
        self._switch_row(row, "shells_auto", "Добавлять найденные", cfg["shells_auto"])
        ctk.CTkLabel(self.tab_shells, text="Свои оболочки (перекрывают найденные по имени):",
                     font=("Consolas", 11), text_color="#a1a1aa").pack(anchor="w", padx=8, pady=(4, 2))
        self.shells_box = ctk.CTkTextbox(self.tab_shells, font=("Consolas", 11),
                                         fg_color="#18181b", text_color="#e4e4e7")
        self.shells_box.pack(fill="both", expand=True, padx=8, pady=4)
        self.shells_box.insert("1.0", json.dumps(cfg["shells"], indent=2, ensure_ascii=False))
        ctk.CTkLabel(self.tab_shells,
                     text='{"имя": {"exe": "путь или имя в PATH", "args": ["-c"], "color": "#e879f9"}}',
                     font=("Consolas", 10), text_color="#9494a0").pack(anchor="w", padx=8, pady=(0, 6))

    def _update_state_text(self):
        cfg = self.master_app.cfg
        if not update_configured():
            return "Репозиторий не настроен: проверка обновлений недоступна."
        ts = float(cfg.get("update_last_check") or 0)
        last = time.strftime("%Y-%m-%d %H:%M", time.localtime(ts)) if ts else "ещё не проверялось"
        declined = cfg.get("update_declined") or "нет"
        return f"Последняя проверка: {last}\nОтклонённая версия: {declined}"

    def _build_updates_tab(self):
        cfg = self.master_app.cfg
        s = self._scroll(self.tab_updates)
        ctk.CTkLabel(s, text=f"GhostRun {__version__}", font=("Consolas", 15, "bold"),
                     text_color="#4ade80").pack(anchor="w", padx=8, pady=(10, 2))
        ctk.CTkLabel(s, text=f"Репозиторий: {UPDATE_REPO}", font=("Consolas", 11),
                     text_color="#a1a1aa").pack(anchor="w", padx=8)
        self._switch_row(s, "auto_update_check", "Получать автообновления", cfg["auto_update_check"])
        ctk.CTkLabel(s, text="Проверка при запуске, не чаще раза в сутки. Запрос уходит на github.com,\n"
                             "он видит твой IP. Больше ничего никуда не отправляется: телеметрии нет.",
                     font=("Consolas", 11), text_color="#9494a0",
                     justify="left").pack(anchor="w", padx=8, pady=(0, 8))
        row = ctk.CTkFrame(s, fg_color="transparent")
        row.pack(fill="x", padx=8, pady=4)
        ctk.CTkButton(row, text="Проверить сейчас", width=150, fg_color="#22c55e",
                      hover_color="#16a34a", text_color="#000000", font=("Consolas", 12, "bold"),
                      command=lambda: self.master_app.check_updates(manual=True)).pack(side="left")
        ctk.CTkButton(row, text="Открыть репозиторий", width=170, fg_color="#27272a",
                      hover_color="#3f3f46", font=("Consolas", 12),
                      command=lambda: webbrowser.open(APP_URL)).pack(side="left", padx=6)
        self.update_info_lbl = ctk.CTkLabel(s, text=self._update_state_text(),
                                            font=("Consolas", 11), text_color="#a1a1aa",
                                            justify="left")
        self.update_info_lbl.pack(anchor="w", padx=8, pady=(8, 4))
        row2 = ctk.CTkFrame(s, fg_color="transparent")
        row2.pack(fill="x", padx=8, pady=4)
        ctk.CTkButton(row2, text="Снова предлагать отклонённую версию", width=280,
                      fg_color="#27272a", hover_color="#3f3f46", font=("Consolas", 12),
                      command=self._reset_declined).pack(side="left")
        ctk.CTkButton(row2, text="Папка загрузок", width=130, fg_color="#27272a",
                      hover_color="#3f3f46", font=("Consolas", 12),
                      command=lambda: os.startfile(get_updates_dir())).pack(side="left", padx=6)
        ctk.CTkLabel(s, text="Автозапуск", font=("Consolas", 12, "bold"),
                     text_color="#e4e4e7").pack(anchor="w", padx=8, pady=(14, 2))
        arow = ctk.CTkFrame(s, fg_color="transparent")
        arow.pack(fill="x", pady=4, padx=8)
        ctk.CTkLabel(arow, text="Запускать вместе с Windows (скрыто в трей)",
                     font=("Consolas", 12)).pack(side="left")
        # этот переключатель живёт отдельно от self.switches: он пишет в реестр, а не в конфиг
        self.autostart_sw = ctk.CTkSwitch(arow, text="", progress_color="#22c55e")
        try:
            if self.master_app.get_autostart():
                self.autostart_sw.select()
        except Exception:
            pass
        self.autostart_sw.pack(side="right")
        ctk.CTkLabel(s, text="Обновление скачивается в папку данных, старая версия сохраняется\n"
                             "в updates\\backup. Рядом с exe ничего не появляется.",
                     font=("Consolas", 11), text_color="#9494a0",
                     justify="left").pack(anchor="w", padx=8, pady=(10, 8))

    def _reset_declined(self):
        self.master_app.cfg["update_declined"] = ""
        self.master_app.save_config()
        self.update_info_lbl.configure(text=self._update_state_text())
        self.error_lbl.configure(text="Отклонённая версия сброшена", text_color="#4ade80")

    def refresh_detected(self):
        self.detected_box.configure(state="normal")
        self.detected_box.delete("1.0", "end")
        detected = self.master_app._detected
        for name, info in sorted(detected.items()):
            entry = CATALOG_BY_KEY.get(name)
            aliases = ", ".join("." + a for a in ((entry or {}).get("aliases") or []))
            line = f".{name:<8} {info['exe']}"
            if aliases:
                line += f"   (также {aliases})"
            self.detected_box.insert("end", line + "\n")
        if not detected:
            self.detected_box.insert("end", "Ничего не найдено\n")
        missing = [e["key"] for e in SHELL_CATALOG if e["key"] not in detected]
        if missing:
            self.detected_box.insert("end", "\nНе установлено: " + ", ".join(missing) + "\n")
        self.detected_box.configure(state="disabled")

    def rescan(self):
        self.master_app.cmd_rescan("")
        self.refresh_detected()
        self.error_lbl.configure(text="Сканирование выполнено", text_color="#4ade80")

    def reset_position(self):
        self.master_app.cfg["last_x"] = None
        self.master_app.cfg["last_y"] = None
        self.master_app.center_window()
        self.master_app.save_config()

    def collect(self):
        cfg = json.loads(json.dumps(self.master_app.cfg))
        errors = []
        cfg["alpha"] = round(float(self.alpha_slider.get()), 2)
        for key, ent in self.entries.items():
            raw = ent.get().strip()
            if key in INT_LIMITS:
                lo, hi = INT_LIMITS[key]
                try:
                    cfg[key] = max(lo, min(hi, int(raw)))
                except ValueError:
                    errors.append(f"{key}: нужно число {lo}–{hi}")
            elif key in COLOR_KEYS:
                if re.fullmatch(r"#[0-9a-fA-F]{6}", raw):
                    cfg[key] = raw
                else:
                    errors.append(f"{key}: нужен HEX вида #rrggbb")
            else:
                cfg[key] = raw
        for key, sw in self.switches.items():
            cfg[key] = bool(sw.get())
        for key, cb in self.combos.items():
            val = cb.get().strip()
            if key == "shell_switch_info":
                val = next((k for k, v in SWITCH_INFO_LABELS.items() if v == val), "short")
            cfg[key] = val
        for key, box in (("shells", self.shells_box), ("aliases", self.alias_box),
                         ("bookmarks", self.mark_box), ("web_engines", self.web_box)):
            try:
                parsed = json.loads(box.get("1.0", "end"))
                if not isinstance(parsed, dict):
                    raise ValueError("ожидался JSON-объект (можно пустой {})")
                cfg[key] = parsed
            except Exception as exc:
                errors.append(f"{key}: {exc}")
        return cfg, errors

    def apply(self, close=False):
        cfg, errors = self.collect()
        if errors:
            self.error_lbl.configure(text="\n".join(errors), text_color="#f87171")
            return
        self.master_app.cfg = normalize_config(cfg)
        self.master_app.save_config()
        self.master_app.apply_config()
        self.refresh_detected()
        note = "Применено"
        try:
            want = bool(self.autostart_sw.get())
            if want != self.master_app.get_autostart():
                self.master_app.set_autostart(want)
                note = "Применено · автозапуск " + ("включён" if want else "выключен")
        except Exception as exc:
            self.error_lbl.configure(text=f"Автозапуск: {exc}", text_color="#f87171")
            return
        self.update_info_lbl.configure(text=self._update_state_text())
        if close:
            self.close()
        else:
            self.error_lbl.configure(text=note, text_color="#4ade80")

    def reset_defaults(self):
        if not messagebox.askyesno("Сброс", "Вернуть все настройки по умолчанию?", parent=self):
            return
        self.master_app.cfg = normalize_config({})
        self.master_app.save_config()
        self.master_app.apply_config()
        self.close()
        self.master_app.open_settings()

    def export_config(self):
        path = filedialog.asksaveasfilename(parent=self, defaultextension=".json",
                                            initialfile="ghostrun_config.json",
                                            filetypes=[("JSON", "*.json")])
        if path:
            try:
                write_json_atomic(path, self.master_app.cfg)
            except Exception as exc:
                self.error_lbl.configure(text=f"Экспорт: {exc}", text_color="#f87171")

    def import_config(self):
        path = filedialog.askopenfilename(parent=self, filetypes=[("JSON", "*.json")])
        if not path:
            return
        try:
            with open(path, "r", encoding="utf-8") as f:
                data = json.load(f)
        except Exception as exc:
            self.error_lbl.configure(text=f"Импорт: {exc}", text_color="#f87171")
            return
        self.master_app.cfg = normalize_config(data)
        self.master_app.save_config()
        self.master_app.apply_config()
        self.close()
        self.master_app.open_settings()


class PluginAPI:
    """То, что видит плагин. Всё общение с окном — через очередь главного потока."""

    def __init__(self, app):
        self._app = app
        self._current = "?"

    def add_command(self, name, func, help=""):
        name = (name or "").lower().strip()
        if not name or not callable(func):
            return
        if not name.startswith("."):
            name = "." + name
        self._app._plugin_cmds[name] = (func, help, self._current)

    def out(self, text, tag=None):
        text = str(text)
        if not text.endswith("\n"):
            text += "\n"
        self._app._post(self._app.append_output, text, tag)

    def expand(self, force_state=True):
        self._app._post(self._app.toggle_output, force_state)

    def balloon(self, title, text):
        if self._app._tray_ok():
            self._app.tray.balloon(str(title)[:63], str(text)[:255])

    def screenshot(self, path=None):
        folder = os.path.join(config_dir(), "screenshots")
        os.makedirs(folder, exist_ok=True)
        path = path or os.path.join(folder, time.strftime("shot_%Y%m%d_%H%M%S.png"))
        w, h, bgra = grab_screen_bgra()
        save_png(path, w, h, bgra)
        return path

    @property
    def app(self):
        return self._app

    @property
    def cwd(self):
        return self._app.cwd

    @property
    def cfg(self):
        return self._app.cfg

    @property
    def data_dir(self):
        return config_dir()

    @property
    def version(self):
        return __version__


class UpdateDialog(ctk.CTkToplevel):
    """Предложение обновления, загрузка и подмена exe. Всё в одном окне."""

    def __init__(self, master, rel, manual=False):
        super().__init__(master)
        self.master_app = master
        self.rel = rel
        self.manual = manual
        self._cancel = threading.Event()
        self._stage = "offer"
        self._last_tick = 0.0
        self._last_done = 0
        fam = master._resolve_font(master.cfg["font_family"])
        accent = master.cfg["accent_color"]
        self.title("GhostRun — обновление")
        self.configure(fg_color=master.cfg["bg_color"])
        self.resizable(False, False)
        self.attributes("-topmost", True)
        self.withdraw()
        self.overrideredirect(True)
        w, h = 540, 430
        s = master._scale()
        if master.winfo_viewable():
            x = (master.winfo_x() + max(0, master.winfo_width() - int(w * s)) // 2) / s
            y = (master.winfo_y() + int(50 * s)) / s
        else:
            x = (self.winfo_screenwidth() / s - w) / 2
            y = (self.winfo_screenheight() / s - h) / 3
        x, y = master._clamp_pos(int(x), int(y), w, h)
        self.geometry(f"{w}x{h}+{x}+{y}")
        self.header = ctk.CTkFrame(self, fg_color="transparent")
        self.header.pack(fill="x", padx=16, pady=(14, 0))
        self.title_lbl = ctk.CTkLabel(self.header, text="Доступно обновление",
                                      font=(fam, 16, "bold"), text_color=accent, cursor="fleur")
        self.title_lbl.pack(side="left")
        ctk.CTkLabel(self.header, text="GhostRun", font=(fam, 11),
                     text_color=master.cfg["placeholder_color"]).pack(side="right")
        size = human_size(rel.get("exe_size") or 0)
        meta = f"Установлено: {__version__}     →     Доступно: {rel['version']}"
        sub = f"{rel['name']}"
        if rel.get("published"):
            sub += f"   ·   {rel['published']}"
        if rel.get("exe_size"):
            sub += f"   ·   {size}"
        self.info_lbl = ctk.CTkLabel(self, text=meta + "\n" + sub, font=(fam, 12),
                                     justify="left", anchor="w",
                                     text_color=master.cfg["input_text_color"])
        self.info_lbl.pack(fill="x", padx=16, pady=(8, 6))
        body = (rel.get("body") or "Автор не оставил описания к этому релизу.")[:4000]
        self.body_box = ctk.CTkTextbox(self, font=(fam, 11), height=150,
                                       fg_color=master.cfg["output_bg_color"],
                                       text_color=master.cfg["output_text_color"], wrap="word")
        self.body_box.pack(fill="both", expand=True, padx=16)
        self.body_box.insert("1.0", body)
        self.body_box.configure(state="disabled")
        self.prog_frame = ctk.CTkFrame(self, fg_color="transparent")
        self.bar = ctk.CTkProgressBar(self.prog_frame, height=10,
                                      progress_color=accent, fg_color="#27272a")
        self.bar.pack(fill="x")
        self.bar.set(0)
        self.stage_lbl = ctk.CTkLabel(self.prog_frame, text="", font=(fam, 11),
                                      text_color="#a1a1aa", anchor="w", justify="left")
        self.stage_lbl.pack(fill="x", pady=(8, 0))
        self.btns = ctk.CTkFrame(self, fg_color="transparent")
        self.btns.pack(fill="x", padx=16, pady=14)
        self.cancel_btn = ctk.CTkButton(self.btns, text="Отменить", width=110,
                                        fg_color="#27272a", hover_color="#3f3f46",
                                        font=(fam, 12), command=self.on_cancel)
        self.cancel_btn.pack(side="left")
        self.repo_btn = ctk.CTkButton(self.btns, text="Открыть репозиторий", width=180,
                                      fg_color="#1f2937", hover_color="#374151",
                                      border_width=1, border_color=accent, text_color=accent,
                                      font=(fam, 12), command=self.on_repo)
        self.repo_btn.pack(side="left", padx=8)
        self.go_btn = ctk.CTkButton(self.btns, text="Обновить", width=130,
                                    fg_color="#22c55e", hover_color="#16a34a",
                                    text_color="#000000", font=(fam, 12, "bold"),
                                    command=self.on_update)
        self.go_btn.pack(side="right")
        for widget in (self.header, self.title_lbl):
            widget.bind("<ButtonPress-1>", self._drag_start)
            widget.bind("<B1-Motion>", self._drag_move)
        self.bind("<Escape>", lambda e: self.on_cancel())
        self.protocol("WM_DELETE_WINDOW", self.on_cancel)
        self.after(80, self._finish)

    def _finish(self):
        self.master_app._apply_tool_style(self)
        self.deiconify()
        self.lift()
        self.focus_force()

    def _drag_start(self, event):
        self._dx, self._dy = event.x, event.y

    def _drag_move(self, event):
        if event.widget not in (self.header, self.title_lbl):
            return
        s = self.master_app._scale()
        x = (self.winfo_x() + event.x - getattr(self, "_dx", 0)) / s
        y = (self.winfo_y() + event.y - getattr(self, "_dy", 0)) / s
        self.geometry(f"+{int(x)}+{int(y)}")

    def _post(self, fn, *args):
        self.master_app._post(fn, *args)

    def _set_stage(self, text, color="#a1a1aa"):
        self.stage_lbl.configure(text=text, text_color=color)

    def _progress_ui(self, frac, text):
        self.bar.set(frac)
        self._set_stage(text)

    def on_repo(self):
        webbrowser.open(self.rel.get("page") or APP_URL)

    def on_cancel(self):
        if self._stage in ("downloading", "verifying"):
            self._cancel.set()
            self.cancel_btn.configure(state="disabled", text="Отменяю…")
            return
        if not self.manual and self._stage == "offer":
            # отказ запоминаем, чтобы не предлагать эту же версию при каждом запуске
            self.master_app.cfg["update_declined"] = self.rel["version"]
            self.master_app.save_config()
        self.close()

    def on_update(self):
        if self._stage not in ("offer", "error"):
            return
        self._stage = "downloading"
        self._cancel.clear()
        self._last_tick = time.time()
        self._last_done = 0
        self.body_box.pack_forget()
        self.prog_frame.pack(fill="x", padx=16, pady=(4, 8))
        self.bar.set(0)
        self.go_btn.configure(state="disabled", text="Обновляю…")
        self.repo_btn.configure(state="disabled")
        self.cancel_btn.configure(state="normal", text="Отменить")
        self._set_stage("Соединяюсь с GitHub…")
        threading.Thread(target=self._work, daemon=True).start()

    def _on_progress(self, done, total):
        now = time.time()
        if now - self._last_tick < 0.12:
            return
        dt = max(1e-6, now - self._last_tick)
        speed = (done - self._last_done) / dt
        self._last_tick, self._last_done = now, done
        total = total or self.rel.get("exe_size") or 0
        frac = min(1.0, done / total) if total else 0.0
        text = f"Скачано {human_size(done)}"
        if total:
            text += f" из {human_size(total)}  ({int(frac * 100)}%)"
        if speed > 0:
            text += f"  ·  {human_size(speed)}/с"
        self._post(self._progress_ui, frac, text)

    def _work(self):
        try:
            path = download_update(self.rel, on_progress=self._on_progress,
                                   should_cancel=self._cancel.is_set)
            self._post(self._progress_ui, 1.0, "Скачано. Проверяю файл…")
            self._stage = "verifying"
            expected = fetch_expected_sha(self.rel)
            state = verify_update(path, expected)
            note = {"ok": "Контрольная сумма совпала",
                    "nosum": "В релизе нет контрольной суммы, проверено только формат файла",
                    "nohash": "Проверка суммы недоступна в этой сборке"}[state]
            self._post(self._set_stage, note + ". Готовлю замену…")
            self._post(self._apply, path)
        except DownloadCancelled:
            self._post(self._cancelled)
        except Exception as exc:
            self._post(self._failed, str(exc))

    def _apply(self, path):
        self._stage = "applying"
        self.bar.set(1.0)
        self._set_stage("Заменяю файл и перезапускаю приложение…", "#4ade80")
        try:
            apply_update(path, restart_hidden=not self.master_app.winfo_viewable())
        except Exception as exc:
            self._failed(str(exc))
            return
        self.master_app.quit_app()

    def _cancelled(self):
        self._stage = "offer"
        self.prog_frame.pack_forget()
        self.body_box.pack(fill="both", expand=True, padx=16)
        self.go_btn.configure(state="normal", text="Обновить")
        self.repo_btn.configure(state="normal")
        self.cancel_btn.configure(state="normal", text="Отменить")

    def _failed(self, message):
        self._stage = "error"
        log("обновление: " + message)
        self._set_stage("Не вышло: " + message + "\nМожно повторить или скачать вручную.", "#f87171")
        self.go_btn.configure(state="normal", text="Повторить")
        self.repo_btn.configure(state="normal")
        self.cancel_btn.configure(state="normal", text="Закрыть")

    def close(self):
        self.master_app._update_win = None
        try:
            self.destroy()
        except Exception:
            pass

class GhostEntry(ctk.CTkEntry):
    _PH_SKIP = {"Shift_L", "Shift_R", "Control_L", "Control_R", "Alt_L", "Alt_R",
                "Caps_Lock", "Num_Lock", "Scroll_Lock", "Win_L", "Win_R", "Menu"}

    def __init__(self, master, **kwargs):
        self._ph_text = ""
        self._ph_color = "#9494a0"
        self._ph_on = False
        self._ph_hold = False
        kwargs["placeholder_text"] = None
        kwargs.setdefault("insertwidth", 2)
        super().__init__(master, **kwargs)
        for seq, fn in (("<KeyPress>", self._ph_key), ("<FocusIn>", self._ph_focus),
                        ("<FocusOut>", self._ph_focus), ("<Button-1>", self._ph_click),
                        ("<B1-Motion>", self._ph_block), ("<Double-Button-1>", self._ph_block),
                        ("<Triple-Button-1>", self._ph_block), ("<Control-a>", self._ph_block)):
            self._entry.bind(seq, fn, add="+")

    def _ph_paint(self, color):
        self._entry.configure(fg=self._apply_appearance_mode(color),
                              insertbackground=self._apply_appearance_mode(self._text_color))

    def _ph_show(self):
        if self._ph_hold or not self._ph_text or self._ph_on or self._entry.get():
            return
        self._ph_on = True
        self._ph_paint(self._ph_color)
        self._entry.insert(0, self._ph_text)
        self._entry.icursor(0)
        self._entry.select_clear()

    def _ph_hide(self):
        if not self._ph_on:
            return
        self._ph_on = False
        self._entry.delete(0, "end")
        self._ph_paint(self._text_color)

    def ph_refresh(self):
        if self._ph_hold:
            self._ph_hide()
        elif not self._ph_on and not self._entry.get():
            self._ph_show()

    def ph_set(self, text, color=None):
        self._ph_text = text or ""
        if color:
            self._ph_color = color
        self._ph_hide()
        self.ph_refresh()

    def ph_hold(self, flag=True):
        self._ph_hold = bool(flag)
        if flag:
            self._ph_hide()
        else:
            self.ph_refresh()

    def get(self):
        return "" if self._ph_on else self._entry.get()

    def insert(self, index, string):
        self._ph_hide()
        self._entry.insert(index, string)

    def delete(self, first, last=None):
        self._ph_hide()
        self._entry.delete(first, last)
        self.ph_refresh()

    def configure(self, require_redraw=False, **kwargs):
        if "placeholder_text_color" in kwargs:
            self._ph_color = kwargs["placeholder_text_color"]
        super().configure(require_redraw=require_redraw, **kwargs)
        if getattr(self, "_ph_on", False):
            self._ph_paint(self._ph_color)

    def _ph_key(self, event=None):
        if self._ph_on and (event is None or event.keysym not in self._PH_SKIP):
            self._ph_hide()
        return None

    def _ph_focus(self, event=None):
        self.ph_refresh()
        return None

    def _ph_click(self, event=None):
        if self._ph_on:
            self._entry.focus_set()
            self._entry.icursor(0)
            self._entry.select_clear()
            return "break"
        return None

    def _ph_block(self, event=None):
        return "break" if self._ph_on else None



class GhostRun(ctk.CTk):
    def __init__(self):
        super().__init__()
        self.cfg = self.load_config()
        self._debug = "--debug" in sys.argv
        self._closing = False
        self._ui_queue = queue.Queue()
        self._out_parts = []
        self._out_lock = threading.Lock()
        self._proc = None
        self._proc_lock = threading.Lock()
        self._busy = False
        self._cancel_reason = None
        self._last_cmd = ""
        self._dragging = False
        self._drag_x = 0
        self._drag_y = 0
        self._start_w = self.cfg["width"]
        self._start_h = self.cfg["collapsed_height"]
        self._hotkey_hook = None
        self._hotkey_active = False
        self._hotkey_ts = 0.0
        self._pressed = set()
        self._chord_start = 0.0
        self._chord_clean = True
        self._typed_hotkey = deque(maxlen=8)
        self._status_after_id = None
        self._status_restore = None
        self._ghost = ""
        self._placeholder = random.choice(PLACEHOLDERS)
        self.tray = None
        self._icon_file = None
        self._tray_attempts = 0
        self._tray_error = ""
        self._tray_error_shown = False
        self._ipc_handles = None
        self._font_cache = None
        self._applied_work_dir = None
        self._wsl_no_distro = False
        self._detected = detect_shells()
        self.shells = self._build_shell_map()
        self.settings_win = None
        self.output_visible = False
        self.autoscroll = bool(self.cfg["autoscroll"])
        self.history_index = -1
        self.cmd_history = self._load_history()
        self.is_admin = is_user_admin()
        self.shell_key = "cmd"
        self.shell_name = "CMD"
        self.shell_exe = "cmd.exe"
        self.shell_args = ["/c"]
        self.shell_color = "#4ade80"
        self.shell_encoding = OEM_CP
        self.cwd = os.path.expanduser("~")
        self._prev_cwd = self.cwd
        self._calc_vars = {}
        self._clips = deque(maxlen=30)
        self._timers = {}
        self._timer_id = 0
        self._plugin_cmds = {}
        self._tab_state = None
        self._hist_win = None
        self._update_win = None
        self._update_busy = False
        self._dots = {
            ".help": self.cmd_help, ".?": self.cmd_help,
            ".keys": lambda a: self.cmd_help("keys"),
            ".cfg": lambda a: self.open_settings(),
            ".settings": lambda a: self.open_settings(),
            ".config": lambda a: self.open_settings(),
            ".shells": self.cmd_shells, ".list": self.cmd_shells,
            ".rescan": self.cmd_rescan, ".scan": self.cmd_rescan,
            ".clear": lambda a: self.clear_output(),
            ".log": lambda a: self.toggle_output(),
            ".out": lambda a: self.toggle_output(),
            ".history": self.cmd_history_list,
            ".kill": lambda a: self.kill_current(),
            ".stop": lambda a: self.kill_current(),
            ".cd": self.cmd_cd,
            ".pwd": lambda a: self.append_output(self.cwd + "\n", "status"),
            ".copy": self.cmd_copy, ".save": self.cmd_save,
            ".scroll": self.cmd_scroll, ".center": self.cmd_center,
            ".alias": self.cmd_alias, ".aliases": self.cmd_alias,
            ".mark": self.cmd_mark, ".marks": self.cmd_marks,
            ".j": self.cmd_jump, ".jump": self.cmd_jump,
            ".grep": self.cmd_grep, ".find": self.cmd_grep,
            ".open": self.cmd_open, ".o": self.cmd_open,
            ".calc": lambda a: self._do_calc(a),
            ".shot": self.cmd_shot, ".pick": self.cmd_pick,
            ".timer": self.cmd_timer, ".timers": lambda a: self.cmd_timer("list"),
            ".note": self.cmd_note, ".notes": lambda a: self.cmd_notes(),
            ".clip": self.cmd_clip,
            ".sys": self.cmd_sys, ".pin": self.cmd_pin,
            ".lock": lambda a: self.cmd_lock(), ".monoff": lambda a: self.cmd_monoff(),
            ".data": lambda a: self.open_config_folder(),
            ".plugins": self.cmd_plugins,
            ".update": self.cmd_update,
            ".restart": lambda a: self.restart_app(),
            ".re": lambda a: self.restart_app(),
            ".autostart": self.cmd_autostart,
            ".about": self.cmd_about, ".version": self.cmd_about,
            ".admin": lambda a: self.elevate_self(),
            ".hide": lambda a: self.hide_to_tray(),
            ".exit": lambda a: self.quit_app(), ".quit": lambda a: self.quit_app(),
        }
        self.title(APP_NAME)
        self.overrideredirect(True)
        try:
            self.attributes("-toolwindow", True)
        except Exception:
            pass
        self.withdraw()
        self._setup_ui()
        self.grid_propagate(False)
        self._bind_events()
        self.protocol("WM_DELETE_WINDOW", self.hide_to_tray)
        self.apply_config(initial=True)
        self.after(40, self._pump)
        self.after(80, self._startup)

    def _startup(self):
        try:
            self._apply_tool_style(self)
            self._init_tray()
            self._init_hotkeys()
            self._set_window_icon()
            self._load_plugins()
            cleanup_updates(__version__)
            log(f"статус: трей={'ok' if self._tray_ok() else 'НЕТ'}, "
                f"хоткей={'ok' if self._hotkey_hook is not None else 'НЕТ'}, "
                f"оболочки={', '.join(sorted(self._available_shells())) or 'нет'}")
            hidden = self.cfg["start_hidden"] or "--hidden" in sys.argv
            # перезапуск видимого окна обязан вернуться видимым, даже если start_hidden=True
            if "--show" in sys.argv:
                hidden = False
            if not hidden or self._debug:
                self.show_window()
            self.after(5000, self._tray_watchdog)
            self._check_wsl_async()
            self._run_pending()
            self._announce_updated()
            # проверка не сразу: даём окну появиться и не тормозим старт
            self.after(9000, lambda: self.check_updates(manual=False))
        except Exception:
            log("startup:\n" + traceback.format_exc())

    def _set_window_icon(self):
        try:
            icon = self._icon_file or resource_path("icon.ico")
            if icon and os.path.isfile(icon):
                self.iconbitmap(icon)
        except Exception:
            pass

    def start_ipc(self, handles):
        self._ipc_handles = handles
        if not handles:
            return
        _, event = handles
        if not event:
            return

        def waiter():
            while not self._closing:
                if _k32.WaitForSingleObject(event, 500) == WAIT_OBJECT_0:
                    self._post(self.show_window)

        threading.Thread(target=waiter, daemon=True).start()

    @staticmethod
    def _apply_tool_style(widget):
        try:
            widget.update_idletasks()
            hwnd = widget.winfo_id()
            parent = _u32.GetParent(hwnd)
            for h in {hwnd, parent}:
                if not h:
                    continue
                style = _u32.GetWindowLongW(h, GWL_EXSTYLE)
                _u32.SetWindowLongW(h, GWL_EXSTYLE, (style | WS_EX_TOOLWINDOW) & ~WS_EX_APPWINDOW)
                _u32.SetWindowPos(h, None, 0, 0, 0, 0, SWP_FLAGS)
        except Exception:
            log("tool-стиль:\n" + traceback.format_exc())

    def _style_ok(self):
        try:
            hwnd = self.winfo_id()
            target = _u32.GetParent(hwnd) or hwnd
            style = _u32.GetWindowLongW(target, GWL_EXSTYLE)
            return bool(style & WS_EX_TOOLWINDOW) and not bool(style & WS_EX_APPWINDOW)
        except Exception:
            return True

    def _tray_ok(self):
        return self.tray is not None and self.tray.ok

    def _tray_title(self):
        adm = " [ADM]" if self.is_admin else ""
        hk = "" if self.cfg["hotkey_enabled"] else "  (хоткей выкл)"
        return f"{APP_NAME} {__version__} — {self.shell_name}{adm}{hk} | {self.cwd}"[:127]

    def _tray_menu_spec(self):
        shells = [("item", "shell:" + n, n.upper(), self.shell_key == n, True)
                  for n in sorted(self._available_shells())]
        if not shells:
            shells = [("item", "noop", "ничего не найдено", False, False)]
        alias_items = [("item", "alias:" + n, f"{n}  →  {self.cfg['aliases'][n][:40]}", False, True)
                       for n in sorted(self.cfg["aliases"])[:15]]
        if not alias_items:
            alias_items = [("item", "noop", "пусто — .alias add", False, False)]
        mark_items = [("item", "mark:" + n, f"{n}  →  {self.cfg['bookmarks'][n][-40:]}", False, True)
                      for n in sorted(self.cfg["bookmarks"])[:15]]
        if not mark_items:
            mark_items = [("item", "noop", "пусто — .mark имя", False, False)]
        return [
            ("item", "toggle", "Показать / Скрыть   (] + \\)", False, True),
            ("popup", "Оболочка", shells),
            ("popup", "Быстрые команды", alias_items),
            ("popup", "Папки", mark_items),
            ("item", "settings", "Настройки", False, True),
            ("item", "shot", "Скриншот экрана", False, True),
            ("item", "rescan", "Пересканировать систему", False, True),
            ("item", "kill", "Прервать команду", False, self._busy),
            ("sep",),
            # галочка уже показывает состояние, слова «активен» больше не спорят с ней
            ("item", "hotkey", "Хоткей ] + \\", bool(self.cfg["hotkey_enabled"]), True),
            ("item", "update", "Проверить обновления", False, True),
            ("item", "restart", "Перезапустить", False, True),
            ("item", "admin",
             "Перезапустить от администратора" if not self.is_admin
             else "Уже работает от администратора",
             False, not self.is_admin),
            ("item", "folder", "Папка данных", False, True),
            ("item", "about", "О программе", False, True),
            ("sep",),
            ("item", "quit", "Выход", False, True),
        ]

    def _init_tray(self):
        if self._tray_attempts >= 3:
            return False
        self._tray_attempts += 1
        self._icon_file = prepare_tray_icon(resource_path("icon.ico"),
                                            os.path.join(config_dir(), "tray.ico"))
        self.tray = WinTray(self._tray_title(), self._icon_file,
                            lambda: self._post(self.toggle_window),
                            lambda key: self._post(self._tray_command, key))
        self.tray.set_menu(self._tray_menu_spec())
        ok = self.tray.start()
        if not ok:
            self._tray_error = "Shell_NotifyIcon не сработал, подробности в ghost.log"
            self._post(self._report_tray_error)
        return ok

    def _tray_command(self, key):
        if key.startswith("shell:"):
            self.switch_shell(key[6:])
            return
        if key.startswith("alias:"):
            self.entry.delete(0, "end")
            self.entry.insert(0, key[6:])
            self.show_window()
            self.on_submit()
            return
        if key.startswith("mark:"):
            self.cmd_jump(key[5:])
            self.show_window()
            return
        actions = {
            "toggle": self.toggle_window, "settings": self.open_settings,
            "rescan": lambda: self.cmd_rescan(""), "kill": self.kill_current,
            "hotkey": self.toggle_hotkey, "admin": self.elevate_self,
            "restart": self.restart_app,
            "folder": self.open_config_folder, "quit": self.quit_app,
            "shot": lambda: self.cmd_shot(""),
            "update": lambda: self.check_updates(manual=True),
            "about": lambda: (self.show_window(), self.cmd_about("")),
        }
        action = actions.get(key)
        if action:
            action()

    def _tray_watchdog(self):
        if self._closing:
            return
        if not self._tray_ok():
            if self._tray_attempts < 3:
                self._init_tray()
        else:
            self.tray.set_tooltip(self._tray_title())
        if self.winfo_viewable() and not self._style_ok():
            self._apply_tool_style(self)
        self.after(5000, self._tray_watchdog)

    def refresh_tray(self):
        if self._tray_ok():
            self.tray.set_menu(self._tray_menu_spec())
            self.tray.set_tooltip(self._tray_title())

    def _report_tray_error(self):
        if self._tray_error_shown:
            return
        self._tray_error_shown = True
        self.append_output("\n[Трей не работает]\n  " + self._tray_error +
                           "\n  Окно прячется по ] + \\ и возвращается по нему же.\n", "error")
        self.toggle_output(force_state=True)

    def toggle_hotkey(self):
        self.cfg["hotkey_enabled"] = not self.cfg["hotkey_enabled"]
        self.save_config()
        self.refresh_tray()
        if self.winfo_viewable():
            self.show_inline_error("Хоткей " + ("включён" if self.cfg["hotkey_enabled"] else "выключен"),
                                   ok=True)

    def open_config_folder(self):
        try:
            os.startfile(config_dir())
        except Exception:
            self.append_output(f"[Папка данных: {config_dir()}]\n", "status")

    def move_data(self, path):
        new = move_data_dir(path)
        if self.tray is not None:
            self.tray.icon_path = prepare_tray_icon(resource_path("icon.ico"),
                                                    os.path.join(new, "tray.ico"))
        self.save_config()
        self._load_plugins()
        self.refresh_tray()
        return new

    def restart_app(self, arg=""):
        """Перезапуск без прав администратора.

        Мьютекс заранее НЕ отпускаем: новая копия сама дождётся смерти нашей по PID
        (--wait-parent) и только потом займёт его. Если бы мы отпустили мьютекс до
        старта и Popen упал, приложение осталось бы без защиты от второй копии.
        Оболочку и папку передаём через pending.json — их подхватит _run_pending.
        """
        if self._closing:
            return False
        payload = {"ts": time.time(), "shell": self.shell_key, "cwd": self.cwd, "cmd": ""}
        try:
            write_json_atomic(get_pending_path(), payload)
        except Exception:
            log("перезапуск: pending не записался\n" + traceback.format_exc())
        args = ["--wait-parent", str(os.getpid()),
                "--show" if self.winfo_viewable() else "--hidden"]
        if self._debug:
            args.append("--debug")
        exe = sys.executable
        if FROZEN:
            cmd = [exe] + args
        else:
            # из исходников берём pythonw: ShellExecute с python.exe мигнул бы консолью
            pythonw = os.path.join(os.path.dirname(exe), "pythonw.exe")
            if os.path.isfile(pythonw):
                exe = pythonw
            cmd = [exe, os.path.abspath(__file__)] + args
        try:
            subprocess.Popen(cmd, creationflags=subprocess.CREATE_NO_WINDOW, close_fds=True)
        except Exception as exc:
            self.append_output(f"[перезапуск не удался: {exc}]\n", "error")
            self.toggle_output(force_state=True)
            return False
        self.quit_app()
        return True

    def _hotkey_allowed(self):
        if not self.cfg["hotkey_enabled"]:
            return False
        if self.cfg["hotkey_pause_fullscreen"] and foreground_is_fullscreen():
            return False
        return True

    def _init_hotkeys(self):
        if self._hotkey_hook is not None:
            return

        def on_key_event(event):
            try:
                code = event.scan_code
                if event.event_type == keyboard.KEY_DOWN:
                    if code in HOTKEY_SCAN:
                        if not self._pressed:
                            self._chord_start = time.time()
                            self._chord_clean = True
                        self._pressed.add(code)
                        if len(self._pressed) == 2 and not self._hotkey_active and self._chord_clean:
                            gap = (time.time() - self._chord_start) * 1000
                            if gap <= self.cfg["hotkey_chord_ms"] and self._hotkey_allowed():
                                self._hotkey_active = True
                                self._hotkey_ts = time.time()
                                self._post(self.toggle_window)
                    elif self._pressed:
                        self._chord_clean = False
                elif event.event_type == keyboard.KEY_UP:
                    self._pressed.discard(code)
                    if code in HOTKEY_SCAN:
                        self._hotkey_active = False
                        self._chord_clean = True
            except Exception:
                pass

        try:
            self._hotkey_hook = keyboard.hook(on_key_event)
        except Exception:
            log("хоткей:\n" + traceback.format_exc())
            self._hotkey_hook = None

    def _post(self, fn, *args):
        self._ui_queue.put((fn, args))

    def _push_output(self, text):
        with self._out_lock:
            self._out_parts.append(text)

    def _pump(self):
        if self._closing:
            return
        with self._out_lock:
            chunk = "".join(self._out_parts)
            self._out_parts.clear()
        if chunk:
            self.append_output(chunk)
        try:
            while True:
                fn, args = self._ui_queue.get_nowait()
                try:
                    fn(*args)
                except Exception:
                    log("очередь UI:\n" + traceback.format_exc())
        except queue.Empty:
            pass
        self.after(40 if self.winfo_viewable() else 120, self._pump)

    def load_config(self):
        raw = {}
        path = get_config_path()
        if os.path.exists(path):
            try:
                with open(path, "r", encoding="utf-8") as f:
                    raw = json.load(f)
            except Exception:
                log("конфиг битый, беру значения по умолчанию")
                raw = {}
        if not isinstance(raw, dict):
            raw = {}
        return migrate_old_shells(normalize_config(raw), raw)

    def save_config(self):
        try:
            write_json_atomic(get_config_path(), self.cfg)
        except Exception:
            log("запись конфига:\n" + traceback.format_exc())

    def _load_history(self):
        try:
            with open(get_history_path(), "r", encoding="utf-8") as f:
                lines = [ln.rstrip("\n") for ln in f if ln.strip()]
            return lines[-int(self.cfg["history_size"]):]
        except Exception:
            return []

    def _save_history(self):
        try:
            tmp = get_history_path() + ".tmp"
            with open(tmp, "w", encoding="utf-8") as f:
                f.write("\n".join(self.cmd_history[-int(self.cfg["history_size"]):]))
            os.replace(tmp, get_history_path())
        except Exception:
            pass

    def _remember(self, cmd):
        if not self.cmd_history or self.cmd_history[-1] != cmd:
            self.cmd_history.append(cmd)
            self.cmd_history = self.cmd_history[-int(self.cfg["history_size"]):]
            self._save_history()
        self.history_index = -1

    def _resolve_font(self, name):
        if self._font_cache is None:
            try:
                self._font_cache = set(tkfont.families(self))
            except Exception:
                self._font_cache = set()
        for candidate in (name, "Consolas", "Cascadia Mono", "Courier New"):
            if candidate and (not self._font_cache or candidate in self._font_cache):
                return candidate
        return "TkFixedFont"

    def apply_config(self, initial=False):
        c = self.cfg
        self.attributes("-topmost", bool(c["topmost"]))
        self.attributes("-alpha", float(c["alpha"]))
        self.configure(fg_color=c["bg_color"])
        fam = self._resolve_font(c["font_family"])
        self.mode_label.configure(font=(fam, int(c["input_font_size"]), "bold"))
        self.entry.configure(font=(fam, int(c["input_font_size"])),
                             text_color=c["input_text_color"],
                             placeholder_text_color=c["placeholder_color"])
        self.hint_label.configure(font=(fam, max(8, int(c["input_font_size"]) - 1)))
        self.entry.ph_set(self._placeholder, c["placeholder_color"])

        self.output_frame.configure(fg_color=c["output_bg_color"])
        self.output_box.configure(font=(fam, int(c["output_font_size"])),
                                  text_color=c["output_text_color"])
        self.autoscroll = bool(c["autoscroll"])
        self._config_tags()
        wd = c.get("work_dir") or ""
        if initial or wd != self._applied_work_dir:
            if wd and os.path.isdir(wd):
                self.cwd = wd
            self._applied_work_dir = wd
        self.shells = self._build_shell_map()
        if initial or self.shell_key not in self._available_shells():
            self.switch_shell(self._pick_default_shell(), silent=True)
        self._update_mode_label()
        self._apply_geometry()
        self.refresh_tray()

    def _config_tags(self):
        box = self._box()
        try:
            box.tag_config("prompt", foreground=self.shell_color)
            box.tag_config("error", foreground=self.cfg["admin_color"])
            box.tag_config("status", foreground=self.cfg["placeholder_color"])
            box.tag_config("ok", foreground=self.cfg["accent_color"])
        except Exception:
            pass

    def _setup_ui(self):
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(1, weight=1)
        self.top_bar = ctk.CTkFrame(self, fg_color="transparent", height=46)
        self.top_bar.grid(row=0, column=0, sticky="ew")
        self.top_bar.grid_columnconfigure(1, weight=1)
        try:
            self.top_bar._canvas.configure(cursor="fleur")
        except Exception:
            pass
        self.mode_label = ctk.CTkLabel(self.top_bar, text="CMD >", font=("Consolas", 13, "bold"),
                                       text_color="#4ade80", width=110, cursor="fleur")
        self.mode_label.grid(row=0, column=0, padx=(10, 4), pady=8, sticky="ns")
        # штатный placeholder не используем вовсе: CTkEntry держит его как настоящий
        # текст внутри поля, который можно выделить и стереть
        self.entry = GhostEntry(self.top_bar, font=("Consolas", 13), border_width=0,
                                fg_color="transparent", text_color="#ffffff",
                                placeholder_text_color="#9494a0")
        self.entry.grid(row=0, column=1, padx=4, pady=8, sticky="ew")
        self.hint_label = ctk.CTkLabel(self.top_bar, text="", font=("Consolas", 11),
                                       text_color="#9494a0")
        self.hint_label.grid(row=0, column=1, sticky="e", padx=(0, 10))
        self.hint_label.bind("<Button-1>", lambda e: (self.entry.focus_set(), self.accept_ghost()))
        try:
            self.hint_label._canvas.configure(cursor="xterm")
        except Exception:
            pass

        # подсказка — отдельный лейбл поверх поля слева, клики сквозь него уходят в поле
        self.ph_label = ctk.CTkLabel(self.top_bar, text="", font=("Consolas", 13),
                                     text_color="#9494a0", anchor="w", fg_color="transparent")
        self.ph_label.grid(row=0, column=1, sticky="w", padx=(8, 0))
        self.ph_label.bind("<Button-1>", lambda e: self.entry.focus_set())
        controls = ctk.CTkFrame(self.top_bar, fg_color="transparent")
        controls.grid(row=0, column=2, padx=(0, 6), pady=4, sticky="ns")
        self.settings_btn = ctk.CTkLabel(controls, text="⚙", font=("Segoe UI Symbol", 13),
                                         text_color="#888888", width=22, cursor="hand2")
        self.settings_btn.pack(side="left", padx=(0, 2))
        self.toggle_out_btn = ctk.CTkLabel(controls, text="▼", font=("Arial", 11, "bold"),
                                           text_color="#888888", width=22, cursor="hand2")
        self.toggle_out_btn.pack(side="left", padx=(0, 2))
        self.stop_btn = ctk.CTkLabel(controls, text="■", font=("Arial", 12),
                                     text_color="#52525b", width=22, cursor="hand2")
        self.stop_btn.pack(side="left", padx=(0, 2))
        self.close_btn = ctk.CTkLabel(controls, text="✕", font=("Arial", 12, "bold"),
                                      text_color="#888888", width=20, cursor="hand2")
        self.close_btn.pack(side="left")
        self.output_frame = ctk.CTkFrame(self, fg_color="#121214", corner_radius=6)
        self.output_frame.grid_columnconfigure(0, weight=1)
        self.output_frame.grid_rowconfigure(0, weight=1)
        self.output_box = ctk.CTkTextbox(self.output_frame, font=("Consolas", 12),
                                         fg_color="transparent", text_color="#d4d4d8",
                                         wrap="word", activate_scrollbars=True)
        self.output_box.grid(row=0, column=0, padx=8, pady=(6, 14), sticky="nsew")
        # вывод остаётся normal: в disabled Tk не даёт нормально выделять и копировать
        self.output_box.configure(state="normal")
        self._make_output_readonly()
        self.grip = ctk.CTkLabel(self, text="◢", font=("Segoe UI Symbol", 11), text_color="#52525b",
                                 width=16, height=16, cursor="size_nw_se")
        self.grip.place(relx=1.0, rely=1.0, anchor="se")

    def _bind_events(self):
        self.entry.bind("<Return>", self.on_submit)
        self.entry.bind("<Control-Shift-Return>", self.on_submit)
        self.entry.bind("<Up>", self.history_up)
        self.entry.bind("<Down>", self.history_down)
        self.entry.bind("<Tab>", self.on_tab)
        self.entry.bind("<Control-Tab>", self.cycle_shell)
        self.entry.bind("<Control-r>", self.open_history_search)
        self.entry.bind("<KeyPress>", self._on_key_press)
        self.entry.bind("<KeyRelease>", self._update_ghost_hint)
        self.entry.bind("<Control-e>", self.accept_ghost)
        self.entry.bind("<Right>", self.accept_ghost_at_end)
        self.entry.bind("<Control-BackSpace>", self.delete_word_back)
        self.entry.bind("<Control-l>",
                        lambda e: (self.entry.delete(0, "end"), self._refresh_placeholder(), "break")[2])
        self.entry.bind("<Control-u>",
                        lambda e: (self.entry.delete(0, "end"), self._refresh_placeholder(), "break")[2])
        self.entry.bind("<Control-Shift-C>", lambda e: (self.on_copy(), "break")[1])
        self.entry.bind("<Control-Shift-K>", lambda e: (self.kill_current(), "break")[1])
        self.bind("<Escape>", self.on_escape)
        self.bind("<FocusOut>", self.on_focus_out)
        self.bind("<Control-Tab>", self.cycle_shell)
        for w in (self, self.top_bar, self.entry, self.mode_label, self.output_frame, self.output_box):
            w.bind("<Control-MouseWheel>", self._on_opacity_wheel)
        self.settings_btn.bind("<Button-1>", lambda e: self.open_settings())
        self.toggle_out_btn.bind("<Button-1>", lambda e: self.toggle_output())
        self.stop_btn.bind("<Button-1>", lambda e: self.kill_current())
        self.close_btn.bind("<Button-1>", lambda e: self.hide_to_tray())
        for btn, hover in ((self.settings_btn, "#ffffff"), (self.toggle_out_btn, "#ffffff"),
                           (self.close_btn, "#ef4444")):
            btn.bind("<Enter>", lambda e, b=btn, c=hover: b.configure(text_color=c))
            btn.bind("<Leave>", lambda e, b=btn: b.configure(text_color="#888888"))
        self.mode_label.bind("<Button-3>", self.show_shell_menu)
        self.top_bar.bind("<Button-3>", self.show_shell_menu)
        for widget in (self, self.top_bar, self.mode_label):
            widget.bind("<ButtonPress-1>", self.start_move)
            widget.bind("<B1-Motion>", self.do_move)
            widget.bind("<ButtonRelease-1>", self.stop_move)
        self.grip.bind("<ButtonPress-1>", self.start_resize)
        self.grip.bind("<B1-Motion>", self.do_resize)
        self.grip.bind("<ButtonRelease-1>", self.stop_resize)

    def _box(self):
        return getattr(self.output_box, "_textbox", self.output_box)

    def _inner_entry(self):
        return getattr(self.entry, "_entry", self.entry)

    def open_settings(self):
        if self.settings_win is not None and self.settings_win.winfo_exists():
            self.settings_win.lift()
            self.settings_win.focus_force()
            return
        self.settings_win = SettingsWindow(self)

    def show_shell_menu(self, event=None):
        fam = self._resolve_font(self.cfg["font_family"])
        menu = tk.Menu(self, tearoff=0, bg="#18181b", fg="#e4e4e7",
                       activebackground="#27272a", activeforeground="#ffffff",
                       bd=0, relief="flat", font=(fam, 11))
        var = tk.StringVar(value=self.shell_key)
        available = self._available_shells()
        for name, info in sorted(available.items()):
            menu.add_radiobutton(label=f"{name.upper():<7} {os.path.basename(info['exe'])}",
                                 value=name, variable=var,
                                 foreground=info.get("color", "#e4e4e7"),
                                 activeforeground=info.get("color", "#ffffff"),
                                 command=lambda n=name: self.switch_shell(n))
        missing = [e for e in SHELL_CATALOG if e["key"] not in available]
        if missing:
            menu.add_separator()
            for entry in missing:
                menu.add_command(label=f"{entry['key'].upper():<7} не установлен", state="disabled")
        menu.add_separator()
        menu.add_command(label="Список и пути (.shells)", command=lambda: self.cmd_shells(""))
        menu.add_command(label="Пересканировать систему", command=lambda: self.cmd_rescan(""))
        menu.add_command(label="Настройки", command=self.open_settings)
        try:
            menu.tk_popup(event.x_root if event else self.winfo_pointerx(),
                          event.y_root if event else self.winfo_pointery())
        finally:
            menu.grab_release()

    def cycle_shell(self, event=None):
        names = sorted(self._available_shells())
        if names:
            idx = (names.index(self.shell_key) + 1) % len(names) if self.shell_key in names else 0
            self.switch_shell(names[idx])
        return "break"

    def on_escape(self, event=None):
        if self.output_visible and self.cfg["esc_collapses_first"]:
            self.toggle_output(force_state=False)
        else:
            self.hide_to_tray()

    def on_focus_out(self, event=None):
        if not self.cfg["hide_on_focus_loss"] or self._dragging or self._closing:
            return
        if self.settings_win is not None and self.settings_win.winfo_exists():
            return
        if self._update_win is not None and self._update_win.winfo_exists():
            return
        self.after(200, self._check_focus)

    def _check_focus(self):
        if self._closing or not self.cfg["hide_on_focus_loss"] or self._dragging:
            return
        try:
            if self.focus_displayof() is None and self.winfo_viewable():
                self.hide_to_tray()
        except Exception:
            pass

    def _on_key_press(self, event):
        if event.keysym != "Tab":
            self._tab_state = None
        ch = event.char
        if ch and ch in HOTKEY_CHARS:
            self._typed_hotkey.append((time.time(), ch))
            if self._hotkey_active or time.time() - self._hotkey_ts < 0.25:
                return "break"

    def _clean_trailing_hotkey_chars(self):
        # хоткей набирается теми же клавишами, что и текст: убираем хвост ] и \ из строки
        if time.time() - self._hotkey_ts > 0.8:
            return
        txt = self.entry.get()
        if not txt:
            return
        now = time.time()
        recent = {c for t, c in self._typed_hotkey if now - t < 0.8}
        cleaned, removed = txt, 0
        while cleaned and removed < 2 and cleaned[-1] in recent:
            cleaned = cleaned[:-1]
            removed += 1
        if removed:
            self.entry.delete(0, "end")
            self.entry.insert(0, cleaned)
            self._refresh_placeholder()

    def _last_token(self, txt):
        """Начало последнего слова и его текст, с учётом кавычек."""
        in_q = False
        last_space = -1
        for i, ch in enumerate(txt):
            if ch == '"':
                in_q = not in_q
            elif ch == " " and not in_q:
                last_space = i
        start = last_space + 1
        tok = txt[start:]
        if tok.startswith('"'):
            tok = tok[1:]
            if tok.endswith('"'):
                tok = tok[:-1]
        return start, tok

    def _path_candidates(self, partial):
        raw = os.path.expanduser(os.path.expandvars(partial))
        if raw.endswith(("\\", "/")):
            d, base = raw, ""
        else:
            d, base = os.path.split(raw)
        if re.fullmatch(r"[A-Za-z]:", d or ""):
            search = d + os.sep
        elif d and not os.path.isabs(d):
            search = os.path.join(self.cwd, d)
        elif d:
            search = d
        else:
            search = self.cwd
        try:
            names = os.listdir(search)
        except OSError:
            return []
        low = base.lower()
        out = []
        for n in sorted(names):
            if not n.lower().startswith(low):
                continue
            full = os.path.join(d, n) if d else n
            is_dir = os.path.isdir(os.path.join(search, n))
            if is_dir:
                full += os.sep
            if " " in full:
                full = '"' + full + '"'
            out.append((full, is_dir))
        return out

    def _insert_tab(self, st):
        val = st["items"][st["idx"]]
        st["last"] = val
        st["dir"] = val.endswith(os.sep) or val.endswith(os.sep + '"')
        self.entry.delete(0, "end")
        self.entry.insert(0, val)
        self._inner_entry().icursor("end")
        self._refresh_placeholder()

    def on_tab(self, event):
        txt = self.entry.get()
        st = self._tab_state
        if st and txt == st["last"]:
            if st["dir"] and len(st["items"]) == 1:
                self._tab_state = None   # единственный каталог — проваливаемся внутрь
            else:
                st["idx"] = (st["idx"] + 1) % len(st["items"])
                self._insert_tab(st)
                return "break"
        self._tab_state = None
        if " " in txt:
            head, _, tail = txt.partition(" ")
            if head.lower() in (".j", ".jump") and '"' not in tail:
                matches = [n for n in sorted(self.cfg["bookmarks"]) if n.startswith(tail.lower())]
                if matches:
                    self.entry.delete(0, "end")
                    self.entry.insert(0, head + " " + matches[0])
                return "break"
            start, partial = self._last_token(txt)
            cands = self._path_candidates(partial)
            if cands:
                self._tab_state = {"items": [txt[:start] + c for c, _ in cands],
                                   "idx": 0, "last": "", "dir": False}
                self._insert_tab(self._tab_state)
            return "break"
        if not txt:
            return "break"
        if txt.startswith("."):
            variants = sorted(list(self._dots) + list(self._plugin_cmds)
                              + ["." + s for s in self.shells])
        else:
            variants = sorted(self.cfg["aliases"])
        matches = [v for v in variants if v.startswith(txt.lower())]
        if matches:
            idx = (matches.index(txt.lower()) + 1) % len(matches) if txt.lower() in matches else 0
            self.entry.delete(0, "end")
            self.entry.insert(0, matches[idx])
            return "break"
        cands = self._path_candidates(txt)
        if cands:
            self._tab_state = {"items": [c for c, _ in cands], "idx": 0, "last": "", "dir": False}
            self._insert_tab(self._tab_state)
        return "break"

    def open_history_search(self, event=None):
        if self._hist_win is not None and self._hist_win.winfo_exists():
            self._hist_win.focus_force()
            return "break"
        fam = self._resolve_font(self.cfg["font_family"])
        win = ctk.CTkToplevel(self)
        self._hist_win = win
        win.overrideredirect(True)
        win.attributes("-topmost", True)
        win.configure(fg_color=self.cfg["bg_color"])
        w = min(520, int(self.cfg["width"]))
        s = self._scale()
        x, y = self._clamp_pos(int(self.winfo_x() / s),
                               int(self.winfo_y() / s) + int(self.cfg["collapsed_height"]) + 6, w, 300)
        win.geometry(f"{w}x300+{x}+{y}")
        ent = ctk.CTkEntry(win, placeholder_text="поиск по истории…  Enter — взять, Esc — закрыть",
                           font=(fam, 12), fg_color="#18181b", border_color="#3f3f46",
                           text_color=self.cfg["input_text_color"])
        ent.pack(fill="x", padx=8, pady=8)
        lb = tk.Listbox(win, bg=self.cfg["output_bg_color"], fg=self.cfg["output_text_color"],
                        selectbackground="#22c55e", selectforeground="#000000",
                        bd=0, highlightthickness=0, activestyle="none", font=(fam, 11))
        lb.pack(fill="both", expand=True, padx=8, pady=(0, 8))
        items = list(dict.fromkeys(reversed(self.cmd_history)))

        def refresh(e=None):
            if e is not None and e.keysym in ("Up", "Down", "Return", "Escape"):
                return
            q = ent.get().lower()
            lb.delete(0, "end")
            for it in items:
                if q in it.lower():
                    lb.insert("end", it)
            if lb.size():
                lb.selection_set(0)

        def close():
            self._hist_win = None
            try:
                win.destroy()
            except Exception:
                pass
            self.entry.focus_set()

        def accept(_=None):
            sel = lb.curselection()
            if sel:
                self.entry.delete(0, "end")
                self.entry.insert(0, lb.get(sel[0]))
                self._inner_entry().icursor("end")
            close()
            self._update_ghost_hint()
            return "break"

        def move(delta):
            n = lb.size()
            if not n:
                return
            sel = lb.curselection()
            i = (sel[0] if sel else 0) + delta
            i = max(0, min(n - 1, i))
            lb.selection_clear(0, "end")
            lb.selection_set(i)
            lb.see(i)

        def up(_):
            move(-1)
            return "break"

        def down(_):
            move(1)
            return "break"

        ent.bind("<KeyRelease>", refresh)
        ent.bind("<Return>", accept)
        ent.bind("<Escape>", lambda e: close())
        ent.bind("<Up>", up)
        ent.bind("<Down>", down)
        lb.bind("<Return>", accept)
        lb.bind("<Double-Button-1>", accept)
        lb.bind("<Escape>", lambda e: close())
        lb.bind("<Up>", up)
        lb.bind("<Down>", down)
        win.bind("<Escape>", lambda e: close())
        refresh()
        self._apply_tool_style(win)
        ent.focus_set()
        return "break"

    def _expand_alias(self, cmd):
        parts = cmd.split(None, 1)
        head = parts[0].lower()
        rest = parts[1] if len(parts) > 1 else ""
        template = self.cfg["aliases"].get(head)
        if not template:
            return cmd, False
        if "{args}" in template:
            result = template.replace("{args}", rest)
        else:
            result = template + (" " + rest if rest else "")
        return result.replace("{cwd}", self.cwd).strip(), True

    def _recall_history(self, cmd):
        if cmd == "!!":
            return self.cmd_history[-1] if self.cmd_history else None
        if cmd.startswith("!") and len(cmd) > 1 and " " not in cmd:
            needle = cmd[1:].lower()
            for item in reversed(self.cmd_history):
                if needle in item.lower():
                    return item
        return None

    def _find_history_match(self, prefix):
        low = prefix.lower()
        for item in reversed(self.cmd_history):
            if item.lower().startswith(low) and item != prefix:
                return item
        return None

    def _pick_placeholder(self):
        variants = [p for p in PLACEHOLDERS if p != self._placeholder]
        self._placeholder = random.choice(variants or list(PLACEHOLDERS))
        self.entry.ph_set(self._placeholder, self.cfg["placeholder_color"])

    def _refresh_placeholder(self, event=None):
        self.entry.ph_refresh()


    def _update_ghost_hint(self, event=None):
        self._refresh_placeholder()
        if event is not None and event.keysym in ("Return", "Escape", "Tab", "Up", "Down",
                                                  "Left", "Right"):
            return
        self._ghost = ""
        if self._status_after_id:
            return          # тост живёт свои 2.5 секунды, подсказка его не перетирает
        self.hint_label.configure(text="")
        if not self.cfg["ghost_hint"]:
            return
        txt = self.entry.get()
        if len(txt) < 2:
            return
        match = self._find_history_match(txt)
        if match:
            self._ghost = match[len(txt):]
            self.hint_label.configure(text=self._ghost[:40] + "  →",
                                      text_color=self.cfg["placeholder_color"])

    def accept_ghost(self, event=None):
        if not self._ghost:
            return None
        self.entry.insert("end", self._ghost)
        self._inner_entry().icursor("end")
        self._ghost = ""
        self.hint_label.configure(text="")
        self._refresh_placeholder()
        return "break"

    def accept_ghost_at_end(self, event=None):
        try:
            at_end = self._inner_entry().index("insert") == len(self.entry.get())
        except Exception:
            at_end = False
        if self._ghost and at_end:
            return self.accept_ghost()
        return None

    def delete_word_back(self, event=None):
        pos = self._inner_entry().index("insert")
        head = self.entry.get()[:pos].rstrip()
        cut = 0
        for sep in (" ", "\\", "/"):
            cut = max(cut, head.rfind(sep) + 1)
        self.entry.delete(cut, pos)
        self._update_ghost_hint()
        return "break"

    def history_up(self, event):
        if not self.cmd_history:
            return "break"
        if self.history_index < len(self.cmd_history) - 1:
            self.history_index += 1
            self.entry.delete(0, "end")
            self.entry.insert(0, self.cmd_history[-(self.history_index + 1)])
        self._update_ghost_hint()
        return "break"

    def history_down(self, event):
        if self.history_index > 0:
            self.history_index -= 1
            self.entry.delete(0, "end")
            self.entry.insert(0, self.cmd_history[-(self.history_index + 1)])
        elif self.history_index == 0:
            self.history_index = -1
            self.entry.delete(0, "end")
        self._update_ghost_hint()
        return "break"

    def _capture_clipboard(self):
        if not self.cfg.get("clipboard_history", True):
            return
        try:
            text = self.clipboard_get()
        except Exception:
            return
        if text and (not self._clips or self._clips[0] != text):
            self._clips.appendleft(text)

    _RO_NAV = {"Left", "Right", "Up", "Down", "Home", "End", "Prior", "Next",
               "Shift_L", "Shift_R", "Control_L", "Control_R", "Alt_L", "Alt_R",
               "Caps_Lock", "Escape", "Tab", "Insert", "Win_L", "Win_R"}

    def _make_output_readonly(self):
        # вывод остаётся normal, иначе Tk не даёт выделять мышью; правку глушим биндами
        box = self._box()
        box.configure(state="normal", cursor="xterm", insertwidth=0,
                      exportselection=False, takefocus=True)
        box.bind("<Key>", self._ro_key)
        for seq in ("<<Paste>>", "<<Cut>>", "<<Undo>>", "<<Redo>>", "<<Clear>>",
                    "<BackSpace>", "<Delete>", "<Return>", "<KP_Enter>", "<Button-2>"):
            box.bind(seq, lambda e: "break")
        box.bind("<Control-c>", self.on_copy)
        box.bind("<Control-Shift-C>", self.on_copy)
        box.bind("<Control-Insert>", self.on_copy)
        box.bind("<Control-a>", self.on_select_all)
        box.bind("<Button-3>", self._output_menu)
        box.bind("<ButtonRelease-1>", self._maybe_copy_on_select)

    def _ro_key(self, event):
        if event.state & 0x4:
            ok = ("c", "a", "insert", "left", "right", "up", "down",
                  "home", "end", "prior", "next")
            return None if event.keysym.lower() in ok else "break"
        return None if event.keysym in self._RO_NAV else "break"

    def append_output(self, text, tag=None):
        box = self._box()
        try:
            box.insert("end", text, tag) if tag else box.insert("end", text)
        except Exception:
            box.insert("end", text)
        try:
            lines = int(box.index("end-1c").split(".")[0])
            limit = int(self.cfg["max_output_lines"])
            if lines > limit:
                box.delete("1.0", f"{lines - limit + 1}.0")
        except Exception:
            pass
        if self.autoscroll:
            box.see("end")

    def clear_output(self):
        with self._out_lock:
            self._out_parts.clear()
        self._box().delete("1.0", "end")

    def show_inline_error(self, message, ok=False):
        if self._status_after_id:
            self.after_cancel(self._status_after_id)
            self._end_status()
        self.entry.ph_hold(True)
        text = str(message)
        if len(text) > 34:
            text = text[:33] + "…"
        self._status_restore = self._update_ghost_hint
        self.hint_label.configure(text=text,
                                  text_color=self.cfg["accent_color"] if ok
                                  else self.cfg["admin_color"])
        self._status_after_id = self.after(2500, self._end_status)

    def _end_status(self):
        self._status_after_id = None
        self.entry.ph_hold(False)
        self._pick_placeholder()
        if self._status_restore:
            try:
                self._status_restore()
            except Exception:
                pass
            self._status_restore = None


    def _to_clipboard(self, text):
        if not text:
            self.show_inline_error("Нечего копировать")
            return
        try:
            self.clipboard_clear()
            self.clipboard_append(text)
            self._capture_clipboard()
            self.show_inline_error(f"Скопировано: {len(text)}", ok=True)
        except Exception as exc:
            self.append_output(f"[буфер: {exc}]\n", "error")

    def _last_block(self):
        box = self._box()
        ranges = box.tag_ranges("prompt")
        if ranges:
            return box.get(ranges[-2], "end-1c").rstrip()
        return box.get("1.0", "end-1c").rstrip()

    def on_copy(self, event=None):
        try:
            text = self._box().get("sel.first", "sel.last")
        except Exception:
            text = ""
        self._to_clipboard(text or self._last_block())
        return "break"

    def on_select_all(self, event=None):
        box = self._box()
        box.tag_add("sel", "1.0", "end-1c")
        box.see("end")
        return "break"

    def _maybe_copy_on_select(self, event=None):
        if not self.cfg.get("copy_on_select", False):
            return
        try:
            text = self._box().get("sel.first", "sel.last")
        except Exception:
            return
        if text:
            self._to_clipboard(text)

    def _toggle_copy_on_select(self):
        self.cfg["copy_on_select"] = not self.cfg.get("copy_on_select", False)
        self.save_config()
        self.show_inline_error("Автокопирование " + ("вкл" if self.cfg["copy_on_select"] else "выкл"),
                               ok=True)


    def _output_menu(self, event=None):
        fam = self._resolve_font(self.cfg["font_family"])
        m = tk.Menu(self, tearoff=0, bg="#18181b", fg="#e4e4e7",
                    activebackground="#27272a", activeforeground="#ffffff",
                    bd=0, relief="flat", font=(fam, 11))
        has_sel = bool(self._box().tag_ranges("sel"))
        m.add_command(label="Копировать выделенное   Ctrl+C",
                      state="normal" if has_sel else "disabled", command=self.on_copy)
        m.add_command(label="Копировать последний вывод",
                      command=lambda: self._to_clipboard(self._last_block()))
        m.add_command(label="Копировать всё",
                      command=lambda: self._to_clipboard(self._box().get("1.0", "end-1c").rstrip()))
        m.add_command(label="Выделить всё   Ctrl+A", command=self.on_select_all)
        m.add_separator()
        m.add_command(label="Найти в выводе (.grep)",
                      command=lambda: (self.entry.delete(0, "end"),
                                       self.entry.insert(0, ".grep "),
                                       self.entry.focus_set(),
                                       self._refresh_placeholder()))
        self.entry.configure(text_color=self.cfg["input_text_color"])
        m.add_command(label="Сохранить в файл (.save)", command=lambda: self.cmd_save(""))
        m.add_command(label="Очистить вывод", command=self.clear_output)
        m.add_separator()
        mark = "✓ " if self.cfg.get("copy_on_select") else "   "
        m.add_command(label=mark + "Копировать сразу при выделении",
                      command=self._toggle_copy_on_select)
        try:
            m.tk_popup(event.x_root, event.y_root)
        finally:
            m.grab_release()

    def _scale(self):
        try:
            return float(self._get_window_scaling()) or 1.0
        except Exception:
            return 1.0

    def _clamp_pos(self, x, y, w, h):
        s = self._scale()
        vx, vy, vw, vh = virtual_screen()
        vx, vy, vw, vh = vx / s, vy / s, vw / s, vh / s
        return int(min(max(x, vx - w + 80), vx + vw - 80)), int(min(max(y, vy), vy + vh - 40))

    def _apply_geometry(self):
        w = int(self.cfg["width"])
        h = int(self.cfg["expanded_height"] if self.output_visible else self.cfg["collapsed_height"])
        if self.cfg["center_on_open"] or self.cfg["last_x"] is None or self.cfg["last_y"] is None:
            self.center_window(w, h)
        else:
            x, y = self._clamp_pos(int(self.cfg["last_x"]), int(self.cfg["last_y"]), w, h)
            self.geometry(f"{w}x{h}+{x}+{y}")

    def center_window(self, width=None, height=None):
        s = self._scale()
        w = int(width or self.cfg["width"])
        h = int(height or (self.cfg["expanded_height"]
                           if self.output_visible else self.cfg["collapsed_height"]))
        self.geometry(f"{w}x{h}+{int((self.winfo_screenwidth() / s - w) / 2)}"
                      f"+{int((self.winfo_screenheight() / s - h) / 2)}")

    def _save_position(self):
        s = self._scale()
        self.cfg["last_x"] = int(self.winfo_x() / s)
        self.cfg["last_y"] = int(self.winfo_y() / s)

    def toggle_output(self, force_state=None):
        target = (not self.output_visible) if force_state is None else force_state
        if target == self.output_visible:
            return
        self.output_visible = target
        w = int(self.cfg["width"])
        if self.output_visible:
            self.output_frame.grid(row=1, column=0, padx=8, pady=(0, 8), sticky="nsew")
            self.toggle_out_btn.configure(text="▲")
            h = int(self.cfg["expanded_height"])
        else:
            self.output_frame.grid_forget()
            self.toggle_out_btn.configure(text="▼")
            h = int(self.cfg["collapsed_height"])
        s = self._scale()
        x, y = self._clamp_pos(int(self.winfo_x() / s), int(self.winfo_y() / s), w, h)
        self.geometry(f"{w}x{h}+{x}+{y}")
        self.grip.lift()

    # Перетаскивание разрешено только за панель и имя оболочки. Иначе бинды на всём окне
    # перехватывают мышь у вывода и строки ввода и ломают выделение текста.
    _DRAG_SOURCES = None

    def _drag_ok(self, event):
        # Тащить можно за имя оболочки и за пустую полосу панели. Поле ввода, вывод,
        # кнопки и подсказка не участвуют: у них свои действия и выделение текста.
        w = event.widget
        if self._inside(w, self.mode_label):
            return True
        return w in (getattr(self.top_bar, "_canvas", None), getattr(self, "_canvas", None))

    @staticmethod
    def _inside(widget, container):
        w = widget
        while w is not None:
            if w is container:
                return True
            master = getattr(w, "master", None)
            if master is w:
                break
            w = master
        return False

    def start_move(self, event):
        if not self._drag_ok(event):
            return
        self._dragging = True
        self._drag_x = event.x
        self._drag_y = event.y

    def do_move(self, event):
        if not self._dragging or not self._drag_ok(event):
            return
        s = self._scale()
        x = self.winfo_x() + (event.x - self._drag_x)
        y = self.winfo_y() + (event.y - self._drag_y)
        self.geometry(f"+{int(x / s)}+{int(y / s)}")

    def stop_move(self, event):
        if not self._dragging or not self._drag_ok(event):
            return
        self._dragging = False
        self._save_position()
        self.save_config()

    def start_resize(self, event):
        self._dragging = True
        self._drag_x = event.x_root
        self._drag_y = event.y_root
        self._start_w = self.cfg["width"]
        self._start_h = (self.cfg["expanded_height"]
                         if self.output_visible else self.cfg["collapsed_height"])

    def do_resize(self, event):
        s = self._scale()
        dx = (event.x_root - self._drag_x) / s
        dy = (event.y_root - self._drag_y) / s
        new_w = int(max(INT_LIMITS["width"][0], self._start_w + dx))
        self.cfg["width"] = new_w
        if self.output_visible:
            new_h = int(max(INT_LIMITS["expanded_height"][0], self._start_h + dy))
            self.cfg["expanded_height"] = new_h
            self.geometry(f"{new_w}x{new_h}")
        else:
            self.geometry(f"{new_w}x{int(self.cfg['collapsed_height'])}")

    def stop_resize(self, event):
        self._dragging = False
        self.save_config()

    def _on_opacity_wheel(self, event):
        step = 0.05 if event.delta > 0 else -0.05
        self.cfg["alpha"] = round(max(0.20, min(1.0, self.cfg["alpha"] + step)), 2)
        self.attributes("-alpha", self.cfg["alpha"])
        self.save_config()
        self.show_inline_error(f"Прозрачность {int(self.cfg['alpha'] * 100)}%", ok=True)
        return "break"

    def _window_handle(self):
        hwnd = self.winfo_id()
        return _u32.GetParent(hwnd) or hwnd

    def _is_foreground(self):
        try:
            fg = _u32.GetForegroundWindow()
            if not fg:
                return False
            hwnd = self.winfo_id()
            return fg in (hwnd, _u32.GetParent(hwnd))
        except Exception:
            return False

    def _bring_to_front(self):
        try:
            hwnd = self._window_handle()
            _u32.ShowWindow(hwnd, SW_SHOW)
            fg = _u32.GetForegroundWindow()
            my_tid = _k32.GetCurrentThreadId()
            fg_tid = _u32.GetWindowThreadProcessId(fg, None) if fg else 0
            attached = False
            if fg_tid and fg_tid != my_tid:
                attached = bool(_u32.AttachThreadInput(my_tid, fg_tid, True))
            _u32.BringWindowToTop(hwnd)
            _u32.SetForegroundWindow(hwnd)
            _u32.SetActiveWindow(hwnd)
            if attached:
                _u32.AttachThreadInput(my_tid, fg_tid, False)
            if not self.cfg["topmost"]:
                _u32.SetWindowPos(hwnd, HWND_TOPMOST, 0, 0, 0, 0, SWP_RAISE)
                _u32.SetWindowPos(hwnd, HWND_NOTOPMOST, 0, 0, 0, 0, SWP_RAISE)
        except Exception:
            log("подъём окна:\n" + traceback.format_exc())

    def toggle_window(self):
        if self._closing:
            return
        self._clean_trailing_hotkey_chars()
        if self.winfo_viewable() and self._is_foreground():
            self.hide_to_tray()
        else:
            self.show_window()

    def show_window(self):
        if self._closing:
            return
        was_hidden = not self.winfo_viewable()
        self.deiconify()
        if not self.overrideredirect():
            self.overrideredirect(True)
        if was_hidden:
            self._apply_geometry()
        self.attributes("-topmost", bool(self.cfg["topmost"]))
        self.after(10, lambda: self._apply_tool_style(self))
        self.lift()
        self._bring_to_front()
        self.focus_force()
        self.entry.focus_set()
        self._pick_placeholder()
        self._refresh_placeholder()
        self._capture_clipboard()


    def hide_to_tray(self):
        self._clean_trailing_hotkey_chars()
        self._save_position()
        self.save_config()
        if not self._tray_ok() and self._hotkey_hook is None:
            self.show_inline_error("Нет трея и хоткея — прятать нельзя")
            return
        self.withdraw()

    def quit_app(self):
        if self._closing:
            return
        self._closing = True
        try:
            self._save_position()
        except Exception:
            pass
        self.save_config()
        self._save_history()
        self.kill_current(silent=True)
        for _, (_, _, t) in list(self._timers.items()):
            try:
                t.cancel()
            except Exception:
                pass
        if self._hotkey_hook is not None:
            try:
                keyboard.unhook(self._hotkey_hook)
            except Exception:
                pass
        if self.tray is not None:
            try:
                self.tray.stop()
            except Exception:
                pass
        for h in (self._ipc_handles or ()):
            if h:
                try:
                    _k32.CloseHandle(h)
                except Exception:
                    pass
        watchdog = threading.Timer(2.0, lambda: os._exit(0))
        watchdog.daemon = True
        watchdog.start()
        try:
            self.quit()
            self.destroy()
        except Exception:
            pass

    def _build_shell_map(self):
        shells = {}
        if self.cfg["shells_auto"]:
            shells.update(json.loads(json.dumps(self._detected)))
        for name, info in self.cfg["shells"].items():
            item = dict(info)
            item["auto"] = False
            item.setdefault("title", CATALOG_BY_KEY.get(name, {}).get("title", name))
            shells[name] = item
        return shells

    @staticmethod
    def _shell_available(exe):
        if not exe:
            return False
        path = os.path.expandvars(os.path.expanduser(str(exe)))
        if os.path.sep in path:
            return os.path.isfile(path) and not is_store_stub(path)
        found = which(path)
        return bool(found and not is_store_stub(found))

    def _available_shells(self):
        return {n: i for n, i in self.shells.items() if self._shell_available(i.get("exe"))}

    def _pick_default_shell(self):
        available = self._available_shells()
        key = canon_shell(self.cfg.get("default_shell", "cmd"))
        if key in available:
            return key
        for candidate in ("cmd", "ps", "pwsh", "bash", "python", "node"):
            if candidate in available:
                return candidate
        return next(iter(available), "cmd")

    def _check_wsl_async(self):
        info = self.shells.get("wsl")
        if not info:
            return
        exe = info["exe"]

        def worker():
            if not wsl_has_distro(exe):
                self._post(self._drop_wsl)

        threading.Thread(target=worker, daemon=True).start()

    def _drop_wsl(self):
        self._wsl_no_distro = True
        self._detected.pop("wsl", None)
        self.shells = self._build_shell_map()
        if self.shell_key == "wsl" and "wsl" not in self._available_shells():
            self.switch_shell(self._pick_default_shell(), silent=True)
        self.refresh_tray()

    def cmd_rescan(self, arg=""):
        self._detected = detect_shells()
        self._wsl_no_distro = False
        self.shells = self._build_shell_map()
        available = self._available_shells()
        self.append_output("\nСканирование системы:\n", "status")
        for name, info in sorted(available.items()):
            mark = "●" if name == self.shell_key else " "
            src = "авто" if info.get("auto") else "своя"
            self.append_output(f" {mark} .{name:<8} [{src}] {info['exe']}\n", "ok")
        missing = [e["key"] for e in SHELL_CATALOG if e["key"] not in available]
        if missing:
            self.append_output("  не найдено: " + ", ".join(missing) + "\n", "status")
        if self.shell_key not in available:
            self.switch_shell(self._pick_default_shell(), silent=True)
        self.refresh_tray()
        self._check_wsl_async()
        self.toggle_output(force_state=True)

    def cmd_shells(self, arg=""):
        available = self._available_shells()
        self.append_output("\nНайдено в системе:\n", "status")
        for name, info in sorted(available.items()):
            mark = "●" if name == self.shell_key else " "
            src = "авто" if info.get("auto") else "своя"
            enc = self._resolve_encoding(info.get("encoding") or self.cfg["output_encoding"])
            entry = CATALOG_BY_KEY.get(name)
            aliases = ", ".join("." + a for a in ((entry or {}).get("aliases") or []))
            tail = f"   также {aliases}" if aliases else ""
            self.append_output(f" {mark} .{name:<8} [{src}] {info['exe']}\n"
                               f"            args: {' '.join(info.get('args', []))}   enc: {enc}{tail}\n",
                               "ok")
        broken = [n for n in self.shells if n not in available]
        if broken:
            self.append_output("\nОписаны, но не найдены:\n", "status")
            for name in sorted(broken):
                self.append_output(f"   .{name:<8} {self.shells[name].get('exe')}\n", "error")
        missing = [e for e in SHELL_CATALOG if e["key"] not in self.shells]
        if missing:
            self.append_output("\nНе установлено (поставь и сделай .rescan):\n", "status")
            for entry in missing:
                hint = entry.get("install") or entry.get("url") or ""
                self.append_output(f"   .{entry['key']:<8} {entry['title']} — {hint}\n", "status")
        self.toggle_output(force_state=True)

    def _report_missing(self, key):
        entry = CATALOG_BY_KEY.get(key)
        if entry is None:
            self.show_inline_error(f"Оболочка '.{key}' не найдена")
            return
        if key == "wsl" and self._wsl_no_distro:
            self.append_output("\n[WSL есть, но нет ни одного дистрибутива Linux]\n"
                               "  Поставить:  wsl --install -d Ubuntu\n"
                               "  Список:     wsl --list --online\n"
                               "  После установки: .rescan\n", "error")
        else:
            text = f"\n[{entry['title']} не установлен]\n"
            if entry.get("install"):
                text += f"  Поставить:  {entry['install']}\n"
            if entry.get("url"):
                text += f"  Скачать:    {entry['url']}\n"
            text += "  После установки: .rescan — подхватит без перезапуска\n"
            self.append_output(text, "error")
        self.show_inline_error(f"{entry['title']} не установлен")
        self.toggle_output(force_state=True)

    def _update_mode_label(self):
        adm = " [ADM]" if self.is_admin else ""
        busy = " ⋯" if self._busy else ""
        color = self.cfg["admin_color"] if self.is_admin else self.shell_color
        self.mode_label.configure(text=f"{self.shell_name}{adm}{busy} >", text_color=color)
        self.stop_btn.configure(text_color="#ef4444" if self._busy else "#52525b")

    def _resolve_encoding(self, enc):
        enc = (enc or "auto").lower()
        if enc == "oem":
            return OEM_CP
        if enc == "auto":
            return OEM_CP if self.shell_key in ("cmd", "ps") else "utf-8"
        return enc

    def _announce_shell(self, prev_key):
        mode = self.cfg["shell_switch_info"]
        if mode == "off" or prev_key == self.shell_key:
            return
        if mode == "short":
            self.append_output(f"[{prev_key.upper()} → {self.shell_name}]\n", "status")
        else:
            info = self.shells.get(self.shell_key, {})
            adm = " [ADM]" if self.is_admin else ""
            self.append_output(f"\n[{self.shell_name}{adm}] {info.get('title', '')}\n"
                               f"  exe       {self.shell_exe}\n"
                               f"  args      {' '.join(self.shell_args)}\n"
                               f"  кодировка {self.shell_encoding}\n"
                               f"  папка     {self.cwd}\n", "prompt")
        if self.cfg["shell_switch_expand"]:
            self.toggle_output(force_state=True)

    def switch_shell(self, raw_name, silent=False):
        key = canon_shell(raw_name)
        if not key:
            return False
        prev_key = self.shell_key
        info = self.shells.get(key)
        if info is None:
            entry = CATALOG_BY_KEY.get(key)
            if entry:
                fallback = entry.get("fallback")
                if fallback and fallback in self._available_shells():
                    if not silent:
                        self.append_output(f"\n[{entry['title']} не установлен — работаю в "
                                           f"{self.shells[fallback].get('title', fallback)}]\n"
                                           f"  Поставить: {entry.get('install', '—')}\n", "status")
                        self.toggle_output(force_state=True)
                    return self.switch_shell(fallback, silent=silent)
                if not silent:
                    self._report_missing(key)
                return False
            resolved = which(key)
            if not resolved or is_store_stub(resolved):
                if not silent:
                    self.show_inline_error(f"Оболочка '.{key}' не найдена в PATH")
                return False
            info = {"exe": resolved, "args": ["-c"], "color": "#e879f9", "title": key}
        exe_name = os.path.expandvars(os.path.expanduser(str(info.get("exe", key))))
        resolved = exe_name if os.path.sep in exe_name else (which(exe_name) or "")
        if not resolved or not os.path.isfile(resolved) or is_store_stub(resolved):
            if not silent:
                if CATALOG_BY_KEY.get(key):
                    self._report_missing(key)
                else:
                    self.append_output(f"\n[Оболочка '{key}' описана в настройках, но файл не найден]\n"
                                       f"  exe: {exe_name}\n"
                                       f"  Поправь путь в .cfg → Оболочки или выполни .rescan\n", "error")
                    self.show_inline_error(f"{key}: exe не найден")
                    self.toggle_output(force_state=True)
            return False
        self.shell_key = key
        self.shell_name = key.upper()
        self.shell_exe = resolved
        self.shell_args = list(info.get("args", ["-c"]))
        self.shell_color = info.get("color", "#4ade80")
        self.shell_encoding = self._resolve_encoding(info.get("encoding") or self.cfg["output_encoding"])
        if info.get("cwd") and os.path.isdir(info["cwd"]):
            self.cwd = info["cwd"]
        self._update_mode_label()
        self._config_tags()
        self.refresh_tray()
        if not silent:
            self._announce_shell(prev_key)
        return True

    def on_submit(self, event=None):
        cmd = self.entry.get().strip()
        if not cmd:
            return
        elevate_now = bool(event is not None and (event.state & 0x4) and (event.state & 0x1))
        recalled = self._recall_history(cmd)
        if recalled:
            self.append_output(f"[повтор] {recalled}\n", "status")
            cmd = recalled
        elif cmd.startswith("!"):
            self.show_inline_error("В истории ничего не найдено")
            return
        if cmd.startswith("="):
            self.entry.delete(0, "end")
            self._refresh_placeholder()
            self._remember(cmd)
            self._do_calc(cmd[1:])
            return
        cmd, expanded = self._expand_alias(cmd)
        if expanded:
            self.append_output(f"[алиас] {cmd}\n", "status")
        if not cmd:
            return
        if cmd == ".":
            self.entry.delete(0, "end")
            self._refresh_placeholder()
            self.cmd_shells("")
            return
        if cmd in ("..", "..."):
            self.entry.delete(0, "end")
            self._refresh_placeholder()
            self.cmd_cd(os.path.join("..", "..") if cmd == "..." else "..")
            return
        if cmd.startswith("."):
            parts = cmd.split(None, 1)
            head = parts[0].lower()
            arg = parts[1].strip() if len(parts) > 1 else ""
            self.entry.delete(0, "end")
            if head in self._dots:
                self._dots[head](arg)
            elif head in self._plugin_cmds:
                func = self._plugin_cmds[head][0]
                threading.Thread(target=self._run_plugin, args=(head, func, arg),
                                 daemon=True).start()
            elif not arg:
                if self.switch_shell(head[1:]) and elevate_now and not self.is_admin:
                    self.elevate_self("")
            else:
                self.show_inline_error(f"Неизвестная команда {head} — .help")
            self._update_ghost_hint()
            return
        head, _, rest = cmd.partition(" ")
        engines = self.cfg.get("web_engines", {})
        if head.lower() in engines:
            self.entry.delete(0, "end")
            self._refresh_placeholder()
            if not rest.strip():
                self.show_inline_error(f"{head} запрос — что искать?")
                return
            self._remember(cmd)
            try:
                webbrowser.open(engines[head.lower()] + urllib.parse.quote_plus(rest.strip()))
                self.append_output(f"[поиск] {head} → {rest.strip()}\n", "status")
            except Exception as exc:
                self.append_output(f"[поиск: {exc}]\n", "error")
            return
        if cmd.lower() in ("cls", "clear"):
            self.clear_output()
            self.entry.delete(0, "end")
            self._refresh_placeholder()
            return
        match = re.match(r"^(?:cd|chdir)(?:\s+/d)?\s*(.*)$", cmd, re.IGNORECASE)
        if match and not re.search(r"[&|;><]", cmd):
            self.entry.delete(0, "end")
            self._refresh_placeholder()
            self.cmd_cd(match.group(1))
            return
        if elevate_now and not self.is_admin:
            self.elevate_self(cmd)
            return
        if self._busy:
            self.show_inline_error("Команда ещё выполняется — ■ прерывает")
            return
        self._remember(cmd)
        self.entry.delete(0, "end")
        self._ghost = ""
        self.hint_label.configure(text="")
        self._refresh_placeholder()
        if self.cfg["auto_expand"]:
            self.toggle_output(force_state=True)
        self.execute_inside(cmd)

    def execute_inside(self, cmd):
        self._busy = True
        self._cancel_reason = None
        self._last_cmd = cmd
        self._update_mode_label()
        self.refresh_tray()
        adm = " [ADM]" if self.is_admin else ""
        self.append_output(f"\n{self.shell_name}{adm} {self.cwd}> {cmd}\n", "prompt")
        shell_exe, shell_args = self.shell_exe, list(self.shell_args)
        enc, cwd = self.shell_encoding, self.cwd
        timeout = int(self.cfg["command_timeout"])

        def worker():
            started = time.time()
            env = os.environ.copy()
            env["PYTHONIOENCODING"] = "utf-8"
            env["PYTHONUNBUFFERED"] = "1"
            try:
                proc = subprocess.Popen(
                    [shell_exe, *shell_args, cmd],
                    stdout=subprocess.PIPE, stderr=subprocess.STDOUT, stdin=subprocess.DEVNULL,
                    cwd=cwd, env=env, creationflags=subprocess.CREATE_NO_WINDOW)
            except Exception as exc:
                self._post(self._finish_run, None, started, f"[Ошибка запуска: {exc}]\n")
                return
            with self._proc_lock:
                self._proc = proc
            timer = None
            if timeout > 0:
                timer = threading.Timer(timeout, self._timeout_kill, args=(proc, timeout))
                timer.daemon = True
                timer.start()
            try:
                for raw in iter(proc.stdout.readline, b""):
                    self._push_output(decode_bytes(raw, enc))
            except Exception:
                pass
            finally:
                try:
                    proc.stdout.close()
                except Exception:
                    pass
                code = proc.wait()
                if timer is not None:
                    timer.cancel()
            with self._proc_lock:
                self._proc = None
            self._post(self._finish_run, code, started, None)

        threading.Thread(target=worker, daemon=True).start()

    def _finish_run(self, code, started, error_text):
        self._busy = False
        self._update_mode_label()
        elapsed = time.time() - started
        if error_text:
            self.append_output(error_text, "error")
        elif self._cancel_reason:
            self.append_output(f"[{self._cancel_reason} · {elapsed:.2f} с]\n", "error")
        else:
            self.append_output(f"[код {code} · {elapsed:.2f} с]\n",
                               "ok" if code == 0 else "error")
        self._cancel_reason = None
        self.refresh_tray()
        if code is not None:
            self._notify_done(code, elapsed)

    def _timeout_kill(self, proc, timeout):
        if proc.poll() is not None:
            return
        self._cancel_reason = f"прервано по таймауту {timeout} с"
        self._kill_tree(proc)

    def kill_current(self, silent=False):
        with self._proc_lock:
            proc = self._proc
        if proc is None or proc.poll() is not None:
            if not silent:
                self.show_inline_error("Сейчас ничего не выполняется")
            return
        self._cancel_reason = "прервано пользователем"
        threading.Thread(target=self._kill_tree, args=(proc,), daemon=True).start()

    def _kill_tree(self, proc):
        # taskkill /T снимает всё дерево: cmd без него оставляет детей висеть
        try:
            subprocess.run(["taskkill", "/F", "/T", "/PID", str(proc.pid)],
                           capture_output=True, timeout=10,
                           creationflags=subprocess.CREATE_NO_WINDOW)
        except Exception:
            try:
                proc.kill()
            except Exception:
                pass

    def elevate_self(self, cmd=None):
        if self.is_admin:
            self.show_inline_error("Уже запущено от администратора")
            return False
        payload = {"ts": time.time(), "shell": self.shell_key, "cwd": self.cwd,
                   "cmd": cmd if cmd is not None else self.entry.get().strip()}
        try:
            write_json_atomic(get_pending_path(), payload)
        except Exception:
            pass
        if FROZEN:
            exe, params = sys.executable, ""
        else:
            exe, params = sys.executable, f'"{os.path.abspath(__file__)}"'
        res = _s32.ShellExecuteW(None, "runas", exe, params, None, 1)
        if res <= 32:
            self.show_inline_error("Запуск от администратора отклонён")
            return False
        self.quit_app()
        return True

    def _run_pending(self):
        path = get_pending_path()
        if not os.path.exists(path):
            return
        try:
            with open(path, "r", encoding="utf-8") as f:
                data = json.load(f)
            os.remove(path)
        except Exception:
            return
        if time.time() - float(data.get("ts", 0)) > 30:
            return
        self.switch_shell(data.get("shell", "cmd"), silent=True)
        if data.get("cwd") and os.path.isdir(data["cwd"]):
            self.cwd = data["cwd"]
            self.refresh_tray()
        cmd = (data.get("cmd") or "").strip()
        if cmd:
            self.entry.delete(0, "end")
            self.entry.insert(0, cmd)
            self.on_submit()

    def _do_calc(self, expr):
        expr = (expr or "").strip()
        low = expr.lower()
        if not expr:
            self.append_output("[Использование: = 2+2*10 · .help calc — справочник]\n", "error")
        elif low in ("help", "?", "справка"):
            self.cmd_help("calc")
            return
        elif low in ("vars", "переменные"):
            self.append_output("\nПеременные калькулятора:\n", "status")
            if not self._calc_vars:
                self.append_output("  пусто. Пример: = x := 5, потом = x*2\n", "status")
            for k, v in sorted(self._calc_vars.items()):
                self.append_output(f"  {k:<10} {_plain_num(v)}\n")
        elif low in ("clear", "reset"):
            self._calc_vars.clear()
            self.append_output("[переменные очищены]\n", "status")
        elif low in ("funcs", "функции"):
            names = sorted(_CALC_FUNCS)
            self.append_output("\nФункции:\n", "status")
            for i in range(0, len(names), 6):
                self.append_output("  " + "  ".join(f"{n:<10}" for n in names[i:i + 6]) + "\n")
            self.append_output("\nКонстанты: " + ", ".join(sorted(_CALC_CONSTS)) + "\n", "status")
        else:
            for part in expr.split(";"):
                if part.strip():
                    self._calc_one(part.strip())
        self.toggle_output(force_state=True)

    def _calc_one(self, raw):
        try:
            m = re.match(r"^([A-Za-z_][A-Za-z_0-9]*)\s*:=\s*(.+)$", raw)
            if m:
                name, rhs = m.group(1), m.group(2)
                if name in _CALC_CONSTS or name in _CALC_FUNCS:
                    raise ValueError(f"имя '{name}' занято")
                val = calc(calc_prepare(rhs), self._calc_vars)
                self._calc_vars[name] = val
                self._calc_vars["ans"] = val
                self.append_output(f"{name} := {_fmt_num(val)}\n", "ok")
                self._to_clipboard(_plain_num(val))
                return
            conv = calc_convert(raw, self._calc_vars)
            if conv is not None:
                text = conv if isinstance(conv, str) else _fmt_num(conv)
                if not isinstance(conv, str):
                    self._calc_vars["ans"] = conv
                self.append_output(f"= {raw} = {text}\n", "ok")
                self._to_clipboard(conv if isinstance(conv, str) else _plain_num(conv))
                return
            val = calc(calc_prepare(raw), self._calc_vars)
            self._calc_vars["ans"] = val
            self.append_output(f"= {raw} = {_fmt_num(val)}\n", "ok")
            self._to_clipboard(_plain_num(val))
        except ZeroDivisionError:
            self.append_output("[= деление на ноль]\n", "error")
        except Exception as exc:
            self.append_output(f"[= {exc}]\n", "error")

    def cmd_help(self, arg=""):
        a = (arg or "").strip().lower()
        if a in ("keys", "hotkeys", "клавиши"):
            self.append_output("\nГорячие клавиши:\n", "status")
            for k, d in HELP_KEYS:
                self.append_output(f"  {k:<24} {d}\n")
        elif a in ("calc", "калькулятор", "="):
            self.append_output(HELP_CALC, "status")
        elif a in ("all", "всё", "все"):
            for group in HELP_GROUPS:
                self.append_output(f"\n=== {group} ===\n", "prompt")
                for name, (g, usage, desc, ex) in HELP.items():
                    if g != group:
                        continue
                    self.append_output(f"\n{usage}\n  {desc}\n")
                    for e in ex:
                        self.append_output(f"    {e}\n", "ok")
        elif a:
            key = a if a.startswith(".") else "." + a
            entry = HELP.get(key) or HELP.get({"?": ".help", "list": ".shells",
                                               "scan": ".rescan", "jump": ".j",
                                               "find": ".grep", "o": ".open",
                                               "quit": ".exit", "settings": ".cfg",
                                               "timers": ".timer", "version": ".about",
                                               "re": ".restart"}.get(a, ""))
            if entry:
                g, usage, desc, ex = entry
                self.append_output(f"\n{usage}\n  {desc}\n  Раздел: {g}\n", "status")
                if ex:
                    self.append_output("  Примеры:\n")
                    for e in ex:
                        self.append_output(f"    {e}\n", "ok")
            else:
                hits = [n for n, v in HELP.items()
                        if a in n or a in v[1].lower() or a in v[2].lower()]
                if hits:
                    self.append_output(f"\nПо запросу '{a}':\n", "status")
                    for n in sorted(hits):
                        self.append_output(f"  {HELP[n][1]}\n")
                else:
                    self.append_output(f"[Нет справки по '{a}'] .help — оглавление\n", "error")
        else:
            self.append_output(f"\nGhostRun {__version__} — оглавление\n"
                               "  .help команда — подробно · .help all — всё сразу\n", "prompt")
            for group in HELP_GROUPS:
                names = sorted(n for n, v in HELP.items() if v[0] == group)
                if names:
                    self.append_output(f"\n{group}:\n", "status")
                    self.append_output("  " + "  ".join(names) + "\n")
            self.append_output("\n  .help keys — клавиши · .help calc — калькулятор · "
                               ".about — о программе\n", "status")
        self.toggle_output(force_state=True)

    def cmd_about(self, arg=""):
        self.append_output(
            f"\nGhostRun {__version__} — плавающая консоль для Windows 10/11\n"
            f"  Репозиторий: {APP_URL}\n"
            f"  Лицензия: MIT\n"
            f"  Сборка: {'exe (onefile)' if FROZEN else 'из исходника'} · Python {sys.version.split()[0]}\n"
            f"  Данные: {config_dir()}\n"
            f"  Оболочка: {self.shell_name} · {self.shell_exe}\n"
            f"  Зависимости: customtkinter (MIT), keyboard (MIT), Tcl/Tk (BSD), Python (PSF)\n"
            f"  Сеть: только GitHub для проверки обновлений и браузер для веб-поиска.\n"
            f"  Телеметрии нет. История буфера живёт в памяти и на диск не пишется.\n", "status")
        self.toggle_output(force_state=True)

    _AUTORUN_KEY = r"Software\Microsoft\Windows\CurrentVersion\Run"

    def get_autostart(self):
        import winreg
        try:
            with winreg.OpenKey(winreg.HKEY_CURRENT_USER, self._AUTORUN_KEY, 0,
                                winreg.KEY_READ) as k:
                winreg.QueryValueEx(k, APP_NAME)
            return True
        except OSError:
            return False

    def set_autostart(self, enabled):
        import winreg
        if FROZEN:
            target = f'"{sys.executable}" --hidden'
        else:
            target = f'"{sys.executable}" "{os.path.abspath(__file__)}" --hidden'
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, self._AUTORUN_KEY, 0,
                            winreg.KEY_SET_VALUE) as k:
            if enabled:
                winreg.SetValueEx(k, APP_NAME, 0, winreg.REG_SZ, target)
            else:
                try:
                    winreg.DeleteValue(k, APP_NAME)
                except FileNotFoundError:
                    pass

    def cmd_autostart(self, arg=""):
        a = arg.strip().lower()
        try:
            if a in ("off", "remove", "выкл"):
                self.set_autostart(False)
                self.append_output("[автозапуск выключен]\n", "status")
            elif a in ("on", "add", "вкл"):
                self.set_autostart(True)
                self.append_output("[автозапуск включён: старт скрытым в трей]\n", "ok")
            else:
                state = "включён" if self.get_autostart() else "выключен"
                self.append_output(f"\nАвтозапуск: {state}\n  .autostart on / .autostart off\n",
                                   "status")
        except Exception as exc:
            self.append_output(f"[автозапуск: {exc}]\n", "error")
        self.toggle_output(force_state=True)

    def _announce_updated(self):
        if "--updated-from" not in sys.argv:
            return
        idx = sys.argv.index("--updated-from")
        prev = sys.argv[idx + 1] if idx + 1 < len(sys.argv) else None
        if not prev:
            return
        self.append_output(f"\n[Обновлено: {prev} → {__version__}]\n", "ok")
        if self._tray_ok():
            self.tray.balloon("GhostRun обновлён", f"{prev} → {__version__}")

    def check_updates(self, manual=False):
        if self._update_busy:
            return
        if not FROZEN:
            if manual:
                self.append_output("[Автообновление работает только у собранного exe.\n"
                                   "  Из исходника — собери релиз через build.bat.]\n", "status")
                self.toggle_output(force_state=True)
            return
        if not update_configured():
            if manual:
                self.append_output(f"[Репозиторий не настроен: {UPDATE_REPO}]\n"
                                   "  Впиши своего владельца в UPDATE_REPO и пересобери.\n", "error")
                self.toggle_output(force_state=True)
            return
        if not manual:
            if not self.cfg["auto_update_check"]:
                return
            if time.time() - float(self.cfg["update_last_check"] or 0) < UPDATE_CHECK_INTERVAL:
                return
        self._update_busy = True
        threading.Thread(target=self._update_worker, args=(manual,), daemon=True).start()

    def _update_worker(self, manual):
        try:
            rel = fetch_latest_release()
        except Exception as exc:
            self._update_busy = False
            self.cfg["update_last_check"] = time.time()
            self.save_config()
            if manual:
                self._post(self._update_manual_fail, str(exc))
            else:
                log("обновление: автопроверка не удалась: " + str(exc))
            return
        self._update_busy = False
        self.cfg["update_last_check"] = time.time()
        self.save_config()
        if not version_newer(rel["version"], __version__):
            if manual:
                self._post(self._update_uptodate, rel["version"])
            return
        if not manual and rel["version"] == self.cfg.get("update_declined"):
            return
        self._post(self._open_update_dialog, rel, manual)

    def _open_update_dialog(self, rel, manual):
        if self._update_win is not None and self._update_win.winfo_exists():
            return
        self._update_win = UpdateDialog(self, rel, manual=manual)

    def _update_uptodate(self, remote):
        self.append_output(f"[Обновлений нет: у тебя {__version__}, последняя {remote}]\n", "ok")
        self.toggle_output(force_state=True)

    def _update_manual_fail(self, message):
        self.append_output(f"[Проверка обновлений не удалась: {message}]\n", "error")
        self.toggle_output(force_state=True)

    def _notify_done(self, code, elapsed):
        threshold = int(self.cfg["notify_seconds"])
        if not threshold or elapsed < threshold or not self._tray_ok():
            return
        try:
            focused = self.focus_displayof() is not None
        except Exception:
            focused = False
        if self.winfo_viewable() and focused:
            return
        status = "готово" if code == 0 else f"код {code}"
        self.tray.balloon(f"GhostRun — {status}", f"{self._last_cmd[:150]}\n{elapsed:.1f} с")

    def cmd_history_list(self, arg=""):
        self.append_output("\nИстория:\n", "status")
        for i, cmd in enumerate(self.cmd_history[-50:], 1):
            self.append_output(f"  {i:>3}  {cmd}\n")
        self.toggle_output(force_state=True)

    def cmd_cd(self, arg=""):
        path = arg.strip().strip('"')
        if not path:
            self.append_output(self.cwd + "\n", "status")
            return
        if path == "-":
            target = self._prev_cwd
        else:
            path = os.path.expandvars(os.path.expanduser(path))
            target = path if os.path.isabs(path) else os.path.join(self.cwd, path)
        target = os.path.normpath(target)
        if os.path.isdir(target):
            self._prev_cwd = self.cwd
            self.cwd = target
            self.cfg["work_dir"] = target
            self._applied_work_dir = target
            self.save_config()
            self.refresh_tray()
            self.append_output(f"{target}\n", "status")
        else:
            self.append_output(f"[Нет такой папки: {target}]\n", "error")
        self.toggle_output(force_state=True)

    def cmd_copy(self, arg=""):
        a = arg.strip().lower()
        box = self._box()
        if a in ("cmd", "command", "команда"):
            text = self.cmd_history[-1] if self.cmd_history else ""
        elif a in ("sel", "selection", "выделение"):
            try:
                text = box.get("sel.first", "sel.last")
            except Exception:
                text = ""
        elif a in ("last", "block", "последний"):
            text = self._last_block()
        elif a.isdigit():
            text = "\n".join(box.get("1.0", "end-1c").splitlines()[-int(a):])
        else:
            text = box.get("1.0", "end-1c").rstrip()
        self._to_clipboard(text)

    def cmd_save(self, arg=""):
        path = arg.strip().strip('"') or os.path.join(self.cwd, "ghostrun_output.txt")
        try:
            with open(path, "w", encoding="utf-8") as f:
                f.write(self.output_box.get("1.0", "end"))
            self.append_output(f"[Сохранено: {path}]\n", "status")
        except Exception as exc:
            self.append_output(f"[Не удалось сохранить: {exc}]\n", "error")
        self.toggle_output(force_state=True)

    def cmd_scroll(self, arg=""):
        self.autoscroll = not self.autoscroll
        self.cfg["autoscroll"] = self.autoscroll
        self.save_config()
        self.append_output(f"[Автопрокрутка: {'вкл' if self.autoscroll else 'выкл'}]\n", "status")

    def cmd_center(self, arg=""):
        self.cfg["last_x"] = None
        self.cfg["last_y"] = None
        self.center_window()
        self.save_config()

    def cmd_alias(self, arg=""):
        parts = arg.split(None, 1)
        sub = parts[0].lower() if parts else "list"
        rest = parts[1].strip() if len(parts) > 1 else ""
        if sub in ("add", "set"):
            pair = rest.split(None, 1)
            if len(pair) < 2:
                self.append_output("[Использование: .alias add имя команда {args}]\n", "error")
            else:
                name, template = pair[0].lower(), pair[1].strip()
                if name.startswith(".") or " " in name:
                    self.append_output("[Имя алиаса — без точек и пробелов]\n", "error")
                else:
                    self.cfg["aliases"][name] = template
                    self.save_config()
                    self.refresh_tray()
                    self.append_output(f"[алиас] {name} → {template}\n", "ok")
                    if name in self.cfg.get("web_engines", {}):
                        self.append_output(f"  внимание: '{name}' перебивает веб-поиск {name}\n",
                                           "status")
        elif sub in ("del", "rm", "remove"):
            name = rest.split()[0].lower() if rest else ""
            if self.cfg["aliases"].pop(name, None) is not None:
                self.save_config()
                self.refresh_tray()
                self.append_output(f"[алиас удалён] {name}\n", "status")
            else:
                self.append_output(f"[нет такого алиаса: {name}]\n", "error")
        else:
            self.append_output("\nАлиасы:\n", "status")
            if not self.cfg["aliases"]:
                self.append_output("  пусто. Пример: .alias add gg git {args}\n", "status")
            for name, template in sorted(self.cfg["aliases"].items()):
                self.append_output(f"  {name:<12} → {template}\n")
            self.append_output("  {args} — аргументы, {cwd} — текущая папка\n", "status")
        self.toggle_output(force_state=True)

    def cmd_mark(self, arg=""):
        name = arg.strip().lower()
        if not name or " " in name or name.startswith("."):
            self.append_output("[Использование: .mark имя (без пробелов и точек)]\n", "error")
        else:
            self.cfg["bookmarks"][name] = self.cwd
            self.save_config()
            self.refresh_tray()
            self.append_output(f"[закладка] {name} → {self.cwd}\n", "ok")
        self.toggle_output(force_state=True)

    def cmd_jump(self, arg=""):
        name = arg.strip().lower()
        if not name:
            hits = self.cfg.get("bookmark_hits", {})
            top = sorted(hits, key=hits.get, reverse=True)[:5]
            if top:
                self.append_output("\nЧастые папки (.j имя):\n", "status")
                for n in top:
                    if n in self.cfg["bookmarks"]:
                        self.append_output(f"  {n:<12} {self.cfg['bookmarks'][n]}\n")
            self.cmd_marks("")
            return
        path = self.cfg["bookmarks"].get(name)
        if not path:
            self.append_output(f"[нет закладки '{name}'] .marks — список\n", "error")
            self.toggle_output(force_state=True)
            return
        hits = self.cfg.setdefault("bookmark_hits", {})
        hits[name] = int(hits.get(name, 0)) + 1
        self.save_config()
        self.cmd_cd(path)

    def cmd_marks(self, arg=""):
        hits = self.cfg.get("bookmark_hits", {})
        self.append_output("\nЗакладки папок:\n", "status")
        if not self.cfg["bookmarks"]:
            self.append_output("  пусто. .mark имя — запомнить текущую папку\n", "status")
        for name, path in sorted(self.cfg["bookmarks"].items()):
            mark = "●" if os.path.normcase(path) == os.path.normcase(self.cwd) else " "
            self.append_output(f" {mark} {name:<12} [{hits.get(name, 0)}] {path}\n")
        self.toggle_output(force_state=True)

    def cmd_grep(self, arg=""):
        needle = arg.strip()
        if not needle:
            self.append_output("[Использование: .grep текст]\n", "error")
            self.toggle_output(force_state=True)
            return
        lines = [ln for ln in self.output_box.get("1.0", "end").splitlines()
                 if needle.lower() in ln.lower()]
        self.append_output(f"\n[.grep '{needle}' — найдено {len(lines)}]\n", "status")
        if lines:
            self.append_output("\n".join(lines[-200:]) + "\n")
        self.toggle_output(force_state=True)

    def cmd_open(self, arg=""):
        path = arg.strip().strip('"') or self.cwd
        try:
            os.startfile(os.path.expandvars(path))
        except Exception as exc:
            self.append_output(f"[Не открылось: {exc}]\n", "error")
            self.toggle_output(force_state=True)

    def cmd_shot(self, arg=""):
        folder = os.path.join(config_dir(), "screenshots")
        try:
            os.makedirs(folder, exist_ok=True)
            path = os.path.join(folder, time.strftime("shot_%Y%m%d_%H%M%S.png"))
            w, h, bgra = grab_screen_bgra()
            save_png(path, w, h, bgra)
            self.append_output(f"[скриншот] {path}  {w}x{h}\n", "ok")
            if arg.strip().lower() in ("open", "o", "папка"):
                os.startfile(folder)
        except Exception as exc:
            self.append_output(f"[скриншот: {exc}]\n", "error")
        self.toggle_output(force_state=True)

    def cmd_pick(self, arg=""):
        try:
            delay = max(0.0, min(10.0, float(arg.strip() or 0)))
        except ValueError:
            delay = 0.0

        def grab():
            try:
                pt = POINT()
                _u32.GetCursorPos(ctypes.byref(pt))
                hdc = _u32.GetDC(None)
                try:
                    c = _g32.GetPixel(hdc, pt.x, pt.y)
                finally:
                    _u32.ReleaseDC(None, hdc)
                if c == 0xFFFFFFFF:
                    raise RuntimeError("GetPixel не сработал")
                r, g, b = c & 0xFF, (c >> 8) & 0xFF, (c >> 16) & 0xFF
                hexval = f"#{r:02x}{g:02x}{b:02x}"
                self.clipboard_clear()
                self.clipboard_append(hexval)
                self._capture_clipboard()
                self.append_output(f"[цвет] {hexval}  rgb({r},{g},{b}) — в буфере\n", "ok")
                self.show_inline_error(hexval, ok=True)
            except Exception as exc:
                self.append_output(f"[пипетка: {exc}]\n", "error")
            self.toggle_output(force_state=True)

        if delay:
            self.append_output(f"[пипетка] через {delay:.0f} с — наведи курсор\n", "status")
            self.after(int(delay * 1000), grab)
        else:
            grab()

    def cmd_lock(self):
        if _u32.LockWorkStation():
            self.append_output("[станция заблокирована]\n", "status")
        else:
            self.append_output("[не удалось заблокировать]\n", "error")

    def cmd_monoff(self):
        _u32.SendMessageW(HWND_BROADCAST, WM_SYSCOMMAND, SC_MONITORPOWER, 2)
        self.append_output("[монитор погашен — двинь мышь, чтобы вернуть]\n", "status")

    def cmd_sys(self, arg=""):
        up = _k32.GetTickCount64() // 1000
        mem = MEMORYSTATUSEX()
        mem.dwLength = ctypes.sizeof(MEMORYSTATUSEX)
        ram = "?"
        if _k32.GlobalMemoryStatusEx(ctypes.byref(mem)):
            total = mem.ullTotalPhys / 1024 ** 3
            avail = mem.ullAvailPhys / 1024 ** 3
            ram = f"{total - avail:.1f} / {total:.1f} ГБ ({mem.dwMemoryLoad}%)"
        try:
            du = shutil.disk_usage(self.cwd)
            disk = f"{du.free / 1024 ** 3:.1f} / {du.total / 1024 ** 3:.1f} ГБ свободно"
        except Exception:
            disk = "?"
        self.append_output(
            f"\nСистема:\n"
            f"  ОС        {platform.system()} {platform.release()} ({platform.version()})\n"
            f"  uptime    {up // 3600} ч {(up % 3600) // 60} мин\n"
            f"  RAM       {ram}\n"
            f"  диск      {disk}\n"
            f"  CPU       {platform.processor() or '?'}\n"
            f"  python    {sys.version.split()[0]}  frozen={FROZEN}\n"
            f"  оболочка  {self.shell_name}  {self.shell_exe}\n"
            f"  папка     {self.cwd}\n"
            f"  данные    {config_dir()}\n", "status")
        self.toggle_output(force_state=True)

    def cmd_pin(self, arg=""):
        self.cfg["hide_on_focus_loss"] = not self.cfg["hide_on_focus_loss"]
        self.save_config()
        state = ("не скрывается при потере фокуса" if not self.cfg["hide_on_focus_loss"]
                 else "скрывается при потере фокуса")
        self.append_output(f"[окно {state}]\n", "status")

    def cmd_timer(self, arg=""):
        a = arg.strip()
        low = a.lower()
        if low in ("list", "ls", ""):
            self.append_output("\nТаймеры (.timer 5m текст · .timer stop N):\n", "status")
            if not self._timers:
                self.append_output("  нет активных\n", "status")
            for tid, (label, end, t) in sorted(self._timers.items()):
                self.append_output(f"  #{tid}  {max(0, end - time.time()):.0f} с  {label}\n")
            self.toggle_output(force_state=True)
            return
        if low.split()[0] in ("stop", "cancel", "стоп"):
            parts = a.split()
            if len(parts) < 2 or not parts[1].isdigit():
                self.append_output("[Использование: .timer stop N]\n", "error")
            else:
                tid = int(parts[1])
                item = self._timers.pop(tid, None)
                if item:
                    item[2].cancel()
                    self.append_output(f"[таймер #{tid} отменён]\n", "status")
                else:
                    self.append_output(f"[нет таймера #{tid}]\n", "error")
            self.toggle_output(force_state=True)
            return
        m = re.match(r"^(\d+(?:[.,]\d+)?)\s*([smhсмч]?)\s*(.*)$", a, re.IGNORECASE)
        if not m:
            self.append_output("[Использование: .timer 5m чай  ·  .timer 30s  ·  .timer list]\n",
                               "error")
            self.toggle_output(force_state=True)
            return
        val = float(m.group(1).replace(",", "."))
        unit = (m.group(2) or "m").lower()
        secs = val * {"s": 1, "с": 1, "m": 60, "м": 60, "h": 3600, "ч": 3600}[unit]
        if secs <= 0 or secs > 86400 * 7:
            self.append_output("[слишком мало или слишком много (до 7 дней)]\n", "error")
            self.toggle_output(force_state=True)
            return
        label = m.group(3).strip() or "таймер"
        self._timer_id += 1
        tid = self._timer_id
        t = threading.Timer(secs, lambda: self._post(self._timer_done, tid, label, secs))
        t.daemon = True
        t.start()
        self._timers[tid] = (label, time.time() + secs, t)
        self.append_output(f"[таймер #{tid}] {label} — через {secs:.0f} с\n", "ok")
        self.toggle_output(force_state=True)

    def _timer_done(self, tid, label, secs):
        self._timers.pop(tid, None)
        self.append_output(f"\n[таймер #{tid}] {label} — время вышло ({secs:.0f} с)\n", "ok")
        self.toggle_output(force_state=True)
        if self._tray_ok():
            self.tray.balloon("GhostRun — таймер", label[:200])

    def _notes_path(self):
        return os.path.join(config_dir(), "notes.txt")

    def cmd_note(self, arg=""):
        text = arg.strip()
        if not text:
            try:
                with open(self._notes_path(), "r", encoding="utf-8") as f:
                    lines = f.read().splitlines()[-10:]
            except OSError:
                lines = []
            self.append_output("\nЗаметки (.note текст — добавить, .notes — открыть файл):\n",
                               "status")
            if not lines:
                self.append_output("  пусто\n", "status")
            for ln in lines:
                self.append_output("  " + ln + "\n")
        else:
            try:
                with open(self._notes_path(), "a", encoding="utf-8") as f:
                    f.write(time.strftime("%Y-%m-%d %H:%M") + "  " + text + "\n")
                self.append_output("[заметка сохранена]\n", "ok")
            except Exception as exc:
                self.append_output(f"[заметка: {exc}]\n", "error")
        self.toggle_output(force_state=True)

    def cmd_notes(self):
        path = self._notes_path()
        try:
            if not os.path.exists(path):
                open(path, "w", encoding="utf-8").close()
            os.startfile(path)
        except Exception as exc:
            self.append_output(f"[notes: {exc}]\n", "error")
            self.toggle_output(force_state=True)

    def cmd_clip(self, arg=""):
        a = arg.strip().lower()
        if a in ("clear", "очистить"):
            self._clips.clear()
            self.append_output("[история буфера очищена]\n", "status")
        elif a.isdigit():
            i = int(a) - 1
            if 0 <= i < len(self._clips):
                self._to_clipboard(self._clips[i])
                self.append_output(f"[буфер #{a}] скопировано ({len(self._clips[i])} симв.)\n", "ok")
            else:
                self.append_output(f"[нет записи #{a}]\n", "error")
        else:
            self._capture_clipboard()
            self.append_output("\nИстория буфера (.clip N — копировать):\n", "status")
            if not self._clips:
                self.append_output("  пусто\n", "status")
            for i, text in enumerate(self._clips, 1):
                preview = " ".join(text.split())[:90]
                self.append_output(f"  {i:>2}  {preview}\n")
        self.toggle_output(force_state=True)

    def cmd_update(self, arg=""):
        a = arg.strip().lower()
        if a in ("auto on", "вкл"):
            self.cfg["auto_update_check"] = True
            self.save_config()
            self.append_output("[автопроверка обновлений включена]\n", "ok")
            self.toggle_output(force_state=True)
        elif a in ("auto off", "выкл"):
            self.cfg["auto_update_check"] = False
            self.save_config()
            self.append_output("[автопроверка обновлений выключена]\n", "status")
            self.toggle_output(force_state=True)
        else:
            self.check_updates(manual=True)

    def _load_plugins(self):
        self._plugin_cmds = {}
        folder = os.path.join(config_dir(), "plugins")
        try:
            os.makedirs(folder, exist_ok=True)
        except OSError:
            return 0
        api = PluginAPI(self)
        for path in sorted(glob.glob(os.path.join(folder, "*.py"))):
            name = os.path.splitext(os.path.basename(path))[0]
            try:
                spec = importlib.util.spec_from_file_location("ghostrun_plugin_" + name, path)
                mod = importlib.util.module_from_spec(spec)
                api._current = name
                spec.loader.exec_module(mod)
                reg = getattr(mod, "register", None)
                if callable(reg):
                    reg(api)
                log(f"плагин загружен: {name}")
            except Exception:
                log(f"плагин {name} упал:\n" + traceback.format_exc())
        return len(self._plugin_cmds)

    def _run_plugin(self, name, func, arg):
        try:
            func(arg)
        except Exception:
            self._post(self.append_output,
                       f"[плагин {name}]\n" + traceback.format_exc() + "\n", "error")

    def cmd_plugins(self, arg=""):
        if arg.strip().lower() in ("reload", "rescan"):
            self._load_plugins()
        folder = os.path.join(config_dir(), "plugins")
        self.append_output(f"\nПлагины: {folder}\n", "status")
        if not self._plugin_cmds:
            self.append_output("  пусто. Положи .py с register(api) и выполни .plugins reload\n",
                               "status")
        for name, (func, help_text, mod) in sorted(self._plugin_cmds.items()):
            self.append_output(f"  {name:<14} {help_text}  [{mod}]\n")
        self.append_output("  api: add_command / out / balloon / screenshot / cwd / cfg / "
                           "data_dir / version\n", "status")
        self.append_output('  пример: def register(api): api.add_command(".hi", '
                           'lambda a: api.out("привет"), "приветствие")\n', "status")
        self.toggle_output(force_state=True)


def main():
    try:
        ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID("GhostRun.Console")
    except Exception:
        pass
    log(f"=== старт: python {sys.version.split()[0]}, frozen={FROZEN}, argv={sys.argv[1:]}")
    if "--version" in sys.argv:
        _u32.MessageBoxW(None, f"GhostRun {__version__}", "GhostRun", 0x40)
        return
    # перезапуск: ждём смерти старой копии ДО захвата мьютекса, иначе новая копия
    # решит, что мы уже работаем, мигнёт старым окном и выйдет
    if "--wait-parent" in sys.argv:
        i = sys.argv.index("--wait-parent")
        if i + 1 < len(sys.argv):
            try:
                wait_process_exit(int(sys.argv[i + 1]))
            except Exception:
                log("перезапуск: ожидание родителя не удалось\n" + traceback.format_exc())
    try:
        handles = None
        if "--no-single" in sys.argv:
            log("копия: проверка отключена флагом --no-single")
        else:
            handles, go_on = acquire_single_instance()
            if not go_on:
                print("GhostRun уже запущен. Если в трее пусто — сними зависший процесс "
                      "GhostRun.exe / python.exe или запусти с --no-single.")
                return
        ctk.set_appearance_mode("dark")
        app = GhostRun()
        app.start_ipc(handles)
        app.mainloop()
        log("mainloop завершён")
    except Exception:
        err = traceback.format_exc()
        try:
            print(err)
        except Exception:
            pass
        fatal(err)


if __name__ == "__main__":
    main()