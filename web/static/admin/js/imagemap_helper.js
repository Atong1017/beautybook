/**
 * Imagemap 輔助工具
 * 幫助管理員更容易建立和編輯 Imagemap Message
 */

document.addEventListener('DOMContentLoaded', function() {
    // 只在 Imagemap 相關頁面執行
    if (window.location.pathname.includes('imagemaptemplate') || 
        window.location.pathname.includes('autoreplyrule')) {
        console.log('🗺️ Imagemap 輔助工具載入');
        initImagemapHelper();
    }
});

function initImagemapHelper() {
    // 如果是自動回覆規則頁面
    if (window.location.pathname.includes('autoreplyrule')) {
        initAutoReplyImagemapHelper();
    }
    
    // 如果是 Imagemap 範本頁面
    if (window.location.pathname.includes('imagemaptemplate')) {
        initImagemapTemplateHelper();
    }
}

function initAutoReplyImagemapHelper() {
    const replyTypeField = document.getElementById('id_reply_type');
    const replyContentField = document.getElementById('id_reply_content');
    
    if (!replyTypeField || !replyContentField) {
        return;
    }
    
    // 監聽回覆類型變化
    replyTypeField.addEventListener('change', function() {
        if (this.value === 'imagemap') {
            addImagemapReplyHelper();
        } else {
            removeImagemapReplyHelper();
        }
    });
    
    // 如果當前就是 imagemap 類型，立即顯示輔助工具
    if (replyTypeField.value === 'imagemap') {
        addImagemapReplyHelper();
    }
}

function addImagemapReplyHelper() {
    const replyContentField = document.getElementById('id_reply_content');
    const existingHelper = document.getElementById('imagemap-reply-helper');
    
    // 如果已經存在，不重複添加
    if (existingHelper) {
        return;
    }
    
    // 創建輔助工具容器
    const helperDiv = document.createElement('div');
    helperDiv.id = 'imagemap-reply-helper';
    helperDiv.style.cssText = `
        background: #f8f9fa;
        border: 1px solid #dee2e6;
        border-radius: 5px;
        padding: 15px;
        margin-top: 10px;
        font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
    `;
    
    helperDiv.innerHTML = `
        <h4 style="margin-top: 0; color: #495057;">🗺️ Imagemap 設定輔助</h4>
        <p style="color: #6c757d; font-size: 14px;">
            <strong>兩種使用方式：</strong><br>
            1️⃣ <strong>範本 ID</strong>：填入 Imagemap 範本的 ID 號碼（推薦）<br>
            2️⃣ <strong>JSON 格式</strong>：直接填入完整的 Imagemap JSON 資料
        </p>
        
        <div style="display: grid; grid-template-columns: 1fr 1fr; gap: 15px; margin: 15px 0;">
            <div style="background: white; padding: 10px; border-radius: 4px; border: 1px solid #e0e0e0;">
                <h5 style="margin-top: 0; color: #28a745;">✅ 推薦方式：使用範本 ID</h5>
                <p style="font-size: 13px; color: #666;">
                    1. 先到「Imagemap 範本」建立範本<br>
                    2. 設定圖片和互動區域<br>
                    3. 複製範本 ID 填入回覆內容
                </p>
                <button type="button" id="open-imagemap-templates" style="background: #28a745; color: white; border: none; padding: 6px 12px; border-radius: 3px; cursor: pointer; font-size: 12px;">
                    📋 開啟 Imagemap 範本管理
                </button>
            </div>
            
            <div style="background: white; padding: 10px; border-radius: 4px; border: 1px solid #e0e0e0;">
                <h5 style="margin-top: 0; color: #17a2b8;">🔧 進階方式：JSON 格式</h5>
                <p style="font-size: 13px; color: #666;">
                    直接填入完整的 Imagemap JSON<br>
                    適合有程式開發經驗的用戶
                </p>
                <button type="button" id="insert-imagemap-template" style="background: #17a2b8; color: white; border: none; padding: 6px 12px; border-radius: 3px; cursor: pointer; font-size: 12px;">
                    📝 插入 JSON 範本
                </button>
            </div>
        </div>
        
        <div style="margin-top: 15px; padding-top: 15px; border-top: 1px solid #dee2e6;">
            <button type="button" id="validate-imagemap-btn" style="background: #ffc107; color: #212529; border: none; padding: 8px 16px; border-radius: 4px; cursor: pointer;">
                ✅ 驗證設定
            </button>
        </div>
        
        <div id="imagemap-validation-result" style="margin-top: 10px;"></div>
    `;
    
    // 插入到回覆內容欄位後面
    replyContentField.parentNode.appendChild(helperDiv);
    
    // 綁定事件
    bindImagemapReplyEvents();
}

