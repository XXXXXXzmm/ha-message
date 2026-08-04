"""Windows toast notification copy action support."""
import base64
import ctypes
import os
import sys
import time
import winreg
from ctypes import wintypes
from urllib.parse import parse_qs, urlparse


PROTOCOL_SCHEME = "ha-message"
COPY_URI_HOST = "copy"
CF_UNICODETEXT = 13
GMEM_MOVEABLE = 0x0002


def build_copy_uri(text: str) -> str:
    """Build a protocol URI containing UTF-8 text in a URL-safe form."""
    encoded = base64.urlsafe_b64encode(text.encode("utf-8")).decode("ascii")
    return f"{PROTOCOL_SCHEME}://{COPY_URI_HOST}?data={encoded}"


def parse_copy_uri(uri: str) -> str:
    """Extract copy text from a HA PC Bridge copy URI."""
    parsed = urlparse(uri)
    if parsed.scheme != PROTOCOL_SCHEME or parsed.netloc != COPY_URI_HOST:
        raise ValueError("无效的复制操作地址")

    values = parse_qs(parsed.query, strict_parsing=True)
    encoded_values = values.get("data")
    if not encoded_values or len(encoded_values) != 1:
        raise ValueError("复制操作缺少内容")

    try:
        return base64.b64decode(
            encoded_values[0], altchars=b"-_", validate=True
        ).decode("utf-8")
    except (ValueError, UnicodeDecodeError) as exc:
        raise ValueError("复制内容编码无效") from exc


def copy_to_clipboard(text: str) -> None:
    """Write Unicode text to the Windows clipboard."""
    user32 = ctypes.WinDLL("user32", use_last_error=True)
    kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)

    user32.OpenClipboard.argtypes = [wintypes.HWND]
    user32.OpenClipboard.restype = wintypes.BOOL
    user32.EmptyClipboard.restype = wintypes.BOOL
    user32.SetClipboardData.argtypes = [wintypes.UINT, wintypes.HANDLE]
    user32.SetClipboardData.restype = wintypes.HANDLE
    user32.CloseClipboard.restype = wintypes.BOOL

    kernel32.GlobalAlloc.argtypes = [wintypes.UINT, ctypes.c_size_t]
    kernel32.GlobalAlloc.restype = wintypes.HGLOBAL
    kernel32.GlobalLock.argtypes = [wintypes.HGLOBAL]
    kernel32.GlobalLock.restype = wintypes.LPVOID
    kernel32.GlobalUnlock.argtypes = [wintypes.HGLOBAL]
    kernel32.GlobalUnlock.restype = wintypes.BOOL
    kernel32.GlobalFree.argtypes = [wintypes.HGLOBAL]
    kernel32.GlobalFree.restype = wintypes.HGLOBAL

    clipboard_open = False
    for _ in range(10):
        if user32.OpenClipboard(None):
            clipboard_open = True
            break
        time.sleep(0.05)

    if not clipboard_open:
        raise OSError(ctypes.get_last_error(), "无法打开 Windows 剪贴板")

    memory_handle = None
    try:
        if not user32.EmptyClipboard():
            raise OSError(ctypes.get_last_error(), "无法清空 Windows 剪贴板")

        encoded = text.encode("utf-16-le") + b"\x00\x00"
        memory_handle = kernel32.GlobalAlloc(GMEM_MOVEABLE, len(encoded))
        if not memory_handle:
            raise OSError(ctypes.get_last_error(), "无法分配剪贴板内存")

        memory_pointer = kernel32.GlobalLock(memory_handle)
        if not memory_pointer:
            raise OSError(ctypes.get_last_error(), "无法锁定剪贴板内存")

        try:
            ctypes.memmove(memory_pointer, encoded, len(encoded))
        finally:
            kernel32.GlobalUnlock(memory_handle)

        if not user32.SetClipboardData(CF_UNICODETEXT, memory_handle):
            raise OSError(ctypes.get_last_error(), "无法写入 Windows 剪贴板")

        # SetClipboardData succeeded, so Windows owns the memory from here.
        memory_handle = None
    finally:
        if memory_handle:
            kernel32.GlobalFree(memory_handle)
        user32.CloseClipboard()


def handle_copy_uri(uri: str) -> None:
    """Parse a copy URI and place its text on the clipboard."""
    copy_to_clipboard(parse_copy_uri(uri))


def register_copy_protocol() -> None:
    """Register the per-user URI protocol used by notification buttons."""
    if getattr(sys, "frozen", False):
        executable = sys.executable
        command = f'"{executable}" --copy-uri "%1"'
        icon = executable
    else:
        executable = os.path.join(os.path.dirname(sys.executable), "pythonw.exe")
        script = os.path.abspath(sys.argv[0])
        command = f'"{executable}" "{script}" --copy-uri "%1"'
        icon = executable

    protocol_path = rf"Software\Classes\{PROTOCOL_SCHEME}"
    with winreg.CreateKey(winreg.HKEY_CURRENT_USER, protocol_path) as protocol_key:
        winreg.SetValueEx(
            protocol_key, "", 0, winreg.REG_SZ, "URL:HA PC Bridge Copy Action"
        )
        winreg.SetValueEx(protocol_key, "URL Protocol", 0, winreg.REG_SZ, "")

    with winreg.CreateKey(
        winreg.HKEY_CURRENT_USER, rf"{protocol_path}\DefaultIcon"
    ) as icon_key:
        winreg.SetValueEx(icon_key, "", 0, winreg.REG_SZ, f'"{icon}",0')

    with winreg.CreateKey(
        winreg.HKEY_CURRENT_USER, rf"{protocol_path}\shell\open\command"
    ) as command_key:
        winreg.SetValueEx(command_key, "", 0, winreg.REG_SZ, command)
