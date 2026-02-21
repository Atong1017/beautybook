/**
 * LINE Bot 配置管理 JavaScript
 * 動態生成網址預覽
 */

document.addEventListener('DOMContentLoaded', function() {
    console.log('🤖 LINE Bot 配置管理工具載入');
    
    // 監聽公司選擇變化
    const companyField = document.getElementById('id_company');
    if (companyField) {
        companyField.addEventListener('change', function() {
            console.log('🔄 公司已選擇，立即生成 Webhook URL');
            updateWebhookUrlPreview(); // 立即更新 webhook URL 預覽
        });
        
        // 頁面載入時不自動檢查，等待用戶操作
        console.log('🔄 頁面載入完成，等待用戶選擇公司');
    }
    
    // 監聽 LIFF App ID 變化
    const liffAppIdField = document.getElementById('id_liff_app_id');
    if (liffAppIdField) {
        liffAppIdField.addEventListener('input', function() {
            console.log('🔄 LIFF App ID 變化:', this.value);
            if (window.updateLiffUrls) {
                window.updateLiffUrls(this.value.trim());
            }
        });
        
        liffAppIdField.addEventListener('change', function() {
            console.log('🔄 LIFF App ID 變更:', this.value);
            if (window.updateLiffUrls) {
                window.updateLiffUrls(this.value.trim());
            }
        });
    }
    
    // 注意：網域設定已移至系統配置，此處不再處理 domain 欄位
});

// 立即更新 Webhook URL 預覽（不需要儲存）
async function updateWebhookUrlPreview() {
    const companyField = document.getElementById('id_company');
    const webhookUrlField = document.getElementById('id_webhook_url');
    
    if (companyField && webhookUrlField) {
        const companyId = companyField.value;
        
        if (companyId) {
            try {
                // 獲取系統配置的 Base URL
                const response = await fetch('/admin/get-base-url/');
                const data = await response.json();
                
                if (data.base_url) {
                    // 獲取公司代碼
                    const companyOption = companyField.options[companyField.selectedIndex];
                    const companyCode = companyOption.getAttribute('data-code') || 
                                       generateCompanyCode(companyOption.text);
                    
                    // 生成 Webhook URL
                    const webhookUrl = `${data.base_url.replace(/\/$/, '')}/line-bot/${companyCode}/webhook/`;
                    webhookUrlField.value = webhookUrl;
                    
                    // 顯示預覽
                    showWebhookUrlPreview(webhookUrl);
                    
                    console.log('✅ Webhook URL 預覽已生成:', webhookUrl);
                } else {
                    showWebhookUrlError('無法獲取系統配置的 Base URL');
                }
            } catch (error) {
                console.error('獲取 Base URL 失敗:', error);
                showWebhookUrlError('獲取 Base URL 時發生錯誤');
            }
        } else {
            // 清除預覽
            clearWebhookUrlPreview();
        }
    }
}

// 顯示 Webhook URL 預覽
function showWebhookUrlPreview(webhookUrl) {
    const webhookUrlField = document.getElementById('id_webhook_url');
    if (webhookUrlField) {
        // 創建或更新預覽區域
        let previewDiv = document.getElementById('webhook_url_preview');
        if (!previewDiv) {
            previewDiv = document.createElement('div');
            previewDiv.id = 'webhook_url_preview';
            previewDiv.className = 'webhook-url-preview mt-2';
            webhookUrlField.parentNode.appendChild(previewDiv);
        }
        
        previewDiv.innerHTML = `
            <div class="alert alert-success">
                <i class="fas fa-check-circle"></i> 
                <strong>Webhook URL 預覽：</strong><br>
                <a href="${webhookUrl}" target="_blank" style="color: #007cba; word-break: break-all;">${webhookUrl}</a><br>
                <button type="button" class="btn btn-sm btn-outline-primary mt-1" onclick="copyToClipboard('${webhookUrl}')">📋 複製網址</button>
                <button type="button" class="btn btn-sm btn-outline-success mt-1 ms-1" onclick="testUrl('${webhookUrl}')">🧪 測試</button>
            </div>
        `;
    }
}

