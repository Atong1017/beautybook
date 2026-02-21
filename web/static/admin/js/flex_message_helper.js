/**
 * Flex Message 輔助工具
 * 幫助管理員更容易建立和編輯 Flex Message
 */

document.addEventListener('DOMContentLoaded', function() {
    // 只在自動回覆規則頁面執行
    if (!window.location.pathname.includes('autoreplyrule')) {
        return;
    }
    
    console.log('🚀 Flex Message 輔助工具載入');
    
    initFlexMessageHelper();
});

function initFlexMessageHelper() {
    const replyTypeField = document.getElementById('id_reply_type');
    const replyContentField = document.getElementById('id_reply_content');
    
    if (!replyTypeField || !replyContentField) {
        console.log('❌ 找不到必要的欄位');
        return;
    }
    
    // 監聽回覆類型變化
    replyTypeField.addEventListener('change', function() {
        if (this.value === 'flex') {
            addFlexMessageHelper();
        } else {
            removeFlexMessageHelper();
        }
    });
    
    // 如果當前就是 flex 類型，立即顯示輔助工具
    if (replyTypeField.value === 'flex') {
        addFlexMessageHelper();
    }
}

function addFlexMessageHelper() {
    const replyContentField = document.getElementById('id_reply_content');
    const existingHelper = document.getElementById('flex-message-helper');
    
    // 如果已經存在，不重複添加
    if (existingHelper) {
        return;
    }
    
    // 創建輔助工具容器
    const helperDiv = document.createElement('div');
    helperDiv.id = 'flex-message-helper';
    helperDiv.style.cssText = `
        background: #f8f9fa;
        border: 1px solid #dee2e6;
        border-radius: 5px;
        padding: 15px;
        margin-top: 10px;
        font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
    `;
    
    helperDiv.innerHTML = `
        <h4 style="margin-top: 0; color: #495057;">📋 Flex Message 快速範本</h4>
        <p style="color: #6c757d; font-size: 14px;">點擊範本快速插入，或使用 
            <a href="https://developers.line.biz/flex-simulator/" target="_blank" style="color: #007bff;">
                LINE Flex Message Simulator ↗
            </a> 設計複雜版面
        </p>
        
        <div style="display: grid; grid-template-columns: repeat(auto-fit, minmax(200px, 1fr)); gap: 10px; margin: 15px 0;">
            <button type="button" class="flex-template-btn" data-template="simple-card">
                📄 簡單卡片
            </button>
            <button type="button" class="flex-template-btn" data-template="service-card">
                💄 服務介紹卡
            </button>
            <button type="button" class="flex-template-btn" data-template="booking-card">
                🎯 預約卡片
            </button>
            <button type="button" class="flex-template-btn" data-template="promotion-card">
                🎉 促銷活動卡
            </button>
            <button type="button" class="flex-template-btn" data-template="contact-card">
                📞 聯絡資訊卡
            </button>
            <button type="button" class="flex-template-btn" data-template="hours-card">
                🕐 營業時間卡
            </button>
        </div>
        
        <div style="margin-top: 15px; padding-top: 15px; border-top: 1px solid #dee2e6;">
            <button type="button" id="format-json-btn" style="background: #28a745; color: white; border: none; padding: 8px 16px; border-radius: 4px; cursor: pointer;">
                ✨ 格式化 JSON
            </button>
            <button type="button" id="validate-json-btn" style="background: #17a2b8; color: white; border: none; padding: 8px 16px; border-radius: 4px; cursor: pointer; margin-left: 10px;">
                ✅ 驗證 JSON
            </button>
        </div>
        
        <div id="json-validation-result" style="margin-top: 10px;"></div>
    `;
    
    // 插入到回覆內容欄位後面
    replyContentField.parentNode.appendChild(helperDiv);
    
    // 添加樣式
    addFlexHelperStyles();
    
    // 綁定事件
    bindFlexHelperEvents();
}

function removeFlexMessageHelper() {
    const existingHelper = document.getElementById('flex-message-helper');
    if (existingHelper) {
        existingHelper.remove();
    }
}

