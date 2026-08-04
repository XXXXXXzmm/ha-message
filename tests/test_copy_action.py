"""Tests for copy notification parsing and URI encoding."""
import unittest
from unittest.mock import Mock, patch

from copy_action import build_copy_uri, parse_copy_uri
from mqtt_client import MqttNotificationClient
from notification_payload import parse_notification_payload


class CopyActionTests(unittest.TestCase):
    def test_copy_uri_round_trip_supports_unicode(self):
        text = "验证码 123456 ✅"
        self.assertEqual(parse_copy_uri(build_copy_uri(text)), text)

    def test_copy_notification_defaults_copy_text_to_message(self):
        result = parse_notification_payload(
            '{"type":"copy","title":"验证码","message":"123456"}'
        )
        self.assertEqual(result.title, "验证码")
        self.assertEqual(result.message, "123456")
        self.assertEqual(result.copy_text, "123456")

    def test_copy_notification_supports_distinct_copy_text(self):
        result = parse_notification_payload(
            '{"type":"copy","message":"验证码：123456","copy_text":"123456"}'
        )
        self.assertEqual(result.message, "验证码：123456")
        self.assertEqual(result.copy_text, "123456")

    def test_json_notification_uses_title_and_message(self):
        result = parse_notification_payload(
            '{"title":"Home Assistant","message":"普通 JSON 通知"}'
        )
        self.assertEqual(result.title, "Home Assistant")
        self.assertEqual(result.message, "普通 JSON 通知")
        self.assertIsNone(result.copy_text)

    def test_json_notification_without_title_uses_default_title(self):
        result = parse_notification_payload('{"message":"普通 JSON 通知"}')
        self.assertIsNone(result.title)
        self.assertEqual(result.message, "普通 JSON 通知")
        self.assertIsNone(result.copy_text)

    def test_plain_text_remains_backward_compatible(self):
        result = parse_notification_payload("原来的普通通知")
        self.assertEqual(result.message, "原来的普通通知")
        self.assertIsNone(result.copy_text)

    def test_invalid_copy_message_falls_back_to_plain_text(self):
        payload = '{"type":"copy","message":123456}'
        result = parse_notification_payload(payload)
        self.assertEqual(result.message, payload)
        self.assertIsNone(result.copy_text)

    @patch("mqtt_client.ResourceManager.get_resource_path", return_value="home.ico")
    @patch("mqtt_client.Notification")
    def test_copy_toast_contains_copy_button(self, notification_class, _resource):
        client = object.__new__(MqttNotificationClient)
        client.config = {
            "app_id": "home assistant",
            "ha_url": "http://localhost:8123",
            "icon_path": "home.ico",
        }
        client.logger = Mock()

        client._show_toast("验证码：123456", copy_text="123456")

        toast = notification_class.return_value
        toast.add_actions.assert_called_once_with(
            label="复制",
            launch=build_copy_uri("123456"),
        )
        toast.show.assert_called_once_with()

    @patch("mqtt_client.ResourceManager.get_resource_path", return_value="home.ico")
    @patch("mqtt_client.Notification")
    def test_plain_toast_has_no_action(self, notification_class, _resource):
        client = object.__new__(MqttNotificationClient)
        client.config = {}
        client.logger = Mock()

        client._show_toast("普通通知")

        toast = notification_class.return_value
        toast.add_actions.assert_not_called()
        toast.show.assert_called_once_with()

    def test_startup_notification_uses_bridge_title(self):
        client = object.__new__(MqttNotificationClient)
        client._show_toast = Mock()

        client.show_startup_notification()

        client._show_toast.assert_called_once_with(
            "已启动，正在后台运行",
            title="HA PC Bridge",
        )


if __name__ == "__main__":
    unittest.main()
