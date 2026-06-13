@echo off
cd /d "%~dp0"

echo ============================================
echo   MoodAlbum One-Click Deploy
echo ============================================
echo.

:: Step 1: Check Node.js
echo [1/5] Checking Node.js...
where node >nul 2>nul
if %errorlevel% neq 0 (
    echo Node.js not found. Installing...
    powershell -Command "Invoke-WebRequest -Uri 'https://nodejs.org/dist/v22.16.0/node-v22.16.0-x64.msi' -OutFile '%temp%\node-install.msi'"
    if not exist "%temp%\node-install.msi" (
        echo Download failed. Please install Node.js manually from https://nodejs.org/
        pause
        exit /b 1
    )
    echo Installing Node.js silently, please wait...
    msiexec /i "%temp%\node-install.msi" /qn /norestart
    timeout /t 15 /nobreak >nul
    set "PATH=%PATH%;C:\Program Files\nodejs"
    where node >nul 2>nul
    if %errorlevel% neq 0 (
        echo Node.js installed. Please close this window and run this script again.
        pause
        exit /b 0
    )
) else (
    for /f "tokens=*" %%v in ('node -v') do echo Found Node.js %%v
)
echo.

:: Step 2: Install dependencies
echo [2/5] Installing dependencies...
call npm install --production --loglevel=error
if %errorlevel% neq 0 (
    echo Failed to install dependencies.
    pause
    exit /b 1
)
echo Done.
echo.

:: Step 3: Firewall
echo [3/5] Opening firewall port 8787...
netsh advfirewall firewall add rule name="MoodAlbum-8787" dir=in action=allow protocol=tcp localport=8787 >nul 2>nul
echo Done.
echo.

:: Step 4: Install PM2
echo [4/5] Installing PM2 process manager...
call npm install -g pm2 --loglevel=error
call npm install -g pm2-windows-startup --loglevel=error
echo Done.
echo.

:: Step 5: Start service
echo [5/5] Starting MoodAlbum service...
pm2 delete moodalbum >nul 2>nul
pm2 start server\index.js --name moodalbum
pm2 save
pm2-startup install >nul 2>nul

echo.
echo ============================================
echo   Deploy Complete!
echo ============================================
echo.
echo   Mobile App: Open directly
echo   Admin Panel: http://YOUR_SERVER_IP:8787/admin
echo   Admin Pass: 123456
echo.
echo   Service will auto-start on reboot.
echo   Commands:
echo     pm2 restart moodalbum
echo     pm2 logs moodalbum
echo.
pause