function addFlexHelperStyles() {
    if (document.getElementById('flex-helper-styles')) {
        return;
    }
    
    const style = document.createElement('style');
    style.id = 'flex-helper-styles';
    style.textContent = `
        .flex-template-btn {
            background: #007bff;
            color: white;
            border: none;
            padding: 10px 15px;
            border-radius: 4px;
            cursor: pointer;
            font-size: 14px;
            transition: background-color 0.2s;
        }
        .flex-template-btn:hover {
            background: #0056b3;
        }
        .validation-success {
            color: #28a745;
            background: #d4edda;
            border: 1px solid #c3e6cb;
            padding: 8px 12px;
            border-radius: 4px;
        }
        .validation-error {
            color: #721c24;
            background: #f8d7da;
            border: 1px solid #f5c6cb;
            padding: 8px 12px;
            border-radius: 4px;
        }
    `;
    document.head.appendChild(style);
}

function bindFlexHelperEvents() {
    // 範本按鈕事件
    document.querySelectorAll('.flex-template-btn').forEach(btn => {
        btn.addEventListener('click', function() {
            const template = this.getAttribute('data-template');
            insertFlexTemplate(template);
        });
    });
    
    // 格式化 JSON 按鈕
    document.getElementById('format-json-btn').addEventListener('click', formatJSON);
    
    // 驗證 JSON 按鈕
    document.getElementById('validate-json-btn').addEventListener('click', validateJSON);
}

function insertFlexTemplate(templateName) {
    const replyContentField = document.getElementById('id_reply_content');
    const templates = getFlexTemplates();
    
    if (templates[templateName]) {
        replyContentField.value = JSON.stringify(templates[templateName], null, 2);
        console.log('✅ 已插入範本:', templateName);
        
        // 自動驗證
        setTimeout(validateJSON, 100);
    }
}

