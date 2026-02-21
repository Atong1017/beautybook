# 客製化模板說明 (Custom Templates)

本目錄用於存放各個集團的客製化 LIFF 頁面。系統會優先在此目錄中尋找對應的 HTML，若找不到則回退至系統預設頁面。

## 目錄結構
`/templates/custom/{集團代碼}/{模板名稱}.html`

## 對應關係
*   **LIFF 主頁**: `app.html`
*   **預約服務**: `booking.html`
*   **我的預約**: `appointments.html`
*   **個人資料**: `profile.html`
*   **登入頁面**: `login.html`
*   **身份識別**: `auth_required.html`

## 使用範例
如果您希望為 `spa` 集團客製化預約頁面：
1. 在此目錄下建立 `spa` 資料夾。
2. 將您的客製化 HTML 命名為 `booking.html` 並放入。
3. 系統即會自動改讀該檔案，無需重啟伺服器。
