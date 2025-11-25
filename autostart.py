"""开机自启动管理模块 - 处理 Windows 注册表操作"""
import winreg
import os
import sys
import logging


class AutoStartManager:
    """开机自启动管理器"""
    
    # 注册表路径
    REG_PATH = r"Software\Microsoft\Windows\CurrentVersion\Run"
    APP_NAME = "HomeAssistantNotification"
    
    def __init__(self, logger: logging.Logger = None):
        """
        初始化自启动管理器
        
        Args:
            logger: 日志记录器
        """
        self.logger = logger or logging.getLogger(__name__)
    
    def is_enabled(self) -> bool:
        """
        检查是否已启用自启动
        
        Returns:
            bool: 是否已启用
        """
        try:
            # 打开注册表键
            key = winreg.OpenKey(
                winreg.HKEY_CURRENT_USER,
                self.REG_PATH,
                0,
                winreg.KEY_READ
            )
            
            try:
                # 尝试读取值
                value, _ = winreg.QueryValueEx(key, self.APP_NAME)
                winreg.CloseKey(key)
                
                # 检查值是否指向当前程序
                current_path = self._get_executable_path()
                return value == current_path
            except FileNotFoundError:
                winreg.CloseKey(key)
                return False
                
        except Exception as e:
            self.logger.error(f"检查自启动状态失败: {e}")
            return False
    
    def enable(self) -> bool:
        """
        启用开机自启动
        
        Returns:
            bool: 是否成功
        """
        try:
            # 获取当前程序路径
            exe_path = self._get_executable_path()
            
            # 打开注册表键
            key = winreg.OpenKey(
                winreg.HKEY_CURRENT_USER,
                self.REG_PATH,
                0,
                winreg.KEY_WRITE
            )
            
            # 设置值
            winreg.SetValueEx(key, self.APP_NAME, 0, winreg.REG_SZ, exe_path)
            winreg.CloseKey(key)
            
            self.logger.info(f"已启用开机自启动: {exe_path}")
            return True
            
        except PermissionError:
            self.logger.error("启用自启动失败: 权限不足，请以管理员身份运行")
            return False
        except Exception as e:
            self.logger.error(f"启用自启动失败: {e}")
            return False
    
    def disable(self) -> bool:
        """
        禁用开机自启动
        
        Returns:
            bool: 是否成功
        """
        try:
            # 打开注册表键
            key = winreg.OpenKey(
                winreg.HKEY_CURRENT_USER,
                self.REG_PATH,
                0,
                winreg.KEY_WRITE
            )
            
            try:
                # 删除值
                winreg.DeleteValue(key, self.APP_NAME)
                winreg.CloseKey(key)
                self.logger.info("已禁用开机自启动")
                return True
            except FileNotFoundError:
                # 值不存在，认为已经禁用
                winreg.CloseKey(key)
                self.logger.info("自启动项不存在，无需禁用")
                return True
                
        except PermissionError:
            self.logger.error("禁用自启动失败: 权限不足，请以管理员身份运行")
            return False
        except Exception as e:
            self.logger.error(f"禁用自启动失败: {e}")
            return False
    
    def _get_executable_path(self) -> str:
        """
        获取当前可执行文件的路径
        
        Returns:
            str: 可执行文件路径
        """
        if getattr(sys, 'frozen', False):
            # 打包后的可执行文件
            return sys.executable
        else:
            # 开发环境，返回 Python 脚本路径
            return f'"{sys.executable}" "{os.path.abspath(sys.argv[0])}"'
