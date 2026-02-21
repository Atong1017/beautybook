# BeautyBook 美容預約系統 v4.0 - 安裝指南

## 📋 系統特色

- ✅ **智慧預約系統** - 點擊式多時段選擇，直觀易用
- ✅ **儲值積分系統** - 彈性儲值方案，支援多種付款方式
- ✅ **個人資料管理** - 上2下2佈局，資訊清晰展示
- ✅ **即時房間可用性檢查** - 動態更新可用時段
- ✅ **視覺化選擇回饋** - 即時顯示選擇狀態
- ✅ **通知系統** - Email + LINE Bot雙重通知
- ✅ **LINE Bot自動回覆** - 使用免費API，不消耗配額
- ✅ **Menu Config主選單** - 支援連結按鈕，完全免費
- ✅ **Rich Menu圖形選單** - 美觀的圖形化選單
- ✅ **定時訊息系統** - 使用付費API，支援排程發送
- ✅ **資料庫備份還原** - 自動化備份管理

## 🚀 一鍵安裝

### Windows 用戶

1. 確保已安裝 Docker Desktop
2. 雙擊執行 `install.bat`
3. 等待安裝完成

### Linux/Mac 用戶

1. 確保已安裝 Docker 和 Docker Compose
2. 執行安裝腳本：
   ```bash
   chmod +x install.sh
   ./install.sh
   ```

## 📦 系統需求

- **Docker** 20.10+ 
- **Docker Compose** 2.0+
- **記憶體** 至少 2GB RAM
- **硬碟空間** 至少 5GB 可用空間

## 🔧 安裝後配置

### 1. 登入管理後台

- 網址：http://localhost:8000/admin/
- 預設帳號：`admin`
- 預設密碼：`admin123`

**⚠️ 重要：請立即修改預設密碼！**

### 2. 配置LINE Bot

#### 2.1 在LINE Developers Console創建Bot

1. 前往 [LINE Developers Console](https://developers.line.biz/console/)
2. 創建新的Provider和Channel
3. 選擇 "Messaging API"
4. 記錄以下資訊：
   - Channel ID
   - Channel Secret
   - Access Token

#### 2.2 在系統中配置Bot

1. 前往：http://localhost:8000/admin/line/linebotconfig/
2. 點擊 "新增 LINE Bot配置"
3. 填入以下資訊：
   - 公司：選擇或創建公司
   - Bot名稱：自訂名稱
   - Channel ID：從LINE Developers Console獲取
   - Channel Secret：從LINE Developers Console獲取
   - Access Token：從LINE Developers Console獲取
   - 是否啟用：✓

#### 2.3 設定Webhook URL

1. 在LINE Developers Console的Messaging API設定中
2. 設定Webhook URL：`https://your-domain.com/line-bot/公司代碼/webhook/`
3. 啟用Webhook
4. 驗證Webhook URL

### 3. 配置主選單（Menu Config）

1. 前往：http://localhost:8000/admin/line/menuconfig/
2. 點擊 "新增主選單配置"
3. 設定主選單標題和按鈕項目

#### 按鈕格式範例

**文字訊息按鈕：**
```json
{
    "label": "💆 立即預約",
    "text": "預約",
    "action_type": "message"
}
```

**連結按鈕：**
```json
{
    "label": "🌐 官方網站",
    "uri": "https://your-website.com",
    "action_type": "uri"
}
```

**電話連結：**
```json
{
    "label": "📞 聯絡客服",
    "uri": "tel:02-1234-5678",
    "action_type": "uri"
}
```

### 4. 配置Rich Menu

1. 前往：http://localhost:8000/admin/line/richmenu/
2. 上傳Rich Menu圖片
3. 設定點擊區域和對應動作
4. 同步到LINE平台

### 5. 設定自動回覆規則

1. 前往：http://localhost:8000/admin/line/autoreplyrule/
2. 創建關鍵字回覆規則
3. 設定預設回覆內容

## 📱 功能說明

### LINE Bot功能

#### 免費功能（不消耗配額）
- ✅ **自動回覆** - 用戶發送關鍵字，Bot自動回覆
- ✅ **Menu Config Quick Reply** - 主選單按鈕，支援連結
- ✅ **Rich Menu** - 圖形化選單
- ✅ **預設回覆** - 無匹配時的fallback回覆

#### 付費功能（消耗配額）
- ⚠️ **定時訊息** - 排程發送訊息
- ⚠️ **廣播訊息** - 群發訊息
- ⚠️ **歡迎訊息** - 新用戶加入時自動發送
- ⚠️ **預約提醒** - 自動發送預約提醒

### 管理功能

- **📱 LINE Bot配置** - 管理Bot基本設定
- **📋 主選單配置** - 設定Quick Reply按鈕
- **🎨 Rich Menu** - 管理圖形選單
- **📝 自動回覆規則** - 設定關鍵字回覆
- **⏰ 定時訊息** - 管理排程訊息
- **📊 訊息模板** - 創建訊息模板
- **🏷️ 用戶標籤** - 管理用戶分類標籤
- **📢 訊息活動** - 管理訊息推廣活動

## 🔧 常用操作

### 啟動系統
```bash
# Linux/Mac
./install.sh

# Windows
install.bat
```

### 停止系統
```bash
# Linux/Mac
./stop.sh

# Windows
stop.bat
```

### 備份資料庫
```bash
python backup_manager.py

./backup_db.bat
```

### 備份資料庫
``` powershell
docker exec -it beautybook-web-1 python backup_manager.py
```

### 查看日誌
```bash
docker-compose logs -f
```

## 🆘 故障排除

### 容器啟動失敗
```bash
# 檢查日誌
docker-compose logs

# 重新構建
docker-compose up -d --build
```

### LINE Bot無法回應
1. 檢查Access Token是否正確
2. 確認Webhook URL設定正確
3. 檢查LINE Bot是否已啟用
4. 確認配額是否充足（付費功能）

### 無法訪問網站
1. 確認Docker容器正在運行
2. 檢查防火牆設定
3. 確認端口8000未被佔用

## 📞 技術支援

如遇到問題，請：
1. 檢查系統日誌
2. 確認配置是否正確
3. 參考README.md文檔
4. 聯繫技術支援

---

**🎉 安裝完成後，您就可以開始使用BeautyBook美容預約系統了！**