"""System tray application for the background MQTT client."""
import logging
import os
import subprocess
import sys
from typing import List

import pystray
from PIL import Image

from resources import ResourceManager


def build_settings_command() -> List[str]:
    """Build the command that opens the existing settings window."""
    if getattr(sys, "frozen", False):
        return [sys.executable, "--settings"]

    pythonw = os.path.join(os.path.dirname(sys.executable), "pythonw.exe")
    return [pythonw, os.path.abspath(sys.argv[0]), "--settings"]


class TrayApplication:
    """Own the Windows tray icon and its minimal menu."""

    def __init__(self, logger: logging.Logger = None):
        self.logger = logger or logging.getLogger(__name__)
        icon_path = ResourceManager.get_resource_path("home.ico")
        with Image.open(icon_path) as image:
            tray_image = image.convert("RGBA")

        menu = pystray.Menu(
            pystray.MenuItem("设置", self._open_settings),
            pystray.MenuItem("退出", self._exit),
        )
        self.icon = pystray.Icon(
            "ha_pc_bridge",
            tray_image,
            "HA PC Bridge",
            menu,
        )

    def _open_settings(self, _icon=None, _item=None):
        """Open settings in a separate process so the tray keeps running."""
        try:
            subprocess.Popen(
                build_settings_command(),
                stdin=subprocess.DEVNULL,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
                creationflags=subprocess.CREATE_NO_WINDOW,
            )
            self.logger.info("已从托盘打开设置窗口")
        except Exception as exc:
            self.logger.error(f"从托盘打开设置窗口失败: {exc}", exc_info=True)

    def _exit(self, icon, _item=None):
        """Stop the tray loop; main will then disconnect MQTT and exit."""
        self.logger.info("从托盘退出程序")
        icon.stop()

    def run(self):
        """Run the tray event loop on the main thread."""
        self.logger.info("托盘图标已启动")
        self.icon.run()
