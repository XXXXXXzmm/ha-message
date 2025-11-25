@echo off
echo ========================================
echo Home Assistant 通知程序打包脚本
echo ========================================
echo.

echo 正在检查依赖...
pip install -r requirements.txt
echo.

echo 正在打包程序...
pyinstaller ha_notification.spec --clean
echo.

if exist "dist\HomeAssistantNotification.exe" (
    echo ========================================
    echo success！
    echo exe location: dist\HomeAssistantNotification.exe
    echo ========================================
) else (
    echo ========================================
    echo fail！
    echo ========================================
)

pause
