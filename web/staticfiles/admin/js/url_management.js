/**
 * URL 管理 JavaScript
 * 用於 LineBotConfig 後台的網址管理功能
 */

// 複製到剪貼簿功能
function copyToClipboard(text) {
    if (navigator.clipboard && window.isSecureContext) {
        // 使用現代 Clipboard API
        navigator.clipboard.writeText(text).then(function() {
            showCopyNotification('✅ 網址已複製到剪貼簿');
        }).catch(function(err) {
            console.error('複製失敗:', err);
            fallbackCopyTextToClipboard(text);
        });
    } else {
        // 使用備用方法
        fallbackCopyTextToClipboard(text);
    }
}

// 備用複製方法
function fallbackCopyTextToClipboard(text) {
    const textArea = document.createElement("textarea");
    textArea.value = text;
    
    // 避免捲動到底部
    textArea.style.top = "0";
    textArea.style.left = "0";
    textArea.style.position = "fixed";
    
    document.body.appendChild(textArea);
    textArea.focus();
    textArea.select();
    
    try {
        const successful = document.execCommand('copy');
        if (successful) {
            showCopyNotification('✅ 網址已複製到剪貼簿');
        } else {
            showCopyNotification('❌ 複製失敗，請手動複製', 'error');
        }
    } catch (err) {
        console.error('複製失敗:', err);
        showCopyNotification('❌ 複製失敗，請手動複製', 'error');
    }
    
    document.body.removeChild(textArea);
}

// 顯示複製通知
function showCopyNotification(message, type = 'success') {
    // 移除舊的通知
    const oldNotification = document.getElementById('copy-notification');
    if (oldNotification) {
        oldNotification.remove();
    }
    
    // 創建新通知
    const notification = document.createElement('div');
    notification.id = 'copy-notification';
    notification.style.cssText = `
        position: fixed;
        top: 20px;
        right: 20px;
        z-index: 10000;
        padding: 10px 15px;
        border-radius: 4px;
        color: white;
        font-weight: bold;
        background-color: ${type === 'success' ? '#28a745' : '#dc3545'};
        box-shadow: 0 2px 10px rgba(0,0,0,0.2);
        transition: opacity 0.3s ease;
    `;
    notification.textContent = message;
    
    document.body.appendChild(notification);
    
    // 3秒後自動移除
    setTimeout(() => {
        notification.style.opacity = '0';
        setTimeout(() => {
            if (notification.parentNode) {
                notification.parentNode.removeChild(notification);
            }
        }, 300);
    }, 3000);
}

// 頁面載入時初始化
document.addEventListener('DOMContentLoaded', function() {
    console.log('🔗 URL 管理工具載入');
    
    // 為所有網址連結添加點擊統計
    document.querySelectorAll('a[href*="/line/liff/"]').forEach(link => {
        link.addEventListener('click', function() {
            console.log('🔗 用戶點擊網址:', this.href);
        });
    });
    
    // 添加網址測試功能
    addUrlTestButtons();
});

// 添加網址測試按鈕
function addUrlTestButtons() {
    const urlDisplays = document.querySelectorAll('[class*="url_display"]');
    
    urlDisplays.forEach(display => {
        const links = display.querySelectorAll('a[href*="/line/liff/"]');
        
        links.forEach(link => {
            const testButton = document.createElement('button');
            testButton.type = 'button';
            testButton.className = 'btn btn-sm btn-outline-success mt-1 ms-1';
            testButton.innerHTML = '🧪 測試連結';
            testButton.onclick = () => testUrl(link.href);
            
            // 在複製按鈕後面添加測試按鈕
            const copyButton = link.parentNode.querySelector('button');
            if (copyButton) {
                copyButton.parentNode.insertBefore(testButton, copyButton.nextSibling);
            }
        });
    });
}

// 測試網址功能
async function testUrl(url) {
    console.log('🧪 測試網址:', url);
    
    try {
        const response = await fetch(url, {
            method: 'HEAD',
            headers: {
                'X-Requested-With': 'XMLHttpRequest',
            }
        });
        
        if (response.ok) {
            showCopyNotification('✅ 網址測試成功，可正常訪問');
        } else {
            showCopyNotification(`⚠️ 網址返回 ${response.status}，可能需要檢查`, 'error');
        }
    } catch (error) {
        console.error('測試網址失敗:', error);
        showCopyNotification('❌ 網址測試失敗，請檢查網路連線', 'error');
    }
}

// 快速設定動作網址（用於 Rich Menu 區域）
function setActionUrl(url) {
    // 找到當前頁面中的 action_uri 欄位
    const actionUriField = document.querySelector('input[name$="action_uri"], input[id$="action_uri"]');
    
    if (actionUriField) {
        actionUriField.value = url;
        actionUriField.focus();
        
        // 觸發 change 事件
        actionUriField.dispatchEvent(new Event('change', { bubbles: true }));
        
        showCopyNotification('✅ 網址已設定到動作網址欄位');
        console.log('🔗 設定動作網址:', url);
    } else {
        // 如果找不到欄位，直接複製到剪貼簿
        copyToClipboard(url);
        console.log('⚠️ 找不到動作網址欄位，已複製到剪貼簿');
    }
}

// 全域函數，供 HTML 中的按鈕呼叫
window.copyToClipboard = copyToClipboard;
window.setActionUrl = setActionUrl;
window.testUrl = testUrl;
