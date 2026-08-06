"""Named-event IPC used to ask the background process to reconnect MQTT.

The settings window runs in its own process, so it cannot restart the MQTT
client directly. Instead it sets a named Windows event that the background
(tray) process waits on; the background process then reloads the config and
reconnects.
"""
import ctypes
import logging
import sys
import threading
from ctypes import wintypes

RECONNECT_EVENT_NAME = r"Local\HAPCBridgeReconnectEvent"

EVENT_MODIFY_STATE = 0x0002
WAIT_OBJECT_0 = 0x0000
INFINITE = 0xFFFFFFFF


def _kernel32():
    return ctypes.WinDLL("kernel32", use_last_error=True)


def signal_reconnect() -> bool:
    """Tell the running background process to reload config and reconnect MQTT.

    Returns True when the signal was delivered, False when the background
    process is not running (the named event does not exist).
    """
    if sys.platform != "win32":
        return False

    kernel32 = _kernel32()
    kernel32.OpenEventW.argtypes = [wintypes.DWORD, wintypes.BOOL, wintypes.LPCWSTR]
    kernel32.OpenEventW.restype = wintypes.HANDLE
    kernel32.SetEvent.argtypes = [wintypes.HANDLE]
    kernel32.SetEvent.restype = wintypes.BOOL
    kernel32.CloseHandle.argtypes = [wintypes.HANDLE]

    handle = kernel32.OpenEventW(EVENT_MODIFY_STATE, False, RECONNECT_EVENT_NAME)
    if not handle:
        return False
    try:
        return bool(kernel32.SetEvent(handle))
    finally:
        kernel32.CloseHandle(handle)


class ReconnectListener:
    """Wait for reconnect signals on a daemon thread and invoke a callback."""

    def __init__(self, on_signal, name: str = RECONNECT_EVENT_NAME):
        self._on_signal = on_signal
        self._name = name
        self._handle = None
        self._thread = None
        self._running = False
        self._kernel32 = _kernel32()
        self._kernel32.CreateEventW.argtypes = [wintypes.LPVOID, wintypes.BOOL, wintypes.BOOL, wintypes.LPCWSTR]
        self._kernel32.CreateEventW.restype = wintypes.HANDLE
        self._kernel32.WaitForSingleObject.argtypes = [wintypes.HANDLE, wintypes.DWORD]
        self._kernel32.WaitForSingleObject.restype = wintypes.DWORD
        self._kernel32.SetEvent.argtypes = [wintypes.HANDLE]
        self._kernel32.SetEvent.restype = wintypes.BOOL
        self._kernel32.CloseHandle.argtypes = [wintypes.HANDLE]

    def start(self):
        """Create the named event and start the waiting thread."""
        if sys.platform != "win32":
            return
        # Auto-reset event: each SetEvent wakes exactly one wait.
        handle = self._kernel32.CreateEventW(None, False, False, self._name)
        if not handle:
            raise OSError(ctypes.get_last_error(), "无法创建重连信号事件")
        self._handle = handle
        self._running = True
        self._thread = threading.Thread(
            target=self._wait_loop, name="mqtt-reconnect-listener", daemon=True
        )
        self._thread.start()

    def _wait_loop(self):
        while self._running:
            result = self._kernel32.WaitForSingleObject(self._handle, INFINITE)
            if not self._running or result != WAIT_OBJECT_0:
                break
            try:
                self._on_signal()
            except Exception:
                logging.getLogger(__name__).exception("处理重新连接信号失败")

    def stop(self):
        """Wake the waiting thread and release the event handle."""
        self._running = False
        if self._handle:
            self._kernel32.SetEvent(self._handle)
        if self._thread is not None:
            self._thread.join(timeout=2)
        if self._handle:
            self._kernel32.CloseHandle(self._handle)
            self._handle = None