function getFlexTemplates() {
    return {
        'simple-card': {
            "alt_text": "簡單卡片",
            "contents": {
                "type": "bubble",
                "body": {
                    "type": "box",
                    "layout": "vertical",
                    "contents": [
                        {
                            "type": "text",
                            "text": "📋 標題",
                            "weight": "bold",
                            "size": "xl"
                        },
                        {
                            "type": "text",
                            "text": "這裡是內容描述",
                            "size": "sm",
                            "color": "#666666"
                        }
                    ]
                }
            }
        },
        
        'service-card': {
            "alt_text": "美容服務介紹",
            "contents": {
                "type": "bubble",
                "hero": {
                    "type": "image",
                    "url": "https://via.placeholder.com/800x400/FFB6C1/000000?text=Beauty+Service",
                    "size": "full",
                    "aspectRatio": "20:13",
                    "aspectMode": "cover"
                },
                "body": {
                    "type": "box",
                    "layout": "vertical",
                    "contents": [
                        {
                            "type": "text",
                            "text": "💄 專業美容服務",
                            "weight": "bold",
                            "size": "xl"
                        },
                        {
                            "type": "text",
                            "text": "提供最專業的美容護理服務",
                            "size": "sm",
                            "color": "#666666",
                            "wrap": true
                        },
                        {
                            "type": "box",
                            "layout": "vertical",
                            "margin": "lg",
                            "spacing": "sm",
                            "contents": [
                                {
                                    "type": "box",
                                    "layout": "baseline",
                                    "spacing": "sm",
                                    "contents": [
                                        {
                                            "type": "text",
                                            "text": "時間",
                                            "color": "#aaaaaa",
                                            "size": "sm",
                                            "flex": 1
                                        },
                                        {
                                            "type": "text",
                                            "text": "60-90 分鐘",
                                            "wrap": true,
                                            "color": "#666666",
                                            "size": "sm",
                                            "flex": 5
                                        }
                                    ]
                                },
                                {
                                    "type": "box",
                                    "layout": "baseline",
                                    "spacing": "sm",
                                    "contents": [
                                        {
                                            "type": "text",
                                            "text": "價格",
                                            "color": "#aaaaaa",
                                            "size": "sm",
                                            "flex": 1
                                        },
                                        {
                                            "type": "text",
                                            "text": "NT$ 1,500 起",
                                            "wrap": true,
                                            "color": "#666666",
                                            "size": "sm",
                                            "flex": 5
                                        }
                                    ]
                                }
                            ]
                        }
                    ]
                },
                "footer": {
                    "type": "box",
                    "layout": "vertical",
                    "spacing": "sm",
                    "contents": [
                        {
                            "type": "button",
                            "style": "primary",
                            "height": "sm",
                            "action": {
                                "type": "message",
                                "label": "立即預約",
                                "text": "我要預約美容服務"
                            }
                        }
                    ]
                }
            }
        },
        
        'booking-card': {
            "alt_text": "預約服務",
            "contents": {
                "type": "bubble",
                "body": {
                    "type": "box",
                    "layout": "vertical",
                    "contents": [
                        {
                            "type": "text",
                            "text": "🎯 立即預約",
                            "weight": "bold",
                            "size": "xl",
                            "color": "#1DB446"
                        },
                        {
                            "type": "text",
                            "text": "選擇您需要的服務",
                            "size": "sm",
                            "color": "#666666",
                            "margin": "md"
                        }
                    ]
                },
                "footer": {
                    "type": "box",
                    "layout": "vertical",
                    "contents": [
                        {
                            "type": "button",
                            "action": {
                                "type": "message",
                                "label": "💄 美容護理",
                                "text": "預約美容護理"
                            }
                        },
                        {
                            "type": "button",
                            "action": {
                                "type": "message",
                                "label": "💆 按摩舒壓",
                                "text": "預約按摩服務"
                            }
                        },
                        {
                            "type": "button",
                            "action": {
                                "type": "message",
                                "label": "💅 美甲服務",
                                "text": "預約美甲服務"
                            }
                        }
                    ]
                }
            }
        },
        
        'promotion-card': {
            "alt_text": "特別優惠",
            "contents": {
                "type": "bubble",
                "hero": {
                    "type": "image",
                    "url": "https://via.placeholder.com/800x400/FF1493/FFFFFF?text=Special+Offer+50%25+OFF",
                    "size": "full",
                    "aspectRatio": "20:13",
                    "aspectMode": "cover"
                },
                "body": {
                    "type": "box",
                    "layout": "vertical",
                    "contents": [
                        {
                            "type": "text",
                            "text": "🎉 限時特惠",
                            "weight": "bold",
                            "size": "xl",
                            "color": "#FF1493"
                        },
                        {
                            "type": "text",
                            "text": "全館服務 5 折優惠",
                            "size": "lg",
                            "color": "#FF6347",
                            "weight": "bold"
                        },
                        {
                            "type": "text",
                            "text": "活動期間：即日起至月底",
                            "size": "sm",
                            "color": "#666666",
                            "margin": "md"
                        }
                    ]
                },
                "footer": {
                    "type": "box",
                    "layout": "vertical",
                    "contents": [
                        {
                            "type": "button",
                            "style": "primary",
                            "action": {
                                "type": "message",
                                "label": "🎯 立即預約享優惠",
                                "text": "我要預約特惠服務"
                            }
                        }
                    ]
                }
            }
        },
        
        'contact-card': {
            "alt_text": "聯絡資訊",
            "contents": {
                "type": "bubble",
                "body": {
                    "type": "box",
                    "layout": "vertical",
                    "contents": [
                        {
                            "type": "text",
                            "text": "📞 聯絡我們",
                            "weight": "bold",
                            "size": "xl"
                        },
                        {
                            "type": "box",
                            "layout": "vertical",
                            "margin": "lg",
                            "spacing": "sm",
                            "contents": [
                                {
                                    "type": "box",
                                    "layout": "baseline",
                                    "spacing": "sm",
                                    "contents": [
                                        {
                                            "type": "text",
                                            "text": "📱",
                                            "color": "#aaaaaa",
                                            "size": "sm",
                                            "flex": 1
                                        },
                                        {
                                            "type": "text",
                                            "text": "02-2345-6789",
                                            "wrap": true,
                                            "color": "#666666",
                                            "size": "sm",
                                            "flex": 5
                                        }
                                    ]
                                },
                                {
                                    "type": "box",
                                    "layout": "baseline",
                                    "spacing": "sm",
                                    "contents": [
                                        {
                                            "type": "text",
                                            "text": "📧",
                                            "color": "#aaaaaa",
                                            "size": "sm",
                                            "flex": 1
                                        },
                                        {
                                            "type": "text",
                                            "text": "info@beauty-salon.com",
                                            "wrap": true,
                                            "color": "#666666",
                                            "size": "sm",
                                            "flex": 5
                                        }
                                    ]
                                },
                                {
                                    "type": "box",
                                    "layout": "baseline",
                                    "spacing": "sm",
                                    "contents": [
                                        {
                                            "type": "text",
                                            "text": "📍",
                                            "color": "#aaaaaa",
                                            "size": "sm",
                                            "flex": 1
                                        },
                                        {
                                            "type": "text",
                                            "text": "台北市信義區信義路五段7號",
                                            "wrap": true,
                                            "color": "#666666",
                                            "size": "sm",
                                            "flex": 5
                                        }
                                    ]
                                }
                            ]
                        }
                    ]
                }
            }
        },
        
        'hours-card': {
            "alt_text": "營業時間",
            "contents": {
                "type": "bubble",
                "body": {
                    "type": "box",
                    "layout": "vertical",
                    "contents": [
                        {
                            "type": "text",
                            "text": "🕐 營業時間",
                            "weight": "bold",
                            "size": "xl"
                        },
                        {
                            "type": "box",
                            "layout": "vertical",
                            "margin": "lg",
                            "spacing": "sm",
                            "contents": [
                                {
                                    "type": "box",
                                    "layout": "baseline",
                                    "spacing": "sm",
                                    "contents": [
                                        {
                                            "type": "text",
                                            "text": "週一至週五",
                                            "color": "#aaaaaa",
                                            "size": "sm",
                                            "flex": 3
                                        },
                                        {
                                            "type": "text",
                                            "text": "09:00 - 21:00",
                                            "wrap": true,
                                            "color": "#666666",
                                            "size": "sm",
                                            "flex": 4
                                        }
                                    ]
                                },
                                {
                                    "type": "box",
                                    "layout": "baseline",
                                    "spacing": "sm",
                                    "contents": [
                                        {
                                            "type": "text",
                                            "text": "週六日",
                                            "color": "#aaaaaa",
                                            "size": "sm",
                                            "flex": 3
                                        },
                                        {
                                            "type": "text",
                                            "text": "10:00 - 20:00",
                                            "wrap": true,
                                            "color": "#666666",
                                            "size": "sm",
                                            "flex": 4
                                        }
                                    ]
                                },
                                {
                                    "type": "box",
                                    "layout": "baseline",
                                    "spacing": "sm",
                                    "contents": [
                                        {
                                            "type": "text",
                                            "text": "國定假日",
                                            "color": "#aaaaaa",
                                            "size": "sm",
                                            "flex": 3
                                        },
                                        {
                                            "type": "text",
                                            "text": "公休",
                                            "wrap": true,
                                            "color": "#FF6347",
                                            "size": "sm",
                                            "flex": 4
                                        }
                                    ]
                                }
                            ]
                        }
                    ]
                }
            }
        }
    };
}