function removeImagemapReplyHelper() {
    const existingHelper = document.getElementById('imagemap-reply-helper');
    if (existingHelper) {
        existingHelper.remove();
    }
}

function bindImagemapReplyEvents() {
    // 開啟 Imagemap 範本管理
    document.getElementById('open-imagemap-templates').addEventListener('click', function() {
        window.open('/admin/line/imagemaptemplate/', '_blank');
    });
    
    // 插入 JSON 範本
    document.getElementById('insert-imagemap-template').addEventListener('click', function() {
        insertImagemapJsonTemplate();
    });
    
    // 驗證設定
    document.getElementById('validate-imagemap-btn').addEventListener('click', function() {
        validateImagemapSetting();
    });
}

function insertImagemapJsonTemplate() {
    const replyContentField = document.getElementById('id_reply_content');
    
    const template = {
        "base_url": "https://your-domain.com/media/imagemap_images/2025/09/your-image",
        "alt_text": "互動式圖片選單",
        "base_size": {
            "height": 1040,
            "width": 1040
        },
        "actions": [
            {
                "type": "uri",
                "uri": "https://example.com/page1",
                "area": {
                    "x": 0,
                    "y": 0,
                    "width": 520,
                    "height": 520
                }
            },
            {
                "type": "message",
                "text": "點擊了右上區域",
                "area": {
                    "x": 520,
                    "y": 0,
                    "width": 520,
                    "height": 520
                }
            },
            {
                "type": "message",
                "text": "點擊了下方區域",
                "area": {
                    "x": 0,
                    "y": 520,
                    "width": 1040,
                    "height": 520
                }
            }
        ]
    };
    
    replyContentField.value = JSON.stringify(template, null, 2);
    showImagemapValidationResult('✅ 已插入 Imagemap JSON 範本，請修改相關參數', 'success');
}

function validateImagemapSetting() {
    const replyContentField = document.getElementById('id_reply_content');
    const content = replyContentField.value.trim();
    
    if (!content) {
        showImagemapValidationResult('❌ 請先填入範本 ID 或 JSON 內容', 'error');
        return;
    }
    
    // 檢查是否為數字 ID
    if (/^\d+$/.test(content)) {
        showImagemapValidationResult('✅ 範本 ID 格式正確：' + content, 'success');
        return;
    }
    
    // 檢查是否為 JSON
    try {
        const data = JSON.parse(content);
        
        // 驗證必要欄位
        if (!data.base_url) {
            showImagemapValidationResult('❌ 缺少必要欄位：base_url', 'error');
            return;
        }
        
        if (!data.alt_text) {
            showImagemapValidationResult('⚠️ 建議添加 alt_text 欄位', 'warning');
            return;
        }
        
        if (!data.base_size || !data.base_size.width || !data.base_size.height) {
            showImagemapValidationResult('❌ 缺少必要欄位：base_size', 'error');
            return;
        }
        
        if (!data.actions || !Array.isArray(data.actions) || data.actions.length === 0) {
            showImagemapValidationResult('❌ 缺少互動區域：actions', 'error');
            return;
        }
        
        showImagemapValidationResult('✅ Imagemap JSON 格式正確', 'success');
        
    } catch (error) {
        showImagemapValidationResult('❌ JSON 語法錯誤: ' + error.message, 'error');
    }
}

function showImagemapValidationResult(message, type) {
    const resultDiv = document.getElementById('imagemap-validation-result');
    
    let className = 'validation-success';
    if (type === 'error') {
        className = 'validation-error';
    } else if (type === 'warning') {
        className = 'validation-warning';
    }
    
    resultDiv.innerHTML = `<div class="${className}">${message}</div>`;
    
    // 3秒後自動清除
    setTimeout(() => {
        resultDiv.innerHTML = '';
    }, 3000);
}

function initImagemapTemplateHelper() {
    // 為 Imagemap 範本頁面添加視覺化輔助工具
    console.log('🗺️ Imagemap 範本頁面輔助工具初始化');
    
    // 這裡可以添加座標輔助工具、圖片預覽等功能
    // 由於複雜度較高，先提供基本功能
    
    const baseHeightField = document.getElementById('id_base_height');
    if (baseHeightField && !baseHeightField.value) {
        baseHeightField.value = 1040; // 預設高度
    }
}
