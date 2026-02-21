@echo off
chcp 65001 >nul
echo 🛑 停止BeautyBook系統...

docker-compose down

echo ✅ 系統已停止
pause