function formatJSON() {
    const replyContentField = document.getElementById('id_reply_content');
    const content = replyContentField.value.trim();
    
    if (!content) {
        showValidationResult('請先輸入 JSON 內容', 'error');
        return;
    }
    
    try {
        const parsed = JSON.parse(content);
        replyContentField.value = JSON.stringify(parsed, null, 2);
        showValidationResult('✅ JSON 格式化成功', 'success');
    } catch (error) {
        showValidationResult('❌ JSON 格式錯誤: ' + error.message, 'error');
    }
}

function validateJSON() {
    const replyContentField = document.getElementById('id_reply_content');
    const content = replyContentField.value.trim();
    
    if (!content) {
        showValidationResult('請先輸入 JSON 內容', 'error');
        return;
    }
    
    try {
        const parsed = JSON.parse(content);
        
        // 檢查必要欄位
        if (!parsed.alt_text) {
            showValidationResult('⚠️ 建議添加 "alt_text" 欄位作為替代文字', 'warning');
            return;
        }
        
        if (!parsed.contents) {
            showValidationResult('❌ 缺少必要的 "contents" 欄位', 'error');
            return;
        }
        
        showValidationResult('✅ Flex Message JSON 格式正確', 'success');
        
    } catch (error) {
        showValidationResult('❌ JSON 語法錯誤: ' + error.message, 'error');
    }
}

function showValidationResult(message, type) {
    const resultDiv = document.getElementById('json-validation-result');
    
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
