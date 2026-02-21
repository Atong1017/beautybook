/**
 * LIFF 通用功能 JavaScript
 * 用於所有 LIFF 頁面的用戶狀態管理
 */

// 頁面載入完成後初始化
document.addEventListener('DOMContentLoaded', function() {
    console.log('LIFF 頁面載入完成');
    updateUserStatus();
});

// 監聽 LIFF 用戶身份認證事件
document.addEventListener('liffUserAuthenticated', function(event) {
    console.log('收到 LIFF 用戶身份認證事件');
    console.log('用戶 ID:', event.detail.userId);
    console.log('用戶名稱:', event.detail.displayName);
    updateUserStatus();
});

// 監聽 LIFF 初始化完成事件
document.addEventListener('liffInitComplete', function() {
    console.log('收到 LIFF 初始化完成事件');
    updateUserStatus();
});

// 更新用戶狀態顯示
function updateUserStatus() {
    const lineUserId = localStorage.getItem('line_user_id') || sessionStorage.getItem('line_user_id');
    const userName = localStorage.getItem('line_display_name') || sessionStorage.getItem('line_display_name') || '用戶';
    
    const userStatusDiv = document.getElementById('userStatus');
    const userNameSpan = document.getElementById('userName');
    
    if (userStatusDiv && userNameSpan) {
        if (lineUserId) {
            // 有用戶 ID，顯示已登入狀態
            userNameSpan.textContent = userName;
            userStatusDiv.classList.remove('d-none');
            console.log('用戶已登入:', lineUserId);
        } else {
            // 沒有用戶 ID，隱藏狀態顯示
            userStatusDiv.classList.add('d-none');
            console.log('用戶未登入');
        }
    }
}

// clearAllData 函數已移除

// 獲取用戶 ID（兼容舊代碼）
function getLineUserId() {
    return localStorage.getItem('line_user_id') || sessionStorage.getItem('line_user_id');
}

// 檢查用戶身份（修改後不跳轉）
function checkUserIdentity() {
    console.log('🔍 檢查用戶身份...');
    
    const lineUserId = getLineUserId();
    console.log('🔍 獲取的 line_user_id:', lineUserId);
    
    if (!lineUserId) {
        console.log('⚠️ 沒有找到 line_user_id，等待 LIFF 身份認證...');
        return false;
    } else {
        console.log('✅ 用戶身份驗證通過');
        return true;
    }
}
