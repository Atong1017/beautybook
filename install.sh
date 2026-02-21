#!/bin/bash

echo ""
echo "🚀 BeautyBook 美容預約系統 v4.0 - 一鍵安裝"
echo "================================================"
echo ""
echo "📋 功能特色："
echo "  ✅ 智慧預約系統（點擊式多時段選擇）"
echo "  ✅ 儲值積分系統（彈性儲值方案）"
echo "  ✅ 個人資料管理（上2下2佈局）"
echo "  ✅ 即時房間可用性檢查"
echo "  ✅ 視覺化選擇回饋"
echo "  ✅ 通知系統（Email + LINE Bot）"
echo "  ✅ LINE Bot自動回覆（免費API）"
echo "  ✅ Menu Config主選單（支援連結）"
echo "  ✅ Rich Menu圖形選單"
echo "  ✅ 定時訊息系統（付費API）"
echo "  ✅ 資料庫備份還原功能"
echo "================================================"
echo ""

echo "🔍 檢查Docker環境..."
if ! command -v docker &> /dev/null; then
    echo "❌ Docker未安裝"
    echo "請先安裝Docker: https://docs.docker.com/get-docker/"
    exit 1
fi

if ! docker compose version &> /dev/null; then
    echo "❌ Docker Compose未安裝"
    echo "請先安裝Docker Compose"
    exit 1
fi

echo "✅ Docker環境檢查完成"

echo ""
echo "🔧 檢查環境配置檔案..."
if [ ! -f ".env" ]; then
    echo "📝 複製環境配置範本..."
    cp env.example .env
    echo "✅ 已創建 .env 檔案"
else
    echo "✅ .env 檔案已存在"
fi

# 資料庫配置互動
echo ""
read -p "❓ 是否要連接外部資料庫 (例如 AWS PostgreSQL)? (y/N): " USE_EXTERNAL_DB
if [[ "$USE_EXTERNAL_DB" =~ ^[Yy]$ ]]; then
    read -p "  🌐 資料庫主機 (Host, 如 13.214.62.29): " DB_HOST
    read -p "  🔌 連接埠 (Port, 預設 5432): " DB_PORT
    DB_PORT=${DB_PORT:-5432}
    read -p "  👤 使用者帳號 (User, 預設 postgres): " DB_USER
    DB_USER=${DB_USER:-postgres}
    read -p "  🔑 密碼: " DB_PASS
    read -p "  📂 資料庫名稱 (DB Name, 預設 beautybook): " DB_NAME
    DB_NAME=${DB_NAME:-beautybook}

    # 更新 .env 檔案
    sed -i "s/POSTGRES_HOST=.*/POSTGRES_HOST=$DB_HOST/" .env
    sed -i "s/POSTGRES_PORT=.*/POSTGRES_PORT=$DB_PORT/" .env
    sed -i "s/POSTGRES_USER=.*/POSTGRES_USER=$DB_USER/" .env
    sed -i "s/POSTGRES_PASSWORD=.*/POSTGRES_PASSWORD=$DB_PASS/" .env
    sed -i "s/POSTGRES_DB=.*/POSTGRES_DB=$DB_NAME/" .env
    
    DOCKER_SERVICES="web worker beat redis"
    echo "✅ 已將外部資料庫資訊寫入 .env 並設定只啟動必要服務"
else
    DOCKER_SERVICES=""
    echo "ℹ️ 將使用 Docker 內置資料庫"
fi

echo ""
echo "🐳 啟動Docker容器..."
docker compose down >/dev/null 2>&1
if [ -z "$DOCKER_SERVICES" ]; then
    docker compose up -d --build
else
    # 關閉 db 服務，只啟動其餘服務
    docker compose up -d --build --no-deps $DOCKER_SERVICES
fi

echo ""
echo "⏳ 等待服務啟動..."
sleep 15

echo ""
echo "📊 檢查容器狀態..."
if docker compose ps | grep -q "Up"; then
    echo "✅ 所有容器啟動成功"
else
    echo "❌ 容器啟動失敗，請檢查日誌："
    echo "docker compose logs"
    exit 1
fi

echo ""
echo "📦 設置備份功能..."
mkdir -p backups
docker cp backup_manager.py beautybook-web-1:/app/backup_manager.py

echo "✅ 備份功能已設置完成"

echo ""
echo "🎉 安裝完成！"
echo ""
echo "📋 訪問地址："
echo "  🌐 主網站: http://localhost:8000"
echo "  🔧 管理後台: http://localhost:8000/admin/"
echo "  🤖 LINE Bot管理: http://localhost:8000/admin/line/"
echo ""
echo "📚 管理功能："
echo "  📱 LINE Bot配置: http://localhost:8000/admin/line/linebotconfig/"
echo "  📋 主選單配置: http://localhost:8000/admin/line/menuconfig/"
echo "  🎨 Rich Menu: http://localhost:8000/admin/line/richmenu/"
echo "  📝 自動回覆規則: http://localhost:8000/admin/line/autoreplyrule/"
echo "  ⏰ 定時訊息: http://localhost:8000/admin/line/scheduledmessage/"
echo "  📊 訊息模板: http://localhost:8000/admin/line/messagetemplate/"
echo "  🏷️ 用戶標籤: http://localhost:8000/admin/line/lineusertag/"
echo "  📢 訊息活動: http://localhost:8000/admin/line/messagecampaign/"
echo ""
echo "🔑 預設管理員帳號："
echo "  帳號: admin"
echo "  密碼: admin123"
echo ""
echo "💡 重要提醒："
echo "  1. 請立即登入管理後台修改預設密碼"
echo "  2. 配置LINE Bot的Channel ID和Access Token"
echo "  3. 設定Webhook URL到LINE Developers Console"
echo "  4. 自動回覆功能使用免費API，定時訊息使用付費API"
echo ""
echo "📖 詳細說明請參考: README.md"
echo ""