"""Windows single-instance guard for the background tray application."""
import ctypes
from ctypes import wintypes


ERROR_ALREADY_EXISTS = 183
INSTANCE_MUTEX_NAME = r"Local\HAPCBridgeBackgroundInstance"


class SingleInstanceGuard:
    """Keep a named Windows mutex alive for the lifetime of the process."""

    def __init__(self, name: str = INSTANCE_MUTEX_NAME):
        self.name = name
        self._handle = None
        self._kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
        self._kernel32.CreateMutexW.argtypes = [
            wintypes.LPVOID,
            wintypes.BOOL,
            wintypes.LPCWSTR,
        ]
        self._kernel32.CreateMutexW.restype = wintypes.HANDLE
        self._kernel32.CloseHandle.argtypes = [wintypes.HANDLE]
        self._kernel32.CloseHandle.restype = wintypes.BOOL

    def acquire(self) -> bool:
        """Return False when another background instance is already running."""
        if self._handle is not None:
            return True

        handle = self._kernel32.CreateMutexW(None, False, self.name)
        if not handle:
            raise OSError(ctypes.get_last_error(), "无法创建程序单实例锁")

        if ctypes.get_last_error() == ERROR_ALREADY_EXISTS:
            self._kernel32.CloseHandle(handle)
            return False

        self._handle = handle
        return True

    def close(self) -> None:
        """Release this process's handle to the named mutex."""
        if self._handle is not None:
            self._kernel32.CloseHandle(self._handle)
            self._handle = None