// 顯示 Webhook URL 錯誤
function showWebhookUrlError(message = '生成 Webhook URL 時發生錯誤') {
    const webhookUrlField = document.getElementById('id_webhook_url');
    if (webhookUrlField) {
        let previewDiv = document.getElementById('webhook_url_preview');
        if (!previewDiv) {
            previewDiv = document.createElement('div');
            previewDiv.id = 'webhook_url_preview';
            previewDiv.className = 'webhook-url-preview mt-2';
            webhookUrlField.parentNode.appendChild(previewDiv);
        }
        
        previewDiv.innerHTML = `
            <div class="alert alert-warning">
                <i class="fas fa-exclamation-triangle"></i> 
                <strong>注意：</strong> ${message}
            </div>
        `;
    }
}

// 清除 Webhook URL 預覽
function clearWebhookUrlPreview() {
    const previewDiv = document.getElementById('webhook_url_preview');
    if (previewDiv) {
        previewDiv.remove();
    }
}

// 更新 Webhook URL 和所有相關網址（儲存時使用）
function updateWebhookUrl() {
    const companyField = document.getElementById('id_company');
    const webhookUrlField = document.getElementById('id_webhook_url');
    const liffAppIdField = document.getElementById('id_liff_app_id');
    
    if (companyField && webhookUrlField) {
        const companyId = companyField.value;
        const liffAppId = liffAppIdField ? liffAppIdField.value.trim() : '';
        
        if (companyId) {
            // Webhook URL 現在會根據系統配置自動生成，這裡只需要觸發保存
            console.log('✅ Webhook URL 將根據系統配置自動生成');
            
            // 如果有 LIFF App ID，即時更新所有 LIFF 網址
            if (liffAppId) {
                if (window.updateLiffUrls) {
                    window.updateLiffUrls(liffAppId);
                }
            } else {
                // 沒有 LIFF App ID，顯示等待訊息
                if (window.showWaitingMessage) {
                    window.showWaitingMessage();
                }
            }
        }
    }
}

// 更新 LIFF 網址
function updateLiffUrls(liffAppId) {
    if (!liffAppId) {
        showWaitingMessage();
        return;
    }
    
    const urls = {
        booking: `https://liff.line.me/${liffAppId}?page=booking`,
        appointments: `https://liff.line.me/${liffAppId}?page=appointments`,
        profile: `https://liff.line.me/${liffAppId}?page=profile`
    };
    
    // 更新顯示
    updateUrlDisplay('booking_url_display', generateLiffUrlHtml('🔗 預約網址 (LIFF)', urls.booking));
    updateUrlDisplay('member_url_display', generateLiffUrlHtml('👤 會員中心 (LIFF)', urls.appointments));
    updateUrlDisplay('profile_url_display', generateLiffUrlHtml('📝 個人資料 (LIFF)', urls.profile));
    
    console.log('✅ LIFF 網址已更新:', urls);
}

// 顯示等待訊息
function showWaitingMessage() {
    const waitingHtml = `
        <div class="alert alert-info">
            <i class="fas fa-info-circle"></i> 
            請輸入 LIFF App ID 以生成網址，或留空使用備用網址
        </div>
    `;
    updateUrlDisplay('booking_url_display', waitingHtml);
    updateUrlDisplay('member_url_display', waitingHtml);
    updateUrlDisplay('profile_url_display', waitingHtml);
}

// 檢查並更新網址
function checkAndUpdateUrls() {
    const companyField = document.getElementById('id_company');
    const companyId = companyField.value;
    
    if (!companyId) {
        showWaitingMessage();
        return;
    }
    
    // 檢查 LIFF App ID
    const liffAppIdField = document.getElementById('id_liff_app_id');
    const liffAppId = liffAppIdField ? liffAppIdField.value.trim() : '';
    
    if (liffAppId) {
        // 有 LIFF App ID，使用 LIFF 網址
        console.log('✅ 有 LIFF App ID，使用 LIFF 網址:', liffAppId);
        generateLiffUrls(liffAppId);
    } else {
        // 沒有 LIFF App ID，顯示等待訊息
        console.log('⚠️ 沒有 LIFF App ID，顯示等待訊息');
        showWaitingMessage();
    }
}

