"""Rounded, borderless settings window for HA PC Bridge."""
import ctypes
import logging
import os
import re
import sys
import tkinter as tk
from tkinter import messagebox

import customtkinter as ctk
from PIL import Image, ImageDraw, ImageTk

from autostart import AutoStartManager
from config import ConfigManager
from resources import ResourceManager
from single_instance import INSTANCE_MUTEX_NAME


COLORS = {
    "transparent_key": "#010101",
    "background": "#F8F9FF",
    "sidebar": "#EFF4FF",
    "card": "#FFFFFF",
    "input": "#EFF4FF",
    "primary": "#004AC6",
    "primary_hover": "#2563EB",
    "active": "#DAE2FD",
    "text": "#0B1C30",
    "muted": "#5F6878",
    "outline": "#C3C6D7",
    "divider": "#E4E8F0",
    "white": "#FFFFFF",
    "danger": "#BA1A1A",
    "danger_hover": "#FFDFDC",
}

FONT_FAMILY = "Microsoft YaHei UI"
APP_WIDTH = 820
APP_HEIGHT = 650


def _font(size, weight="normal"):
    return ctk.CTkFont(family=FONT_FAMILY, size=size, weight=weight)


def _line_icon(kind, color, size=20):
    """Create a consistent antialiased line icon without external assets."""
    scale = 4
    canvas_size = size * scale
    image = Image.new("RGBA", (canvas_size, canvas_size), (0, 0, 0, 0))
    draw = ImageDraw.Draw(image)
    stroke = max(5, scale * 2)

    def point(x, y):
        return int(x * scale), int(y * scale)

    if kind == "mqtt":
        nodes = [(5, 6), (15, 5), (10, 15)]
        draw.line([point(6.6, 7.2), point(9, 13)], fill=color, width=stroke)
        draw.line([point(13.2, 6.5), point(11.2, 13)], fill=color, width=stroke)
        draw.line([point(7, 6), point(13, 5.4)], fill=color, width=stroke)
        for x, y in nodes:
            r = 2.2
            draw.ellipse([*point(x - r, y - r), *point(x + r, y + r)], outline=color, width=stroke)
    elif kind == "system":
        for y, knob in ((5, 7), (10, 13), (15, 9)):
            draw.line([point(3, y), point(17, y)], fill=color, width=stroke)
            draw.ellipse([*point(knob - 1.8, y - 1.8), *point(knob + 1.8, y + 1.8)], fill=COLORS["card"], outline=color, width=stroke)
    elif kind == "link":
        draw.rounded_rectangle([*point(2.5, 7), *point(11, 13)], radius=3 * scale, outline=color, width=stroke)
        draw.rounded_rectangle([*point(9, 7), *point(17.5, 13)], radius=3 * scale, outline=color, width=stroke)
        draw.line([point(7.5, 10), point(12.5, 10)], fill=color, width=stroke)
    elif kind == "power":
        draw.arc([*point(3, 3), *point(17, 17)], 310, 230, fill=color, width=stroke)
        draw.line([point(10, 2), point(10, 10)], fill=color, width=stroke)
    elif kind == "status":
        draw.line([point(3, 12), point(7, 12), point(9, 6), point(12, 15), point(14, 9), point(17, 9)], fill=color, width=stroke)
    elif kind == "terminal":
        draw.line([point(4, 6), point(8, 10), point(4, 14)], fill=color, width=stroke)
        draw.line([point(10, 14), point(17, 14)], fill=color, width=stroke)
    elif kind == "save":
        draw.rounded_rectangle([*point(3, 3), *point(17, 17)], radius=2 * scale, outline=color, width=stroke)
        draw.rectangle([*point(6, 3), *point(14, 8)], outline=color, width=stroke)
        draw.rectangle([*point(6, 11), *point(14, 17)], outline=color, width=stroke)

    image = image.resize((size, size), Image.Resampling.LANCZOS)
    return ctk.CTkImage(light_image=image, dark_image=image, size=(size, size))


def _rounded_canvas_rect(canvas, x1, y1, x2, y2, radius, **kwargs):
    points = [
        x1 + radius, y1,
        x2 - radius, y1,
        x2, y1,
        x2, y1 + radius,
        x2, y2 - radius,
        x2, y2,
        x2 - radius, y2,
        x1 + radius, y2,
        x1, y2,
        x1, y2 - radius,
        x1, y1 + radius,
        x1, y1,
    ]
    return canvas.create_polygon(points, smooth=True, splinesteps=24, **kwargs)


