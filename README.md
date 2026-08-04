# Home Assistant MQTT 通知程序

这是一个用于接收 Home Assistant MQTT 消息并在 Windows 系统上显示通知的程序。

## 功能特性

- ✅ 通过 MQTT 协议接收 Home Assistant 消息
- ✅ 在 Windows 系统上显示 Toast 通知
- ✅ 支持带“复制”按钮的通知
- ✅ 支持环境变量和 .env 文件配置
- ✅ 开机自启动功能（写入注册表）
- ✅ 图形化设置界面
- ✅ 系统托盘运行（设置、退出）
- ✅ 单实例运行，重复启动不会产生多个托盘图标
- ✅ 日志记录和自动轮转
- ✅ 单文件可执行程序打包

## 安装

### 方式 1: 使用源代码

1. 克隆或下载本项目
2. 安装依赖：
```bash
pip install -r requirements.txt
```

3. 复制 `.env.example` 为 `.env` 并修改配置：
```bash
copy .env.example .env
```

4. 编辑 `.env` 文件，填入你的 MQTT 服务器信息

### 方式 2: 使用打包的可执行文件

1. 打包完成后，在 `dist` 目录找到 `HomeAssistantNotification.exe`
2. 首次运行前需要配置参数（见下方"配置方法"）
3. 配置完成后即可正常使用

## 使用方法

### 配置方法（首次使用必读）

**方法 1: 使用图形界面配置（推荐）**

```bash
# 源代码方式
python main.py --settings

# 可执行文件方式（在 dist 目录）
HomeAssistantNotification.exe --settings
# 或双击 dist_settings.bat
```

在设置界面中，你可以：
- 配置 MQTT 连接参数（服务器地址、端口、用户名、密码）
- 设置 MQTT 订阅主题
- 设置 Home Assistant URL（点击通知时打开）
- 配置图标路径
- 启用/禁用开机自启动

**方法 2: 手动创建配置文件**

在程序目录（或 dist 目录）下创建 `.env` 文件：

```env
MQTT_HOST=192.168.10.201
MQTT_PORT=1883
MQTT_USERNAME=emqx
MQTT_PASSWORD=your_password_here
MQTT_TOPIC=/homeassistant/win10/message
HA_URL=http://192.168.10.23:8123
ICON_PATH=home.ico
APP_ID=home assistant
```

### 运行程序

配置完成后运行程序：

```bash
# 源代码方式
python main.py

# 可执行文件方式
HomeAssistantNotification.exe
```

正常运行后程序会驻留在 Windows 系统托盘。右键托盘图标可以：

- 打开设置窗口
- 退出程序

选择“退出”时，程序会断开 MQTT 连接后结束运行。
重复双击程序时，后续启动会自动退出，只保留第一个后台实例。
第一个后台实例启动成功后，会主动弹出“已启动，正在后台运行”的系统通知。

### 使用快捷方式（可执行文件）

为了方便使用，可以创建 Windows 快捷方式：

1. **设置界面快捷方式**：
   - 右键 `HomeAssistantNotification.exe` → 创建快捷方式
   - 右键快捷方式 → 属性
   - 在"目标"后添加 ` --settings`
   - 重命名为"Home Assistant 设置"

2. **正常运行快捷方式**：
   - 直接创建快捷方式即可

## 配置说明

### 通知消息格式

原有纯文本 MQTT 消息保持不变：程序使用当前时间作为标题，将整段文本作为通知正文。

需要指定标题和正文时，发送 JSON：

```json
{
  "title": "Home Assistant",
  "message": "这是一条普通通知"
}
```

需要显示“复制”按钮时，在 JSON 中增加 `type: "copy"`：

```json
{
  "type": "copy",
  "title": "验证码",
  "message": "你的验证码是 123456",
  "copy_text": "123456"
}
```

- `type` 为 `copy` 时显示复制按钮；省略时显示普通通知。
- `message` 是通知中显示的内容。
- `copy_text` 是点击“复制”后写入剪贴板的内容；省略时复制 `message`。
- `title` 可选；省略时继续显示当前时间。

无法解析或缺少有效 `message` 的内容会回退为原来的纯文本通知。

### 环境变量 / .env 文件

程序支持以下配置项：

| 配置项 | 说明 | 默认值 |
|--------|------|--------|
| `MQTT_HOST` | MQTT 服务器地址 | localhost |
| `MQTT_PORT` | MQTT 服务器端口 | 1883 |
| `MQTT_USERNAME` | MQTT 用户名 | (空) |
| `MQTT_PASSWORD` | MQTT 密码 | (空) |
| `MQTT_TOPIC` | 订阅的主题 | /homeassistant/win10/message |
| `HA_URL` | Home Assistant URL | http://localhost:8123 |
| `ICON_PATH` | 通知图标路径 | home.ico |
| `APP_ID` | 应用 ID | home assistant |

### 配置优先级

配置加载优先级：**环境变量 > .env 文件 > 默认值**

## 开机自启动

程序支持开机自启动功能：

1. 运行 `python main.py --settings` 打开设置界面
2. 勾选"启用开机自启动"
3. 点击"保存"

**注意：** 启用/禁用自启动可能需要管理员权限。

## 打包为可执行文件

### Windows

运行打包脚本：
```bash
build.bat
```

或手动打包：
```bash
pyinstaller ha_notification.spec --clean
```

打包后的文件位于 `dist` 目录。

## 日志

程序会自动记录日志到 `ha_notification.log` 文件。

日志功能：
- 记录程序启动、MQTT 连接状态
- 记录接收到的消息
- 记录错误和异常信息
- 自动轮转（单个文件最大 10MB，保留 5 个备份）

## 故障排查

### 程序无法连接到 MQTT 服务器

1. 检查 MQTT 服务器地址和端口是否正确
2. 检查用户名和密码是否正确
3. 检查防火墙设置
4. 查看日志文件 `ha_notification.log`

### 通知不显示

1. 检查 Windows 通知设置是否允许通知
2. 检查图标文件路径是否正确
3. 查看日志文件确认是否收到消息

### 自启动设置失败

1. 尝试以管理员身份运行程序
2. 检查注册表权限

## 项目结构

```
.
├── main.py              # 主程序入口
├── config.py            # 配置管理模块
├── mqtt_client.py       # MQTT 客户端模块
├── autostart.py         # 开机自启动模块
├── settings_gui.py      # 设置界面模块
├── logger.py            # 日志管理模块
├── resources.py         # 资源管理模块
├── requirements.txt     # Python 依赖
├── ha_notification.spec # PyInstaller 配置
├── build.bat            # 打包脚本
├── .env.example         # 配置文件示例
├── home.ico             # 程序图标
└── README.md            # 说明文档
```

## 许可证

MIT License

## 贡献

欢迎提交 Issue 和 Pull Request！