// 生成 LIFF 網址
function generateLiffUrls(liffAppId) {
    const urls = {
        booking: `https://liff.line.me/${liffAppId}?page=booking`,
        appointments: `https://liff.line.me/${liffAppId}?page=appointments`,
        profile: `https://liff.line.me/${liffAppId}?page=profile`
    };
    
    // 更新顯示
    updateUrlDisplay('booking_url_display', generateLiffUrlHtml('🔗 預約網址 (LIFF)', urls.booking));
    updateUrlDisplay('member_url_display', generateLiffUrlHtml('👤 會員中心 (LIFF)', urls.appointments));
    updateUrlDisplay('profile_url_display', generateLiffUrlHtml('📝 個人資料 (LIFF)', urls.profile));
    
    console.log('✅ LIFF 網址已更新:', urls);
}

// 更新網址預覽（ngrok 網址）
async function updateUrlPreviews() {
    const companyField = document.getElementById('id_company');
    const companyId = companyField.value;
    
    if (!companyId) {
        // 如果沒有選擇公司，顯示提示
        const hintHtml = '<div class="alert alert-info"><i class="fas fa-info-circle"></i> 請先選擇公司，網址將會自動生成</div>';
        updateUrlDisplay('booking_url_display', hintHtml);
        updateUrlDisplay('member_url_display', hintHtml);
        updateUrlDisplay('profile_url_display', hintHtml);
        return;
    }
    
    console.log('🔄 生成 ngrok 網址，公司 ID:', companyId);
    
    try {
        // 使用新的 API 獲取公司資料
        const response = await fetch(`/admin/get-company-info/?company_id=${companyId}`, {
            headers: {
                'X-Requested-With': 'XMLHttpRequest',
            }
        });
        
        if (response.ok) {
            const data = await response.json();
            if (data.success && data.code) {
                console.log('✅ 從 API 獲取公司代碼:', data.code);
                generateNgrokUrlPreviews(data.code, data.name);
            } else {
                throw new Error('API 返回的資料不完整');
            }
        } else {
            throw new Error(`HTTP ${response.status}`);
        }
    } catch (error) {
        console.warn('從 API 獲取公司資料失敗:', error);
        
        // 備用方案：使用公司名稱生成代碼
        const companyText = companyField.options[companyField.selectedIndex].text;
        const companyCode = generateCompanyCode(companyText);
        console.log('⚠️ 使用備用方案生成公司代碼:', companyCode);
        generateNgrokUrlPreviews(companyCode, companyText);
    }
}

// 生成公司代碼（備用方法）
function generateCompanyCode(companyName) {
    // 如果公司名稱包含「美麗佳人」，使用已知的代碼
    if (companyName.includes('美麗佳人') || companyName.includes('美容集團')) {
        return 'anyunspa';
    }
    
    // 一般情況下的代碼生成
    let code = companyName
        .replace(/集團|公司|有限公司|股份有限公司/g, '') // 移除公司類型詞
        .replace(/\s+/g, '-') // 空格轉短橫線
        .toLowerCase()
        .replace(/[^a-z0-9\u4e00-\u9fa5-]/g, '') // 只保留字母、數字、中文、短橫線
        .substring(0, 15); // 限制長度
    
    // 如果是中文，轉換為拼音或使用預設格式
    if (/[\u4e00-\u9fa5]/.test(code)) {
        code = 'company-' + Date.now().toString().slice(-6); // 使用時間戳作為後綴
    }
    
    return code || 'default-company';
}

// 生成 ngrok 網址預覽
function generateNgrokUrlPreviews(companyCode, companyName) {
    // 獲取 BASE_URL
    fetch('/admin/get-base-url/')
        .then(response => response.json())
        .then(data => {
            const baseUrl = data.base_url;
            
            // 生成各種網址
            const urls = {
                booking: `${baseUrl}/liff/${companyCode}/booking/`,
                appointments: `${baseUrl}/liff/${companyCode}/appointments/`,
                profile: `${baseUrl}/liff/${companyCode}/profile/`
            };
            
            // 更新顯示
            updateUrlDisplay('booking_url_display', generateNgrokUrlHtml('🔗 預約網址 (備用)', urls.booking));
            updateUrlDisplay('member_url_display', generateNgrokUrlHtml('👤 會員中心 (備用)', urls.appointments));
            updateUrlDisplay('profile_url_display', generateNgrokUrlHtml('📝 個人資料 (備用)', urls.profile));
            
            console.log('✅ ngrok 網址預覽已更新:', urls);
        })
        .catch(error => {
            console.error('獲取 BASE_URL 失敗:', error);
        });
}