class ToggleSwitch(tk.Canvas):
    """Compact rounded switch with predictable Windows rendering."""

    def __init__(self, parent, variable):
        super().__init__(
            parent,
            width=46,
            height=26,
            bg=COLORS["card"],
            highlightthickness=0,
            borderwidth=0,
            cursor="hand2",
            takefocus=True,
        )
        self.variable = variable
        self.bind("<Button-1>", self._toggle)
        self.bind("<space>", self._toggle)
        self.variable.trace_add("write", lambda *_args: self._draw())
        self._draw()

    def _toggle(self, _event=None):
        self.variable.set(not self.variable.get())

    def _draw(self):
        self.delete("all")
        enabled = self.variable.get()
        track = COLORS["primary"] if enabled else "#B9C3D2"
        _rounded_canvas_rect(self, 1, 2, 45, 24, 11, fill=track, outline="")
        knob_x = 34 if enabled else 12
        self.create_oval(
            knob_x - 9,
            4,
            knob_x + 9,
            22,
            fill=COLORS["white"],
            outline=COLORS["white"],
        )


class SettingsWindow:
    """Three-page settings window based on the supplied Stitch desktop screens."""

    def __init__(self, logger: logging.Logger = None):
        self.logger = logger or logging.getLogger(__name__)
        self.autostart_manager = AutoStartManager(self.logger)
        self.config_vars = {}
        self.pages = {}
        self.nav_buttons = {}
        self._normal_geometry = None
        self._maximized = False
        self._drag_offset = (0, 0)
        self._password_visible = False
        self._status_refresh_job = None
        self._log_file_path = self._resolve_log_file_path()

        ctk.set_appearance_mode("light")
        ctk.set_default_color_theme("blue")
        self._set_windows_app_id()

        self.root = ctk.CTk(fg_color=COLORS["background"])
        self.root.title("Home Assistant 通知程序 - 设置")
        self.root.geometry(f"{APP_WIDTH}x{APP_HEIGHT}")
        self.root.minsize(800, 630)
        self.root.overrideredirect(True)
        self._set_window_icon()
        self._center_window()

        self._create_variables()
        self._create_widgets()
        self._load_config()
        self._show_page("status")

        self.root.update_idletasks()
        self._apply_taskbar_style()
        self.root.bind("<Map>", self._on_map)
        self.root.after(50, self.root.focus_force)

    @staticmethod
    def _set_windows_app_id():
        if sys.platform != "win32":
            return
        try:
            ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID("HA.PCBridge.Settings")
        except (AttributeError, OSError):
            pass

    def _enable_transparent_corners(self):
        if sys.platform != "win32":
            return
        try:
            self.root.wm_attributes("-transparentcolor", COLORS["transparent_key"])
        except tk.TclError:
            pass

    def _set_window_icon(self):
        icon_path = ResourceManager.get_resource_path("home.ico")
        try:
            self.root.iconbitmap(default=icon_path)
        except tk.TclError:
            self.logger.warning("无法设置窗口 ICO 图标: %s", icon_path)

        try:
            icon = Image.open(icon_path).convert("RGBA")
            self._window_icon = ImageTk.PhotoImage(icon.resize((64, 64), Image.Resampling.LANCZOS))
            self._header_icon = ctk.CTkImage(
                light_image=icon.resize((22, 22), Image.Resampling.LANCZOS),
                dark_image=icon.resize((22, 22), Image.Resampling.LANCZOS),
                size=(22, 22),
            )
            self.root.iconphoto(True, self._window_icon)
        except (OSError, tk.TclError):
            self._window_icon = None
            self._header_icon = None

    def _center_window(self):
        self.root.update_idletasks()
        x = max(0, (self.root.winfo_screenwidth() - APP_WIDTH) // 2)
        y = max(0, (self.root.winfo_screenheight() - APP_HEIGHT) // 2)
        self.root.geometry(f"{APP_WIDTH}x{APP_HEIGHT}+{x}+{y}")

    def _top_level_hwnd(self):
        hwnd = self.root.winfo_id()
        if sys.platform == "win32":
            parent = ctypes.windll.user32.GetParent(hwnd)
            if parent:
                hwnd = parent
        return hwnd

    def _apply_taskbar_style(self):
        """Keep a borderless Tk window visible in the Windows taskbar."""
        if sys.platform != "win32":
            return
        try:
            hwnd = self._top_level_hwnd()
            gwl_exstyle = -20
            ws_ex_toolwindow = 0x00000080
            ws_ex_appwindow = 0x00040000
            style = ctypes.windll.user32.GetWindowLongW(hwnd, gwl_exstyle)
            style = (style & ~ws_ex_toolwindow) | ws_ex_appwindow
            ctypes.windll.user32.SetWindowLongW(hwnd, gwl_exstyle, style)
        except (AttributeError, OSError):
            pass

    def _create_variables(self):
        for key in (
            "mqtt_host",
            "mqtt_port",
            "mqtt_username",
            "mqtt_password",
            "mqtt_topic",
            "ha_url",
            "icon_path",
            "app_id",
        ):
            self.config_vars[key] = tk.StringVar()
        self.autostart_var = tk.BooleanVar()

    def _create_widgets(self):
        self.window = ctk.CTkFrame(
            self.root,
            fg_color=COLORS["background"],
            bg_color=COLORS["background"],
            border_width=0,
            corner_radius=14,
        )
        self.window.pack(fill="both", expand=True, padx=1, pady=1)
        self.window.grid_rowconfigure(1, weight=1)
        self.window.grid_columnconfigure(0, weight=1)

        self._create_titlebar()

        body = ctk.CTkFrame(self.window, fg_color=COLORS["background"], corner_radius=0)
        body.grid(row=1, column=0, sticky="nsew", padx=1, pady=(0, 1))
        body.grid_rowconfigure(0, weight=1)
        body.grid_columnconfigure(1, weight=1)

        self._create_sidebar(body)
        self.content = ctk.CTkFrame(body, fg_color=COLORS["background"], corner_radius=0)
        self.content.grid(row=0, column=1, sticky="nsew")
        self.content.grid_rowconfigure(0, weight=1)
        self.content.grid_columnconfigure(0, weight=1)

        self.pages["mqtt"] = self._create_mqtt_page(self.content)
        self.pages["status"] = self._create_status_page(self.content)
        self.pages["system"] = self._create_system_page(self.content)

    def _create_titlebar(self):
        titlebar = ctk.CTkFrame(
            self.window,
            height=52,
            fg_color=COLORS["card"],
            corner_radius=13,
            border_width=0,
        )
        titlebar.grid(row=0, column=0, sticky="ew", padx=1, pady=1)
        titlebar.grid_propagate(False)
        titlebar.grid_columnconfigure(1, weight=1)
        self.titlebar = titlebar

        icon_label = ctk.CTkLabel(
            titlebar,
            text="" if self._header_icon else "⌂",
            image=self._header_icon,
            width=24,
            fg_color="transparent",
            text_color=COLORS["primary"],
            font=_font(15, "bold"),
        )
        icon_label.grid(row=0, column=0, padx=(18, 8), pady=13)

        title_label = ctk.CTkLabel(
            titlebar,
            text="Home Assistant 通知程序",
            text_color=COLORS["text"],
            font=_font(12, "bold"),
            anchor="w",
        )
        title_label.grid(row=0, column=1, sticky="w")

        controls = ctk.CTkFrame(titlebar, fg_color="transparent", corner_radius=0)
        controls.grid(row=0, column=2, sticky="e", padx=(0, 7))
        ctk.CTkButton(
            controls,
            text="—",
            width=38,
            height=34,
            corner_radius=7,
            fg_color="transparent",
            hover_color="#E8EDF6",
            text_color=COLORS["muted"],
            font=_font(13),
            command=self._minimize,
        ).pack(side="left", padx=1)
        self.maximize_button = ctk.CTkButton(
            controls,
            text="□",
            width=38,
            height=34,
            corner_radius=7,
            fg_color="transparent",
            hover_color="#E8EDF6",
            text_color=COLORS["muted"],
            font=_font(15),
            command=self._toggle_maximize,
        )
        self.maximize_button.pack(side="left", padx=1)
        ctk.CTkButton(
            controls,
            text="×",
            width=38,
            height=34,
            corner_radius=7,
            fg_color="transparent",
            hover_color=COLORS["danger_hover"],
            text_color=COLORS["muted"],
            font=_font(17),
            command=self.root.destroy,
        ).pack(side="left", padx=1)

        for widget in (titlebar, icon_label, title_label):
            widget.bind("<ButtonPress-1>", self._start_move)
            widget.bind("<B1-Motion>", self._move_window)
            widget.bind("<Double-Button-1>", lambda _event: self._toggle_maximize())

        ctk.CTkFrame(
            self.window,
            height=1,
            fg_color=COLORS["divider"],
            corner_radius=0,
        ).place(x=2, y=51, relwidth=0.996)

    def _start_move(self, event):
        if self._maximized:
            return
        self._drag_offset = (event.x_root - self.root.winfo_x(), event.y_root - self.root.winfo_y())

    def _move_window(self, event):
        if self._maximized:
            return
        x = event.x_root - self._drag_offset[0]
        y = event.y_root - self._drag_offset[1]
        self.root.geometry(f"+{x}+{y}")

    def _minimize(self):
        self.root.overrideredirect(False)
        self.root.iconify()

    def _on_map(self, _event=None):
        if self.root.state() == "normal":
            self.root.after(20, self._restore_borderless)

    def _restore_borderless(self):
        self.root.overrideredirect(True)
        self._apply_taskbar_style()

    def _toggle_maximize(self):
        if self._maximized:
            if self._normal_geometry:
                self.root.geometry(self._normal_geometry)
            self._maximized = False
            self.maximize_button.configure(text="□")
            return

        self._normal_geometry = self.root.geometry()
        if sys.platform == "win32":
            class Rect(ctypes.Structure):
                _fields_ = [("left", ctypes.c_long), ("top", ctypes.c_long), ("right", ctypes.c_long), ("bottom", ctypes.c_long)]

            rect = Rect()
            ctypes.windll.user32.SystemParametersInfoW(0x0030, 0, ctypes.byref(rect), 0)
            self.root.geometry(f"{rect.right - rect.left}x{rect.bottom - rect.top}+{rect.left}+{rect.top}")
        else:
            self.root.geometry(f"{self.root.winfo_screenwidth()}x{self.root.winfo_screenheight()}+0+0")
        self._maximized = True
        self.maximize_button.configure(text="❐")

    def _create_sidebar(self, parent):
        sidebar = ctk.CTkFrame(
            parent,
            width=218,
            fg_color=COLORS["sidebar"],
            corner_radius=12,
            border_width=0,
        )
        sidebar.grid(row=0, column=0, sticky="ns", padx=(0, 0), pady=(0, 0))
        sidebar.grid_propagate(False)

        self.nav_icons = {
            "status": {
                "active": _line_icon("status", COLORS["primary"]),
                "inactive": _line_icon("status", COLORS["muted"]),
            },
            "mqtt": {
                "active": _line_icon("mqtt", COLORS["primary"]),
                "inactive": _line_icon("mqtt", COLORS["muted"]),
            },
            "system": {
                "active": _line_icon("system", COLORS["primary"]),
                "inactive": _line_icon("system", COLORS["muted"]),
            },
        }

        nav_stack = ctk.CTkFrame(sidebar, fg_color="transparent", corner_radius=0)
        nav_stack.pack(fill="x", pady=(18, 0))
        self.nav_buttons["status"] = self._nav_button(
            nav_stack, "运行状态", self.nav_icons["status"]["inactive"], lambda: self._show_page("status")
        )
        self.nav_buttons["mqtt"] = self._nav_button(
            nav_stack, "MQTT 配置", self.nav_icons["mqtt"]["inactive"], lambda: self._show_page("mqtt")
        )
        self.nav_buttons["system"] = self._nav_button(
            nav_stack, "系统设置", self.nav_icons["system"]["inactive"], lambda: self._show_page("system")
        )

        ctk.CTkLabel(
            sidebar,
            text="HA PC Bridge",
            text_color="#8993A4",
            font=_font(10),
            anchor="w",
        ).pack(side="bottom", fill="x", padx=20, pady=20)

    def _nav_button(self, parent, text, image, command):
        button = ctk.CTkButton(
            parent,
            text=text,
            image=image,
            compound="left",
            anchor="w",
            width=174,
            height=38,
            corner_radius=19,
            border_width=0,
            fg_color="transparent",
            hover_color="#E5EEFF",
            text_color=COLORS["muted"],
            font=_font(11),
            command=command,
        )
        button.pack(padx=18, pady=3)
        return button

    def _create_page(self, parent, title, subtitle, include_footer=True):
        page = ctk.CTkFrame(parent, fg_color=COLORS["background"], corner_radius=0)
        page.grid_columnconfigure(0, weight=1)
        page.grid_rowconfigure(1, weight=1)

        header = ctk.CTkFrame(page, fg_color="transparent", corner_radius=0)
        header.grid(row=0, column=0, sticky="ew", padx=28, pady=(22, 12))
        ctk.CTkLabel(
            header,
            text=title,
            text_color=COLORS["text"],
            font=_font(20, "bold"),
            anchor="w",
        ).pack(fill="x")
        ctk.CTkLabel(
            header,
            text=subtitle,
            text_color=COLORS["muted"],
            font=_font(10),
            anchor="w",
        ).pack(fill="x", pady=(3, 0))

        content = ctk.CTkFrame(page, fg_color="transparent", corner_radius=0)
        content.grid(row=1, column=0, sticky="nsew", padx=28)
        content.grid_columnconfigure(0, weight=1)

        footer = ctk.CTkFrame(page, fg_color="transparent", corner_radius=0)
        if include_footer:
            footer.grid(row=2, column=0, sticky="ew", padx=28, pady=(12, 16))
            ctk.CTkFrame(footer, height=1, fg_color=COLORS["divider"], corner_radius=0).pack(fill="x", pady=(0, 11))
        return page, content, footer

    def _create_card(self, parent):
        return ctk.CTkFrame(
            parent,
            fg_color=COLORS["card"],
            corner_radius=12,
            border_width=0,
        )

    def _field(self, parent, label, key, password=False, hint=None, input_color=None):
        field = ctk.CTkFrame(parent, fg_color="transparent", corner_radius=0)
        field.pack(fill="x", pady=(0, 7))
        ctk.CTkLabel(
            field,
            text=label,
            text_color=COLORS["text"],
            font=_font(10, "bold"),
            anchor="w",
        ).pack(fill="x", pady=(0, 4))

        color = input_color or COLORS["input"]
        if password:
            entry_box = ctk.CTkFrame(
                field,
                height=34,
                fg_color=color,
                corner_radius=8,
                border_width=0,
            )
            entry_box.pack(fill="x")
            entry_box.pack_propagate(False)
            self.password_entry = ctk.CTkEntry(
                entry_box,
                textvariable=self.config_vars[key],
                show="*",
                fg_color="transparent",
                border_width=0,
                corner_radius=0,
                text_color=COLORS["text"],
                font=_font(10),
            )
            self.password_entry.pack(side="left", fill="both", expand=True, padx=(3, 0))
            self.password_button = ctk.CTkButton(
                entry_box,
                text="显示",
                width=48,
                height=26,
                corner_radius=6,
                fg_color="transparent",
                hover_color="#DDE7F8",
                text_color=COLORS["muted"],
                font=_font(9),
                command=self._toggle_password,
            )
            self.password_button.pack(side="right", padx=4, pady=4)
            entry = self.password_entry
        else:
            entry = ctk.CTkEntry(
                field,
                textvariable=self.config_vars[key],
                height=34,
                corner_radius=8,
                border_width=0,
                fg_color=color,
                text_color=COLORS["text"],
                font=_font(10),
            )
            entry.pack(fill="x")

        if hint:
            ctk.CTkLabel(
                field,
                text=hint,
                text_color="#8993A4",
                font=_font(8),
                anchor="w",
            ).pack(fill="x", pady=(3, 0))
        return field

    def _resolve_log_file_path(self):
        """Find the file handler used by the running application's logger."""
        for handler in self.logger.handlers:
            path = getattr(handler, "baseFilename", None)
            if path:
                return path

        app_dir = os.path.dirname(sys.executable if getattr(sys, "frozen", False) else os.path.abspath(__file__))
        return os.path.join(app_dir, "ha_notification.log")

    def _create_status_page(self, parent):
        page, content, _footer = self._create_page(
            parent,
            "运行状态",
            "实时监控应用程序的连接状态和系统日志。",
            include_footer=False,
        )

        status_card = self._create_card(content)
        status_card.pack(fill="x")
        self._section_heading(status_card, "status", "当前状态")

        status_row = ctk.CTkFrame(
            status_card,
            fg_color=COLORS["input"],
            corner_radius=8,
            border_width=0,
            height=58,
        )
        status_row.pack(fill="x", padx=16, pady=(0, 16))
        status_row.pack_propagate(False)

        status_copy = ctk.CTkFrame(status_row, fg_color="transparent", corner_radius=0)
        status_copy.pack(side="left", fill="both", expand=True, padx=14, pady=8)
        ctk.CTkLabel(
            status_copy,
            text="MQTT 连接",
            text_color=COLORS["muted"],
            font=_font(9),
            anchor="w",
        ).pack(fill="x")
        self.mqtt_status_label = ctk.CTkLabel(
            status_copy,
            text="检查中",
            text_color=COLORS["text"],
            font=_font(10, "bold"),
            anchor="w",
        )
        self.mqtt_status_label.pack(fill="x", pady=(1, 0))
        self.mqtt_status_dot = ctk.CTkFrame(
            status_row,
            width=10,
            height=10,
            fg_color="#22C55E",
            corner_radius=5,
        )
        self.mqtt_status_dot.pack(side="right", padx=16)

        log_card = self._create_card(content)
        log_card.pack(fill="x", pady=(14, 0))
        self._section_heading(log_card, "terminal", "运行日志")

        self.log_text = ctk.CTkTextbox(
            log_card,
            height=200,
            fg_color="#213145",
            text_color="#EAF1FF",
            corner_radius=8,
            border_width=0,
            font=("Consolas", 9),
            wrap="word",
            activate_scrollbars=True,
        )
        self.log_text.pack(fill="x", padx=16, pady=(0, 16))
        self._configure_log_tags()
        self._refresh_status_page()
        return page

    def _configure_log_tags(self):
        text_widget = getattr(self.log_text, "_textbox", self.log_text)
        text_widget.tag_configure("INFO", foreground="#B4C5FF")
        text_widget.tag_configure("WARNING", foreground="#E0E3E5")
        text_widget.tag_configure("ERROR", foreground="#FF8A80")
        text_widget.tag_configure("DEBUG", foreground="#B5C0D2")

    def _read_log_lines(self, limit=160):
        try:
            with open(self._log_file_path, "r", encoding="utf-8", errors="replace") as log_file:
                return log_file.readlines()[-limit:]
        except (OSError, UnicodeError):
            return []

    @staticmethod
    def _format_log_line(line):
        """Convert the file logger format into the compact Stitch-style view."""
        raw = line.rstrip("\r\n")
        match = re.match(
            r"^(?P<date>\d{4}-\d{2}-\d{2}) (?P<time>\d{2}:\d{2}:\d{2}) - .*? - (?P<level>[A-Z]+) - (?P<message>.*)$",
            raw,
        )
        if not match:
            return "", raw, "INFO"
        return f"[{match.group('time')}]", match.group("message"), match.group("level")

    def _mqtt_connection_state(self, lines):
        if sys.platform == "win32" and not self._background_instance_running():
            return "未连接", "#EF4444"

        state = "未连接"
        color = "#EF4444"
        for line in lines:
            _timestamp, message, _level = self._format_log_line(line)
            if "MQTT 连接成功" in message:
                state, color = "已连接", "#22C55E"
            elif any(token in message for token in ("MQTT 连接失败", "MQTT 意外断开", "MQTT 正常断开", "启动 MQTT 客户端失败")):
                state, color = "未连接", "#EF4444"
        return state, color

    @staticmethod
    def _background_instance_running():
        """Check the same named mutex used by the tray process."""
        if sys.platform != "win32":
            return True
        try:
            kernel32 = ctypes.windll.kernel32
            kernel32.OpenMutexW.argtypes = [ctypes.c_uint32, ctypes.c_int, ctypes.c_wchar_p]
            kernel32.OpenMutexW.restype = ctypes.c_void_p
            kernel32.CloseHandle.argtypes = [ctypes.c_void_p]
            handle = kernel32.OpenMutexW(0x00100000, 0, INSTANCE_MUTEX_NAME)
            if handle:
                kernel32.CloseHandle(handle)
                return True
        except (AttributeError, OSError):
            pass
        return False

    def _refresh_status_page(self):
        lines = self._read_log_lines()
        state, color = self._mqtt_connection_state(lines)
        if hasattr(self, "mqtt_status_label"):
            self.mqtt_status_label.configure(text=state)
            self.mqtt_status_dot.configure(fg_color=color)

        if hasattr(self, "log_text"):
            text_widget = getattr(self.log_text, "_textbox", self.log_text)
            text_widget.configure(state="normal")
            text_widget.delete("1.0", "end")
            if lines:
                for line in lines:
                    timestamp, message, level = self._format_log_line(line)
                    prefix = f"{timestamp:<10} {level:<7} " if timestamp else ""
                    text_widget.insert("end", prefix, level if level in ("INFO", "WARNING", "ERROR", "DEBUG") else "INFO")
                    text_widget.insert("end", f"{message}\n")
            else:
                text_widget.insert("end", "暂无日志\n", "INFO")
            text_widget.configure(state="disabled")
            text_widget.see("end")

        if self.root.winfo_exists():
            self._status_refresh_job = self.root.after(2000, self._refresh_status_page)

    def _create_mqtt_page(self, parent):
        page, content, footer = self._create_page(
            parent,
            "MQTT 配置",
            "设置连接到 Home Assistant 的 MQTT 代理服务器参数。",
        )
        card = self._create_card(content)
        card.pack(fill="x")
        fields = ctk.CTkFrame(card, fg_color="transparent", corner_radius=0)
        fields.pack(fill="x", padx=16, pady=(14, 8))
        self._field(fields, "MQTT 主机", "mqtt_host")
        self._field(fields, "MQTT 端口", "mqtt_port")
        self._field(fields, "MQTT 用户名", "mqtt_username")
        self._field(fields, "MQTT 密码", "mqtt_password", password=True)
        self._field(fields, "MQTT 主题", "mqtt_topic", hint="用于接收通知的 MQTT Topic。")
        self._create_actions(footer, "保存配置")
        return page

    def _section_heading(self, parent, icon_kind, title):
        heading = ctk.CTkFrame(parent, fg_color="transparent", corner_radius=0)
        heading.pack(fill="x", padx=16, pady=(13, 10))
        icon_bg = ctk.CTkFrame(heading, width=34, height=34, fg_color="#E8EEFF", corner_radius=8)
        icon_bg.pack(side="left", padx=(0, 10))
        icon_bg.pack_propagate(False)
        ctk.CTkLabel(icon_bg, text="", image=_line_icon(icon_kind, COLORS["primary"], 18)).pack(expand=True)
        ctk.CTkLabel(
            heading,
            text=title,
            text_color=COLORS["text"],
            font=_font(13, "bold"),
            anchor="w",
        ).pack(side="left")
        ctk.CTkFrame(parent, height=1, fg_color=COLORS["divider"], corner_radius=0).pack(fill="x", padx=16)

    def _create_system_page(self, parent):
        page, content, footer = self._create_page(
            parent,
            "系统设置",
            "配置应用程序的全局行为和连接参数。",
        )

        other_card = self._create_card(content)
        other_card.pack(fill="x")
        self._section_heading(other_card, "link", "其他配置")
        other_fields = ctk.CTkFrame(other_card, fg_color="transparent", corner_radius=0)
        other_fields.pack(fill="x", padx=16, pady=(11, 8))
        self._field(other_fields, "Home Assistant URL", "ha_url", input_color=COLORS["card"])

        two_column = ctk.CTkFrame(other_fields, fg_color="transparent", corner_radius=0)
        two_column.pack(fill="x")
        two_column.grid_columnconfigure((0, 1), weight=1, uniform="system_fields")
        icon_field = ctk.CTkFrame(two_column, fg_color="transparent", corner_radius=0)
        icon_field.grid(row=0, column=0, sticky="ew", padx=(0, 6))
        app_field = ctk.CTkFrame(two_column, fg_color="transparent", corner_radius=0)
        app_field.grid(row=0, column=1, sticky="ew", padx=(6, 0))
        self._field(icon_field, "图标路径", "icon_path", input_color=COLORS["card"])
        self._field(app_field, "应用 ID", "app_id", input_color=COLORS["card"])

        auto_card = self._create_card(content)
        auto_card.pack(fill="x", pady=(14, 0))
        self._section_heading(auto_card, "power", "开机自启动")
        switch_row = ctk.CTkFrame(auto_card, fg_color="transparent", corner_radius=0)
        switch_row.pack(fill="x", padx=16, pady=(12, 15))
        switch_text = ctk.CTkFrame(switch_row, fg_color="transparent", corner_radius=0)
        switch_text.pack(side="left", fill="x", expand=True)
        ctk.CTkLabel(
            switch_text,
            text="启用开机自启动",
            text_color=COLORS["text"],
            font=_font(10, "bold"),
            anchor="w",
        ).pack(fill="x")
        ctk.CTkLabel(
            switch_text,
            text="在系统登录时自动运行此程序",
            text_color=COLORS["muted"],
            font=_font(9),
            anchor="w",
        ).pack(fill="x", pady=(2, 0))
        self.autostart_switch = ToggleSwitch(switch_row, self.autostart_var)
        self.autostart_switch.pack(side="right", padx=(14, 0))

        self._create_actions(footer, "保存设置")
        return page

    def _create_actions(self, parent, save_text):
        buttons = ctk.CTkFrame(parent, fg_color="transparent", corner_radius=0)
        buttons.pack(anchor="e")
        ctk.CTkButton(
            buttons,
            text="取消",
            width=84,
            height=36,
            corner_radius=8,
            border_width=0,
            fg_color=COLORS["input"],
            hover_color="#EEF3FC",
            text_color=COLORS["primary"],
            font=_font(10, "bold"),
            command=self.root.destroy,
        ).pack(side="left", padx=(0, 10))
        ctk.CTkButton(
            buttons,
            text=save_text,
            image=_line_icon("save", COLORS["white"], 16),
            compound="left",
            width=122,
            height=36,
            corner_radius=8,
            fg_color=COLORS["primary"],
            hover_color=COLORS["primary_hover"],
            text_color=COLORS["white"],
            font=_font(10, "bold"),
            command=self._save_config,
        ).pack(side="left")

    def _show_page(self, page_name):
        for name, page in self.pages.items():
            if name == page_name:
                page.grid(row=0, column=0, sticky="nsew")
                page.tkraise()
            else:
                page.grid_remove()

        for name, button in self.nav_buttons.items():
            active = name == page_name
            button.configure(
                fg_color=COLORS["active"] if active else "transparent",
                text_color=COLORS["primary"] if active else COLORS["muted"],
                image=self.nav_icons[name]["active" if active else "inactive"],
                font=_font(11, "bold" if active else "normal"),
            )

    def _toggle_password(self):
        self._password_visible = not self._password_visible
        self.password_entry.configure(show="" if self._password_visible else "*")
        self.password_button.configure(text="隐藏" if self._password_visible else "显示")

    def _load_config(self):
        try:
            config = ConfigManager.load_config()
            for key in self.config_vars:
                value = config.get(key, "")
                self.config_vars[key].set(str(value) if value is not None else "")
            self.autostart_var.set(self.autostart_manager.is_enabled())
            self.logger.info("配置已加载到设置界面")
        except Exception as exc:
            self.logger.error("加载配置失败: %s", exc)
            messagebox.showerror("错误", f"加载配置失败: {exc}", parent=self.root)

    def _save_config(self):
        try:
            config = {key: variable.get() for key, variable in self.config_vars.items()}
            is_valid, error_msg = ConfigManager.validate_config(config)
            if not is_valid:
                messagebox.showerror("配置错误", error_msg, parent=self.root)
                return

            if not ConfigManager.save_config(config):
                messagebox.showerror("错误", "保存配置失败", parent=self.root)
                return

            self.logger.info("配置已保存")
            if self.autostart_var.get():
                if not self.autostart_manager.enable():
                    messagebox.showwarning(
                        "警告",
                        "启用开机自启动失败，可能需要管理员权限",
                        parent=self.root,
                    )
            elif not self.autostart_manager.disable():
                messagebox.showwarning("警告", "禁用开机自启动失败", parent=self.root)

            messagebox.showinfo("成功", "配置已保存", parent=self.root)
            self.root.destroy()
        except Exception as exc:
            self.logger.error("保存配置失败: %s", exc)
            messagebox.showerror("错误", f"保存配置失败: {exc}", parent=self.root)

    def show(self):
        self.root.mainloop()
