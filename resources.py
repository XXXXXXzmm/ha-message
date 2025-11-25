"""资源管理模块 - 处理打包后的资源路径"""
import os
import sys


class ResourceManager:
    """资源管理器，处理开发环境和打包环境的资源路径"""
    
    @staticmethod
    def get_resource_path(relative_path: str) -> str:
        """
        获取资源文件的绝对路径
        支持开发环境和 PyInstaller 打包环境
        
        Args:
            relative_path: 相对路径
            
        Returns:
            str: 资源文件的绝对路径
        """
        try:
            # PyInstaller 创建临时文件夹，路径存储在 _MEIPASS 中
            base_path = sys._MEIPASS
        except AttributeError:
            # 开发环境，使用当前文件所在目录
            base_path = os.path.abspath(".")
        
        resource_path = os.path.join(base_path, relative_path)
        
        # 如果资源不存在，尝试在当前目录查找
        if not os.path.exists(resource_path):
            resource_path = os.path.abspath(relative_path)
        
        return resource_path
