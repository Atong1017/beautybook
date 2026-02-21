@echo off
echo 🚀 開始資料庫備份...

REM 生成時間戳
for /f "tokens=2 delims==" %%a in ('wmic OS Get localdatetime /value') do set "dt=%%a"
set "YY=%dt:~2,2%" & set "YYYY=%dt:~0,4%" & set "MM=%dt:~4,2%" & set "DD=%dt:~6,2%"
set "HH=%dt:~8,2%" & set "Min=%dt:~10,2%" & set "Sec=%dt:~12,2%"
set "timestamp=%YYYY%%MM%%DD%_%HH%%Min%%Sec%"

REM 創建備份目錄
if not exist "backups" mkdir backups

REM 讀取 .env 的預設值
set DB_USER=beautyuser
set DB_NAME=beautybook
set DB_PASS=beautypass

if exist ".env" (
    for /f "usebackq tokens=1,2 delims==" %%a in (".env") do (
        if /I "%%a"=="POSTGRES_USER" set "DB_USER=%%b"
        if /I "%%a"=="POSTGRES_DB" set "DB_NAME=%%b"
        if /I "%%a"=="POSTGRES_PASSWORD" set "DB_PASS=%%b"
    )
)

REM 執行備份
echo 📊 備份 PostgreSQL 資料庫 (%DB_NAME%)...
docker-compose exec -T -e PGPASSWORD=%DB_PASS% db pg_dump -U %DB_USER% -d %DB_NAME% --encoding=UTF8 > backups\beautybook_postgresql_%timestamp%.sql

if %errorlevel% equ 0 (
    echo ✅ 備份完成: backups\beautybook_postgresql_%timestamp%.sql
    
    REM 顯示檔案大小
    for %%A in (backups\beautybook_postgresql_%timestamp%.sql) do echo 📏 檔案大小: %%~zA bytes
    
    REM 壓縮備份檔案
    echo 🗜️ 壓縮備份檔案...
    powershell -command "Compress-Archive -Path 'backups\beautybook_postgresql_%timestamp%.sql' -DestinationPath 'backups\beautybook_postgresql_%timestamp%.zip' -Force"
    
    if %errorlevel% equ 0 (
        echo ✅ 壓縮完成: backups\beautybook_postgresql_%timestamp%.zip
        del backups\beautybook_postgresql_%timestamp%.sql
    )
    
    echo 🎉 資料庫備份成功完成！
) else (
    echo ❌ 備份失敗！
)

pause
