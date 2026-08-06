"""MQTT 客户端模块 - 处理 MQTT 连接和消息接收"""
import threading
import paho.mqtt.client as mqtt
import time
import uuid
import logging
from winotify import Notification
from typing import Dict
from resources import ResourceManager
from copy_action import build_copy_uri
from notification_payload import parse_notification_payload


class MqttNotificationClient:
    """MQTT 通知客户端（单例模式）"""
    
    _instance = None
    _init_flag = False
    _instance_lock = threading.Lock()

    def __new__(cls, *args, **kwargs):
        if not hasattr(cls, "_instance") or cls._instance is None:
            with cls._instance_lock:
                if not hasattr(cls, "_instance") or cls._instance is None:
                    cls._instance = object.__new__(cls)
        return cls._instance

    def __init__(self, config: Dict[str, any] = None, logger: logging.Logger = None):
        """
        初始化 MQTT 客户端
        
        Args:
            config: 配置字典
            logger: 日志记录器
        """
        if MqttNotificationClient._init_flag:
            return
        MqttNotificationClient._init_flag = True

        self.config = config or {}
        self.logger = logger or logging.getLogger(__name__)
        
        # 创建 MQTT 客户端（clean_session=True 确保重连时清理旧会话）
        client_id = f"homeassistant-message-{uuid.uuid4()}"
        self.client = mqtt.Client(client_id=client_id, clean_session=True)
        
        # 设置回调
        self.client.on_connect = self._on_connect
        self.client.on_disconnect = self._on_disconnect
        self.client.on_message = self._on_message
        
        # 启用自动重连（默认延迟 1-120 秒）
        self.client.reconnect_delay_set(min_delay=1, max_delay=120)
        
        self.flag_connected = False

    def _on_connect(self, client, userdata, flags, rc):
        """连接回调"""
        if rc == 0:
            self.flag_connected = True
            self.logger.info(f"MQTT 连接成功")
            # 订阅主题
            topic = self.config.get("mqtt_topic", "/homeassistant/win10/message")
            self.client.subscribe(topic, 2)
            self.logger.info(f"已订阅主题: {topic}")
        else:
            self.flag_connected = False
            self.logger.error(f"MQTT 连接失败，返回码: {rc}")

    def _on_disconnect(self, client, userdata, rc):
        """断开连接回调"""
        self.flag_connected = False
        if rc != 0:
            self.logger.warning(f"MQTT 意外断开连接，返回码: {rc}，将自动重连...")
        else:
            self.logger.info("MQTT 正常断开连接")

    def _on_message(self, client, obj, msg):
        """
        消息回调
        
        Args:
            client: MQTT 客户端
            obj: 用户数据
            msg: 消息对象
        """
        try:
            payload_str = str(msg.payload, encoding="utf-8")
            self.logger.info(f"收到消息 [主题: {msg.topic}]: {payload_str}")
            notification = parse_notification_payload(payload_str)
            self._show_toast(
                notification.message,
                title=notification.title,
                copy_text=notification.copy_text,
            )
        except Exception as e:
            self.logger.error(f"处理消息失败: {e}")

    def _show_toast(
        self,
        payload_str: str,
        title: str = None,
        copy_text: str = None,
    ):
        """
        显示 Windows 通知
        
        Args:
            payload_str: 消息内容
        """
        try:
            # 获取图标路径
            icon_path = self.config.get("icon_path", "home.ico")
            icon_full_path = ResourceManager.get_resource_path(icon_path)
            
            # 获取其他配置
            app_id = self.config.get("app_id", "home assistant")
            ha_url = self.config.get("ha_url", "http://localhost:8123")
            
            # 创建通知
            toast = Notification(
                app_id=app_id,
                title=title or time.strftime(
                    "%Y-%m-%d %H:%M:%S", time.localtime(time.time())
                ),
                msg=payload_str,
                icon=icon_full_path,
                duration='short',
                launch=ha_url
            )

            if copy_text is not None:
                toast.add_actions(label="复制", launch=build_copy_uri(copy_text))
            
            toast.show()
            self.logger.info("通知已显示")
            
        except Exception as e:
            self.logger.error(f"显示通知失败: {e}")

    def start(self):
        """启动 MQTT 客户端"""
        try:
            # 获取连接参数
            host = self.config.get("mqtt_host", "localhost")
            port = self.config.get("mqtt_port", 1883)
            username = self.config.get("mqtt_username", "")
            password = self.config.get("mqtt_password", "")
            
            # 设置认证
            if username and password:
                self.client.username_pw_set(username, password)
            
            # 连接到 MQTT 服务器（keepalive=60 秒心跳）
            self.logger.info(f"正在连接到 MQTT 服务器: {host}:{port}")
            self.client.connect(host, port, keepalive=60)
            
            # 启动网络循环（自动处理重连）
            self.client.loop_start()
            self.logger.info("MQTT 客户端已启动（已启用自动重连）")
            
        except Exception as e:
            self.logger.error(f"启动 MQTT 客户端失败: {e}")
            raise

    def restart(self, config: Dict[str, any] = None):
        """使用最新配置重建 MQTT 连接（供设置保存后重连使用）。"""
        if config:
            self.config = config
        try:
            self.client.loop_stop()
        except Exception as e:
            self.logger.warning(f"停止 MQTT 网络循环失败: {e}")
        try:
            self.client.disconnect()
        except Exception as e:
            self.logger.warning(f"断开旧 MQTT 连接失败: {e}")
        self.flag_connected = False
        self.start()

    def show_startup_notification(self):
        """告知用户程序已经启动并转入后台运行。"""
        self._show_toast(
            "已启动，正在后台运行",
            title="HA PC Bridge",
        )

    def stop(self):
        """停止 MQTT 客户端"""
        try:
            self.client.loop_stop()
            self.client.disconnect()
            self.logger.info("MQTT 客户端已停止")
        except Exception as e:
            self.logger.error(f"停止 MQTT 客户端失败: {e}")
