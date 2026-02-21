@echo off
chcp 65001 >nul

echo.
echo [BeautyBook 美容預約系統 v4.0 - 一鍵安裝]
echo ================================================
echo.
echo 功能特色：
echo   - 智慧預約系統
echo   - 儲值積分系統
echo   - 個人資料管理
echo   - 即時房間可用性檢查
echo   - 視覺化選擇回饋
echo   - 通知系統 (Email + LINE Bot)
echo   - LINE Bot 自動回覆
echo   - Menu Config 主選單
echo   - Rich Menu 圖形選單
echo   - 定時訊息系統
echo   - 資料庫備份還原
echo ================================================
echo.

echo [檢查 Docker 環境...]
docker --version >nul 2>&1
if %errorlevel% neq 0 (
    echo [錯誤] Docker 未安裝或未運行
    echo 請先安裝 Docker Desktop: https://www.docker.com/products/docker-desktop
    pause
    exit /b 1
)

docker-compose --version >nul 2>&1
if %errorlevel% neq 0 (
    echo [錯誤] Docker Compose 未安裝
    pause
    exit /b 1
)

echo [Docker 環境檢查完成]

echo.
echo [檢查環境配置檔案...]
if not exist ".env" (
    echo [提示] 複製環境配置範本...
    copy env.example .env >nul
    echo [成功] 已創建 .env 檔案
) else (
    echo [成功] .env 檔案已存在
)

echo.
set /p USE_EXT="❓ 是否要連接外部資料庫 (例如 AWS PostgreSQL)? (y/N): "
if /I "%USE_EXT%"=="y" (
    set /p DB_HOST="  🌐 資料庫主機 (Host, 如 13.214.62.29): "
    set /p DB_PORT="  🔌 連接埠 (Port, 預設 5432): "
    if "%DB_PORT%"=="" set DB_PORT=5432
    set /p DB_USER="  👤 使用者帳號 (User, 預設 postgres): "
    if "%DB_USER%"=="" set DB_USER=postgres
    set /p DB_PASS="  🔑 密碼: "
    set /p DB_NAME="  📂 資料庫名稱 (DB Name, 預設 beautybook): "
    if "%DB_NAME%"=="" set DB_NAME=beautybook

    echo [更新環境配置...]
    powershell -Command "(gc .env) -replace 'POSTGRES_HOST=.*', 'POSTGRES_HOST=%DB_HOST%' | Out-File -encoding utf8 .env"
    powershell -Command "(gc .env) -replace 'POSTGRES_PORT=.*', 'POSTGRES_PORT=%DB_PORT%' | Out-File -encoding utf8 .env"
    powershell -Command "(gc .env) -replace 'POSTGRES_USER=.*', 'POSTGRES_USER=%DB_USER%' | Out-File -encoding utf8 .env"
    powershell -Command "(gc .env) -replace 'POSTGRES_PASSWORD=.*', 'POSTGRES_PASSWORD=%DB_PASS%' | Out-File -encoding utf8 .env"
    powershell -Command "(gc .env) -replace 'POSTGRES_DB=.*', 'POSTGRES_DB=%DB_NAME%' | Out-File -encoding utf8 .env"
    
    set DOCKER_SERVICES=web worker beat redis
    echo [成功] 已設定外部資料庫且將跳過內建模組
) else (
    set DOCKER_SERVICES=
    echo [資訊] 將使用 Docker 內置資料庫
)

rem 讀取 .env 中的動態配置
set APP_PORT=8000
set ADMIN_USER=admin
set ADMIN_PASS=admin123

if exist ".env" (
    for /f "tokens=1,2 delims==" %%a in ('findstr /B "PORT=" .env') do (
        if /I "%%a"=="PORT" set APP_PORT=%%b
    )
    for /f "tokens=1,2 delims==" %%a in ('findstr /I "DJANGO_SUPERUSER_USERNAME=" .env') do (
        if /I "%%a"=="DJANGO_SUPERUSER_USERNAME" set ADMIN_USER=%%b
    )
    for /f "tokens=1,2 delims==" %%a in ('findstr /I "DJANGO_SUPERUSER_PASSWORD=" .env') do (
        if /I "%%a"=="DJANGO_SUPERUSER_PASSWORD" set ADMIN_PASS=%%b
    )
)

echo.
echo [準備資料夾...]
if not exist "backups" mkdir backups
if not exist "web\static" mkdir web\static
if not exist "web\media" mkdir web\media

echo.
echo [啟動 Docker 容器...]
docker-compose down >nul 2>&1
if "%DOCKER_SERVICES%"=="" (
    docker-compose up -d --build
) else (
    docker-compose up -d --build %DOCKER_SERVICES%
)

echo.
echo [等待服務啟動 (15秒)...]
timeout /t 15 /nobreak >nul

echo.
echo [檢查容器狀態...]
docker-compose ps | findstr "Up" >nul
if %errorlevel% equ 0 (
    echo [成功] 所有容器啟動成功
) else (
    echo [錯誤] 容器啟動失敗，請檢查日誌：
    echo docker-compose logs
    pause
    exit /b 1
)

echo.
docker cp backup_manager.py beautybook-web-1:/app/backup_manager.py >nul
echo [成功] 備份功能腳本已配置完成

echo.
echo [安裝完成！]
echo.
echo 訪問地址：
echo   主網站: http://localhost:%APP_PORT%
echo   管理後台: http://localhost:%APP_PORT%/admin/
echo   LINE Bot 管理: http://localhost:%APP_PORT%/admin/line/
echo.
echo 管理功能快速連結：
echo   - LINE Bot 配置: http://localhost:%APP_PORT%/admin/line/linebotconfig/
echo   - 主選單配置: http://localhost:%APP_PORT%/admin/line/menuconfig/
echo   - Rich Menu: http://localhost:%APP_PORT%/admin/line/richmenu/
echo   - 自動回覆: http://localhost:%APP_PORT%/admin/line/autoreplyrule/
echo   - 定時訊息: http://localhost:%APP_PORT%/admin/line/scheduledmessage/
echo.
echo 預設管理員帳號 (依據 .env 配置)：
echo   帳號: %ADMIN_USER%
echo   密碼: %ADMIN_PASS%
echo.
echo 重要提醒：
echo   1) 請立即登入管理後台修改預設密碼
echo   2) 配置 LINE Bot 的 Channel ID 與 Access Token
echo   3) 設定 Webhook URL 到 LINE Developers Console
echo   4) 自動回覆使用免費 API，定時訊息使用付費 API
echo.
echo 詳細說明請參考: README.md
echo.
pause
