"""Tests for the system tray application."""
import unittest
from unittest.mock import Mock, patch

from tray_app import TrayApplication, build_settings_command


class TrayApplicationTests(unittest.TestCase):
    @patch("tray_app.sys")
    def test_source_settings_command_uses_pythonw(self, sys_module):
        sys_module.frozen = False
        sys_module.executable = r"C:\Python\python.exe"
        sys_module.argv = [r"D:\project\main.py"]

        command = build_settings_command()

        self.assertEqual(command[0], r"C:\Python\pythonw.exe")
        self.assertEqual(command[-1], "--settings")

    @patch("tray_app.sys")
    def test_frozen_settings_command_reuses_executable(self, sys_module):
        sys_module.frozen = True
        sys_module.executable = r"C:\Apps\HomeAssistantNotification.exe"

        self.assertEqual(
            build_settings_command(),
            [r"C:\Apps\HomeAssistantNotification.exe", "--settings"],
        )

    def test_exit_stops_tray_icon(self):
        app = object.__new__(TrayApplication)
        app.logger = Mock()
        icon = Mock()

        app._exit(icon)

        icon.stop.assert_called_once_with()

    @patch("tray_app.subprocess.Popen")
    @patch("tray_app.build_settings_command", return_value=["app.exe", "--settings"])
    def test_open_settings_starts_separate_process(self, _command, popen):
        app = object.__new__(TrayApplication)
        app.logger = Mock()

        app._open_settings()

        popen.assert_called_once()
        self.assertEqual(popen.call_args.args[0], ["app.exe", "--settings"])


if __name__ == "__main__":
    unittest.main()
