"""Home Assistant MQTT 通知程序 - 主入口"""
import sys
import argparse
from config import ConfigManager
from mqtt_client import MqttNotificationClient
from logger import setup_logger
from settings_gui import SettingsWindow
from copy_action import handle_copy_uri, register_copy_protocol
from single_instance import SingleInstanceGuard
from tray_app import TrayApplication


def main():
    """主函数"""
    # 解析命令行参数
    parser = argparse.ArgumentParser(description="Home Assistant MQTT 通知程序")
    parser.add_argument("--settings", action="store_true", help="打开设置界面")
    parser.add_argument("--copy-uri", help=argparse.SUPPRESS)
    args = parser.parse_args()

    # Windows 通知按钮会通过自定义 URI 启动一个短生命周期进程。
    if args.copy_uri:
        try:
            handle_copy_uri(args.copy_uri)
        except Exception:
            setup_logger().exception("复制通知内容失败")
        return
    
    # 设置日志
    logger = setup_logger()
    logger.info("=" * 50)
    logger.info("Home Assistant 通知程序启动")
    logger.info("=" * 50)

    client = None
    instance_guard = None

    # 设置窗口和复制操作是短生命周期辅助进程，不参与后台单实例限制。
    if not args.settings:
        instance_guard = SingleInstanceGuard()
        if not instance_guard.acquire():
            logger.info("后台程序已在运行，本次启动退出")
            return
    
    try:
        # 注册复制按钮使用的协议。注册在当前用户下，不需要管理员权限。
        try:
            register_copy_protocol()
        except OSError as e:
            # 注册失败不应影响原有的普通 MQTT 通知。
            logger.warning(f"注册复制按钮协议失败: {e}")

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
        client.show_startup_notification()

        # 托盘事件循环负责保持后台程序运行。
        tray = TrayApplication(logger)
        tray.run()
            
    except KeyboardInterrupt:
        logger.info("收到退出信号")
    except Exception as e:
        logger.error(f"程序运行出错: {e}", exc_info=True)
        sys.exit(1)
    finally:
        if client is not None:
            client.stop()
        if instance_guard is not None:
            instance_guard.close()
        logger.info("程序退出")


if __name__ == '__main__':
    main()
