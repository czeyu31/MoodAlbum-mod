@echo off
echo ========================================
echo   MoodAlbum 云服务器部署脚本
echo ========================================
echo.

REM 1. 检查 Node.js
where node >nul 2>nul
if %errorlevel% neq 0 (
    echo [错误] 未检测到 Node.js，请先安装: https://nodejs.org/
    pause
    exit /b 1
)
echo [OK] Node.js 已安装

REM 2. 安装依赖
echo.
echo [步骤] 安装依赖...
call npm install --production
if %errorlevel% neq 0 (
    echo [错误] 依赖安装失败
    pause
    exit /b 1
)
echo [OK] 依赖安装完成

REM 3. 创建 .env（如不存在）
if not exist .env (
    echo [步骤] 创建配置文件...
    (
        echo ADMIN_PASSCODE=123456
        echo SESSION_SECRET=mood-album-secret-key-2026
        echo PORT=8787
    ) > .env
    echo [OK] 配置文件已创建（请修改 .env 中的 ADMIN_PASSCODE）
)

REM 4. 启动服务
echo.
echo [步骤] 启动服务...
echo [提示] 服务启动后请勿关闭此窗口
echo [提示] 手机 APP 将通过 http://106.53.76.110:8787 访问
echo.
node server\index.js
