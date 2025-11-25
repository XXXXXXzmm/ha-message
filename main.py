"""Home Assistant MQTT 通知程序 - 主入口"""
import sys
import time
import argparse
from config import ConfigManager
from mqtt_client import MqttNotificationClient
from logger import setup_logger
from settings_gui import SettingsWindow


def main():
    """主函数"""
    # 解析命令行参数
    parser = argparse.ArgumentParser(description="Home Assistant MQTT 通知程序")
    parser.add_argument("--settings", action="store_true", help="打开设置界面")
    args = parser.parse_args()
    
    # 设置日志
    logger = setup_logger()
    logger.info("=" * 50)
    logger.info("Home Assistant 通知程序启动")
    logger.info("=" * 50)
    
    try:
        # 如果指定了 --settings 参数，打开设置界面
        if args.settings:
            logger.info("打开设置界面")
            settings_window = SettingsWindow(logger)
            settings_window.show()
            return
        
        # 加载配置
        logger.info("正在加载配置...")
        config = ConfigManager.load_config()
        logger.info(f"配置已加载: MQTT 服务器 = {config['mqtt_host']}:{config['mqtt_port']}")
        
        # 验证配置
        is_valid, error_msg = ConfigManager.validate_config(config)
        if not is_valid:
            logger.error(f"配置无效: {error_msg}")
            logger.error("请运行 'python main.py --settings' 来配置程序")
            sys.exit(1)
        
        # 创建并启动 MQTT 客户端
        logger.info("正在启动 MQTT 客户端...")
        client = MqttNotificationClient(config, logger)
        client.start()
        
        logger.info("程序运行中，按 Ctrl+C 退出")
        
        # 保持程序运行
        while True:
            time.sleep(1)
            
    except KeyboardInterrupt:
        logger.info("收到退出信号")
    except Exception as e:
        logger.error(f"程序运行出错: {e}", exc_info=True)
        sys.exit(1)
    finally:
        logger.info("程序退出")


if __name__ == '__main__':
    main()
