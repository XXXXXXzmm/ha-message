"""设置界面模块 - 提供配置界面"""
import tkinter as tk
from tkinter import ttk, messagebox
import logging
from typing import Dict
from config import ConfigManager
from autostart import AutoStartManager


class SettingsWindow:
    """设置窗口"""
    
    def __init__(self, logger: logging.Logger = None):
        """
        初始化设置窗口
        
        Args:
            logger: 日志记录器
        """
        self.logger = logger or logging.getLogger(__name__)
        self.autostart_manager = AutoStartManager(self.logger)
        
        # 创建主窗口
        self.root = tk.Tk()
        self.root.title("Home Assistant 通知程序 - 设置")
        self.root.geometry("500x450")
        self.root.resizable(False, False)
        
        # 配置变量
        self.config_vars = {}
        
        # 创建界面
        self._create_widgets()
        
        # 加载当前配置
        self._load_config()
    
    def _create_widgets(self):
        """创建界面组件"""
        # 创建主框架
        main_frame = ttk.Frame(self.root, padding="10")
        main_frame.grid(row=0, column=0, sticky=(tk.W, tk.E, tk.N, tk.S))
        
        # MQTT 配置部分
        ttk.Label(main_frame, text="MQTT 配置", font=("", 10, "bold")).grid(
            row=0, column=0, columnspan=2, sticky=tk.W, pady=(0, 10)
        )
        
        # MQTT 主机
        ttk.Label(main_frame, text="MQTT 主机:").grid(row=1, column=0, sticky=tk.W, pady=5)
        self.config_vars["mqtt_host"] = tk.StringVar()
        ttk.Entry(main_frame, textvariable=self.config_vars["mqtt_host"], width=40).grid(
            row=1, column=1, sticky=(tk.W, tk.E), pady=5
        )
        
        # MQTT 端口
        ttk.Label(main_frame, text="MQTT 端口:").grid(row=2, column=0, sticky=tk.W, pady=5)
        self.config_vars["mqtt_port"] = tk.StringVar()
        ttk.Entry(main_frame, textvariable=self.config_vars["mqtt_port"], width=40).grid(
            row=2, column=1, sticky=(tk.W, tk.E), pady=5
        )
        
        # MQTT 用户名
        ttk.Label(main_frame, text="MQTT 用户名:").grid(row=3, column=0, sticky=tk.W, pady=5)
        self.config_vars["mqtt_username"] = tk.StringVar()
        ttk.Entry(main_frame, textvariable=self.config_vars["mqtt_username"], width=40).grid(
            row=3, column=1, sticky=(tk.W, tk.E), pady=5
        )
        
        # MQTT 密码
        ttk.Label(main_frame, text="MQTT 密码:").grid(row=4, column=0, sticky=tk.W, pady=5)
        self.config_vars["mqtt_password"] = tk.StringVar()
        ttk.Entry(main_frame, textvariable=self.config_vars["mqtt_password"], 
                 width=40, show="*").grid(row=4, column=1, sticky=(tk.W, tk.E), pady=5)
        
        # MQTT 主题
        ttk.Label(main_frame, text="MQTT 主题:").grid(row=5, column=0, sticky=tk.W, pady=5)
        self.config_vars["mqtt_topic"] = tk.StringVar()
        ttk.Entry(main_frame, textvariable=self.config_vars["mqtt_topic"], width=40).grid(
            row=5, column=1, sticky=(tk.W, tk.E), pady=5
        )
        
        # 其他配置部分
        ttk.Label(main_frame, text="其他配置", font=("", 10, "bold")).grid(
            row=6, column=0, columnspan=2, sticky=tk.W, pady=(15, 10)
        )
        
        # Home Assistant URL
        ttk.Label(main_frame, text="Home Assistant URL:").grid(row=7, column=0, sticky=tk.W, pady=5)
        self.config_vars["ha_url"] = tk.StringVar()
        ttk.Entry(main_frame, textvariable=self.config_vars["ha_url"], width=40).grid(
            row=7, column=1, sticky=(tk.W, tk.E), pady=5
        )
        
        # 图标路径
        ttk.Label(main_frame, text="图标路径:").grid(row=8, column=0, sticky=tk.W, pady=5)
        self.config_vars["icon_path"] = tk.StringVar()
        ttk.Entry(main_frame, textvariable=self.config_vars["icon_path"], width=40).grid(
            row=8, column=1, sticky=(tk.W, tk.E), pady=5
        )
        
        # 应用 ID
        ttk.Label(main_frame, text="应用 ID:").grid(row=9, column=0, sticky=tk.W, pady=5)
        self.config_vars["app_id"] = tk.StringVar()
        ttk.Entry(main_frame, textvariable=self.config_vars["app_id"], width=40).grid(
            row=9, column=1, sticky=(tk.W, tk.E), pady=5
        )
        
        # 自启动选项
        ttk.Label(main_frame, text="开机自启动", font=("", 10, "bold")).grid(
            row=10, column=0, columnspan=2, sticky=tk.W, pady=(15, 10)
        )
        
        self.autostart_var = tk.BooleanVar()
        ttk.Checkbutton(main_frame, text="启用开机自启动", 
                       variable=self.autostart_var).grid(
            row=11, column=0, columnspan=2, sticky=tk.W, pady=5
        )
        
        # 按钮框架
        button_frame = ttk.Frame(main_frame)
        button_frame.grid(row=12, column=0, columnspan=2, pady=(20, 0))
        
        # 保存按钮
        ttk.Button(button_frame, text="保存", command=self._save_config).pack(
            side=tk.LEFT, padx=5
        )
        
        # 取消按钮
        ttk.Button(button_frame, text="取消", command=self.root.destroy).pack(
            side=tk.LEFT, padx=5
        )
    
    def _load_config(self):
        """加载当前配置"""
        try:
            # 加载配置
            config = ConfigManager.load_config()
            
            # 设置界面值
            self.config_vars["mqtt_host"].set(config.get("mqtt_host", ""))
            self.config_vars["mqtt_port"].set(str(config.get("mqtt_port", "")))
            self.config_vars["mqtt_username"].set(config.get("mqtt_username", ""))
            self.config_vars["mqtt_password"].set(config.get("mqtt_password", ""))
            self.config_vars["mqtt_topic"].set(config.get("mqtt_topic", ""))
            self.config_vars["ha_url"].set(config.get("ha_url", ""))
            self.config_vars["icon_path"].set(config.get("icon_path", ""))
            self.config_vars["app_id"].set(config.get("app_id", ""))
            
            # 设置自启动状态
            self.autostart_var.set(self.autostart_manager.is_enabled())
            
            self.logger.info("配置已加载到设置界面")
            
        except Exception as e:
            self.logger.error(f"加载配置失败: {e}")
            messagebox.showerror("错误", f"加载配置失败: {e}")
    
    def _save_config(self):
        """保存配置"""
        try:
            # 构建配置字典
            config = {
                "mqtt_host": self.config_vars["mqtt_host"].get(),
                "mqtt_port": self.config_vars["mqtt_port"].get(),
                "mqtt_username": self.config_vars["mqtt_username"].get(),
                "mqtt_password": self.config_vars["mqtt_password"].get(),
                "mqtt_topic": self.config_vars["mqtt_topic"].get(),
                "ha_url": self.config_vars["ha_url"].get(),
                "icon_path": self.config_vars["icon_path"].get(),
                "app_id": self.config_vars["app_id"].get()
            }
            
            # 验证配置
            is_valid, error_msg = ConfigManager.validate_config(config)
            if not is_valid:
                messagebox.showerror("配置错误", error_msg)
                return
            
            # 保存配置
            if ConfigManager.save_config(config):
                self.logger.info("配置已保存")
                
                # 处理自启动设置
                if self.autostart_var.get():
                    if self.autostart_manager.enable():
                        self.logger.info("已启用开机自启动")
                    else:
                        messagebox.showwarning("警告", "启用开机自启动失败，可能需要管理员权限")
                else:
                    if self.autostart_manager.disable():
                        self.logger.info("已禁用开机自启动")
                    else:
                        messagebox.showwarning("警告", "禁用开机自启动失败")
                
                messagebox.showinfo("成功", "配置已保存")
                self.root.destroy()
            else:
                messagebox.showerror("错误", "保存配置失败")
                
        except Exception as e:
            self.logger.error(f"保存配置失败: {e}")
            messagebox.showerror("错误", f"保存配置失败: {e}")
    
    def show(self):
        """显示设置窗口"""
        self.root.mainloop()
