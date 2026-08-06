"""配置管理模块 - 处理环境变量和 .env 文件读取"""
import os
import sys
from typing import Dict, Tuple
from dotenv import load_dotenv


class ConfigManager:
    """配置管理器，负责加载、保存和验证配置"""
    
    # 默认配置值
    DEFAULT_CONFIG = {
        "mqtt_host": "localhost",
        "mqtt_port": 1883,
        "mqtt_username": "",
        "mqtt_password": "",
        "mqtt_topic": "/homeassistant/win10/message",
        "ha_url": "http://localhost:8123",
        "icon_path": "home.ico",
        "app_id": "home assistant"
    }
    
    @staticmethod
    def load_config() -> Dict[str, any]:
        """
        从环境变量或 .env 文件加载配置
        优先级: 环境变量 > .env 文件 > 默认值
        """
        # 获取程序所在目录
        if getattr(sys, 'frozen', False):
            # 打包后的可执行文件
            app_dir = os.path.dirname(sys.executable)
        else:
            # 开发环境
            app_dir = os.path.dirname(os.path.abspath(__file__))
        
        # 从程序目录加载 .env 文件（override=True 确保重连时能读到最新保存的值）
        env_path = os.path.join(app_dir, '.env')
        load_dotenv(env_path, override=True)
        
        config = {}
        
        # 加载 MQTT 主机
        config["mqtt_host"] = os.getenv("MQTT_HOST", ConfigManager.DEFAULT_CONFIG["mqtt_host"])
        
        # 加载 MQTT 端口
        port_str = os.getenv("MQTT_PORT", str(ConfigManager.DEFAULT_CONFIG["mqtt_port"]))
        try:
            config["mqtt_port"] = int(port_str)
        except ValueError:
            config["mqtt_port"] = ConfigManager.DEFAULT_CONFIG["mqtt_port"]
        
        # 加载 MQTT 用户名和密码
        config["mqtt_username"] = os.getenv("MQTT_USERNAME", ConfigManager.DEFAULT_CONFIG["mqtt_username"])
        config["mqtt_password"] = os.getenv("MQTT_PASSWORD", ConfigManager.DEFAULT_CONFIG["mqtt_password"])
        
        # 加载 MQTT 主题
        config["mqtt_topic"] = os.getenv("MQTT_TOPIC", ConfigManager.DEFAULT_CONFIG["mqtt_topic"])
        
        # 加载 Home Assistant URL
        config["ha_url"] = os.getenv("HA_URL", ConfigManager.DEFAULT_CONFIG["ha_url"])
        
        # 加载图标路径
        config["icon_path"] = os.getenv("ICON_PATH", ConfigManager.DEFAULT_CONFIG["icon_path"])
        
        # 加载应用 ID
        config["app_id"] = os.getenv("APP_ID", ConfigManager.DEFAULT_CONFIG["app_id"])
        
        return config
    
    @staticmethod
    def save_config(config: Dict[str, any]) -> bool:
        """
        保存配置到 .env 文件
        
        Args:
            config: 配置字典
            
        Returns:
            bool: 保存是否成功
        """
        try:
            # 获取程序所在目录
            if getattr(sys, 'frozen', False):
                # 打包后的可执行文件
                app_dir = os.path.dirname(sys.executable)
            else:
                # 开发环境
                app_dir = os.path.dirname(os.path.abspath(__file__))
            
            # 保存到程序目录
            env_path = os.path.join(app_dir, '.env')
            with open(env_path, "w", encoding="utf-8") as f:
                f.write(f"MQTT_HOST={config['mqtt_host']}\n")
                f.write(f"MQTT_PORT={config['mqtt_port']}\n")
                f.write(f"MQTT_USERNAME={config['mqtt_username']}\n")
                f.write(f"MQTT_PASSWORD={config['mqtt_password']}\n")
                f.write(f"MQTT_TOPIC={config['mqtt_topic']}\n")
                f.write(f"HA_URL={config['ha_url']}\n")
                f.write(f"ICON_PATH={config['icon_path']}\n")
                f.write(f"APP_ID={config['app_id']}\n")
            return True
        except Exception as e:
            print(f"保存配置失败: {e}")
            return False
    
    @staticmethod
    def validate_config(config: Dict[str, any]) -> Tuple[bool, str]:
        """
        验证配置有效性
        
        Args:
            config: 配置字典
            
        Returns:
            Tuple[bool, str]: (是否有效, 错误信息)
        """
        # 检查必需字段
        required_fields = ["mqtt_host", "mqtt_port", "mqtt_username", "mqtt_password", 
                          "mqtt_topic", "ha_url", "icon_path", "app_id"]
        
        for field in required_fields:
            if field not in config:
                return False, f"缺少必需字段: {field}"
        
        # 验证 MQTT 主机
        if not config["mqtt_host"] or config["mqtt_host"].strip() == "":
            return False, "MQTT 主机地址不能为空"
        
        # 验证 MQTT 端口
        try:
            port = int(config["mqtt_port"])
            if port < 1 or port > 65535:
                return False, "MQTT 端口必须在 1-65535 之间"
        except (ValueError, TypeError):
            return False, "MQTT 端口必须是有效的数字"
        
        # 验证 MQTT 主题
        if not config["mqtt_topic"] or config["mqtt_topic"].strip() == "":
            return False, "MQTT 主题不能为空"
        
        # 验证 Home Assistant URL
        if not config["ha_url"] or config["ha_url"].strip() == "":
            return False, "Home Assistant URL 不能为空"
        
        if not (config["ha_url"].startswith("http://") or config["ha_url"].startswith("https://")):
            return False, "Home Assistant URL 必须以 http:// 或 https:// 开头"
        
        return True, ""