// 生成網址預覽（保持向後相容）
function generateUrlPreviews(companyCode, companyName) {
    return generateNgrokUrlPreviews(companyCode, companyName);
}

// 生成 LIFF 網址 HTML
function generateLiffUrlHtml(title, url) {
    return `
        <div style="margin-bottom: 10px;">
            <strong>${title}:</strong><br>
            <a href="${url}" target="_blank" style="color: #007cba; word-break: break-all;">${url}</a><br>
            <button type="button" class="btn btn-sm btn-outline-primary mt-1" onclick="copyToClipboard('${url}')">📋 複製網址</button>
            <button type="button" class="btn btn-sm btn-outline-success mt-1 ms-1" onclick="testUrl('${url}')">🧪 測試</button>
            <div class="alert alert-success mt-2">
                <i class="fas fa-check-circle"></i> 使用 LIFF 網址，適合在 LINE 環境中使用
            </div>
        </div>
    `;
}

// 生成 ngrok 網址 HTML
function generateNgrokUrlHtml(title, url) {
    return `
        <div style="margin-bottom: 10px;">
            <strong>${title}:</strong><br>
            <a href="${url}" target="_blank" style="color: #007cba; word-break: break-all;">${url}</a><br>
            <button type="button" class="btn btn-sm btn-outline-primary mt-1" onclick="copyToClipboard('${url}')">📋 複製網址</button>
            <button type="button" class="btn btn-sm btn-outline-success mt-1 ms-1" onclick="testUrl('${url}')">🧪 測試</button>
            <div class="alert alert-warning mt-2">
                <i class="fas fa-exclamation-triangle"></i> 建議設定 LIFF App ID 以使用正式的 LIFF 網址
            </div>
        </div>
    `;
}

// 生成網址 HTML（保持向後相容）
function generateUrlHtml(title, url) {
    return generateNgrokUrlHtml(title, url);
}

// 更新網址顯示區域
function updateUrlDisplay(fieldName, html) {
    console.log(`🔄 更新顯示區域: ${fieldName}`);
    
    // 尋找對應的顯示區域
    const selectors = [
        `[class*="${fieldName}"]`,
        `.field-${fieldName} .readonly`,
        `.field-${fieldName}`,
        `#${fieldName}`,
        `[id*="${fieldName}"]`
    ];
    
    let found = false;
    selectors.forEach(selector => {
        const displays = document.querySelectorAll(selector);
        if (displays.length > 0) {
            console.log(`✅ 找到顯示區域: ${selector} (${displays.length} 個)`);
            displays.forEach(display => {
                display.innerHTML = html;
                found = true;
            });
        }
    });
    
    if (!found) {
        console.warn(`⚠️ 找不到顯示區域: ${fieldName}`);
        
        // 嘗試創建顯示區域
        const companyFieldContainer = document.querySelector('.field-company, .form-row');
        if (companyFieldContainer) {
            const previewDiv = document.createElement('div');
            previewDiv.className = `url-preview ${fieldName}`;
            previewDiv.innerHTML = html;
            companyFieldContainer.appendChild(previewDiv);
            console.log(`✅ 創建新的顯示區域: ${fieldName}`);
        }
    }
}

// 添加動態網址生成提示
function addUrlGenerationHint() {
    const companyField = document.getElementById('id_company');
    if (companyField && !companyField.value) {
        const hint = document.createElement('div');
        hint.className = 'alert alert-info mt-2';
        hint.innerHTML = `
            <i class="fas fa-lightbulb"></i> 
            <strong>提示：</strong>選擇公司後，系統會自動生成預約網址、會員中心網址等連結，
            您可以將這些網址用於 Rich Menu 或自動回覆中。
        `;
        
        const companyFieldContainer = companyField.closest('.form-row, .field-company');
        if (companyFieldContainer) {
            companyFieldContainer.appendChild(hint);
        }
    }
}

// 頁面載入時添加提示
document.addEventListener('DOMContentLoaded', function() {
    setTimeout(addUrlGenerationHint, 500);
});
