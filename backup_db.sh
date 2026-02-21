#!/bin/bash

echo "🚀 開始資料庫備份..."

# 生成時間戳
timestamp=$(date +%Y%m%d_%H%M%S)

# 創建備份目錄
mkdir -p backups

# 執行備份
echo "📊 備份 PostgreSQL 資料庫..."
docker-compose exec -T db pg_dump -U beautyuser -d beautybook > backups/beautybook_postgresql_${timestamp}.sql

if [ $? -eq 0 ]; then
    echo "✅ 備份完成: backups/beautybook_postgresql_${timestamp}.sql"
    
    # 顯示檔案大小
    file_size=$(du -h backups/beautybook_postgresql_${timestamp}.sql | cut -f1)
    echo "📏 檔案大小: $file_size"
    
    # 壓縮備份檔案
    echo "🗜️ 壓縮備份檔案..."
    gzip backups/beautybook_postgresql_${timestamp}.sql
    
    if [ $? -eq 0 ]; then
        echo "✅ 壓縮完成: backups/beautybook_postgresql_${timestamp}.sql.gz"
        echo "🎉 資料庫備份成功完成！"
    else
        echo "❌ 壓縮失敗！"
    fi
else
    echo "❌ 備份失敗！"
fi
