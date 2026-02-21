/**
 * Rich Menu Template 圖片自動 URL 生成工具
 * 當用戶上傳範本圖片後自動生成 URL
 */

document.addEventListener('DOMContentLoaded', function() {
    // 只在 Rich Menu Template 編輯頁面執行
    if (window.location.pathname.includes('richmenutemplate') && 
        (window.location.pathname.includes('/add/') || window.location.pathname.includes('/change/'))) {
        console.log('🎨 Rich Menu Template 圖片自動 URL 生成工具載入');
        initRichMenuTemplateAutoUrl();
    }
});

function initRichMenuTemplateAutoUrl() {
    const templateImageField = document.getElementById('id_template_image');
    const templateImageUrlField = document.getElementById('id_template_image_url');
    const previewImageField = document.getElementById('id_preview_image');
    
    if (!templateImageField || !templateImageUrlField) {
        console.log('❌ 找不到必要的欄位');
        return;
    }
    
    console.log('✅ 找到 Rich Menu Template 圖片欄位，開始監聽變化');
    
    // 監聽範本圖片變化
    templateImageField.addEventListener('change', function() {
        console.log('📁 範本圖片檔案變化偵測');
        
        if (this.files && this.files.length > 0) {
            const file = this.files[0];
            console.log('📷 選擇的檔案:', file.name, '大小:', file.size, '類型:', file.type);
            
            // 驗證檔案
            if (validateRichMenuTemplateImage(file)) {
                generateTemplateImageUrl(file, templateImageUrlField, 'template_image');
            }
        } else {
            console.log('🗑️ 範本圖片被清除');
            templateImageUrlField.value = '';
            removeTemplatePreview('template');
        }
    });
    
    // 監聽預覽圖片變化
    if (previewImageField) {
        previewImageField.addEventListener('change', function() {
            console.log('📁 預覽圖片檔案變化偵測');
            
            if (this.files && this.files.length > 0) {
                const file = this.files[0];
                console.log('📷 選擇的預覽檔案:', file.name);
                
                // 預覽圖片不需要嚴格的尺寸要求
                if (file.type.startsWith('image/')) {
                    addTemplateImagePreview(file, 'preview');
                }
            } else {
                removeTemplatePreview('preview');
            }
        });
    }
    
    // 如果已經有檔案，也執行一次 URL 生成
    if (templateImageField.files && templateImageField.files.length > 0) {
        generateTemplateImageUrl(templateImageField.files[0], templateImageUrlField, 'template_image');
    }
}

function validateRichMenuTemplateImage(file) {
    // 驗證檔案類型
    if (!file.type.startsWith('image/')) {
        showTemplateNotification('⚠️ 請選擇圖片檔案 (JPG, PNG 等)', 'error');
        return false;
    }
    
    // 驗證檔案大小 (1MB = 1048576 bytes)
    if (file.size > 1048576) {
        showTemplateNotification('⚠️ 圖片檔案不能超過 1MB', 'error');
        return false;
    }
    
    return true;
}

function generateTemplateImageUrl(file, urlField, fieldType) {
    console.log('🔄 開始生成範本圖片 URL');
    
    // 生成檔案名稱 (使用短時間戳避免重複)
    const timestamp = new Date().getTime();
    const shortTimestamp = timestamp.toString().slice(-8); // 只取最後8位
    const fileExtension = file.name.split('.').pop().toLowerCase();
    const fileName = `rm_${shortTimestamp}.${fileExtension}`;
    
    // 生成預期的檔案路徑 (使用縮短的路徑)
    let expectedPath;
    if (fieldType === 'template_image') {
        expectedPath = `/media/rm_tpl/${fileName}`;
    } else {
        expectedPath = `/media/rm_tpl/prev/${fileName}`;
    }
    
    console.log('📁 預期檔案路徑:', expectedPath);
    
    // 嘗試從後端獲取 BASE_URL
    fetch('/admin/get-base-url/', {
        method: 'GET',
        headers: {
            'X-Requested-With': 'XMLHttpRequest',
        }
    }).then(response => response.json())
      .then(data => {
          if (data.base_url) {
              const fullUrl = data.base_url.rstrip('/') + expectedPath;
              updateTemplateUrlField(fullUrl, urlField);
              console.log('✅ 從後端獲取 BASE_URL 成功:', data.base_url);
          }
      }).catch(() => {
          // 如果 AJAX 失敗，使用預設值
          console.log('⚠️ 無法從後端獲取 BASE_URL，使用預設值');
          const baseUrl = 'http://localhost:8000';
          const fullUrl = baseUrl + expectedPath;
          updateTemplateUrlField(fullUrl, urlField);
      });
    
    // 添加圖片預覽
    addTemplateImagePreview(file, fieldType);
}

function updateTemplateUrlField(fullUrl, urlField) {
    urlField.value = fullUrl;
    console.log('🌐 生成的範本圖片 URL:', fullUrl);
    
    // 顯示成功提示
    showTemplateNotification('✅ 已自動生成範本圖片網址', 'success');
}

function addTemplateImagePreview(file, fieldType) {
    // 移除舊的預覽
    const oldPreview = document.getElementById(`rich-menu-template-${fieldType}-preview`);
    if (oldPreview) {
        oldPreview.remove();
    }
    
    // 建立預覽容器
    const previewContainer = document.createElement('div');
    previewContainer.id = `rich-menu-template-${fieldType}-preview`;
    previewContainer.style.cssText = `
        margin-top: 15px;
        padding: 15px;
        background: #f8f9fa;
        border: 1px solid #dee2e6;
        border-radius: 5px;
    `;
    
    // 使用 FileReader 讀取本地檔案進行預覽
    const reader = new FileReader();
    reader.onload = function(e) {
        const img = new Image();
        img.onload = function() {
            const isTemplate = fieldType === 'template_image';
            const title = isTemplate ? '🖼️ 範本圖片預覽' : '🔍 預覽圖片預覽';
            
            previewContainer.innerHTML = `
                <h5 style="margin-top: 0; color: #495057;">${title}</h5>
                <div style="display: grid; grid-template-columns: ${isTemplate ? '300px' : '150px'} 1fr; gap: 15px; align-items: start;">
                    <div>
                        <img src="${e.target.result}" 
                             style="width: 100%; height: auto; border: 1px solid #ddd; border-radius: 4px;" 
                             alt="圖片預覽">
                    </div>
                    <div>
                        <p style="margin: 0 0 8px 0; font-size: 14px;"><strong>檔案資訊：</strong></p>
                        <ul style="margin: 0; padding-left: 20px; font-size: 13px; color: #666;">
                            <li>檔案名稱：${file.name}</li>
                            <li>檔案大小：${(file.size / 1024).toFixed(1)} KB</li>
                            <li>圖片尺寸：${this.width} x ${this.height} 像素</li>
                            <li>檔案類型：${file.type}</li>
                        </ul>
                        ${isTemplate ? getTemplateSizeValidation(this.width, this.height) : ''}
                    </div>
                </div>
            `;
            
            // 如果是範本圖片，檢查尺寸
            if (isTemplate) {
                validateTemplateImageDimensions(this.width, this.height);
            }
        };
        img.src = e.target.result;
    };
    reader.readAsDataURL(file);
    
    // 插入預覽到適當位置
    const targetField = fieldType === 'template_image' ? 
                       document.getElementById('id_template_image') : 
                       document.getElementById('id_preview_image');
    
    if (targetField && targetField.parentNode) {
        targetField.parentNode.appendChild(previewContainer);
    }
}

function getTemplateSizeValidation(width, height) {
    let validationHtml = '<p style="margin: 10px 0 0 0; font-size: 13px;"><strong>尺寸驗證：</strong><br>';
    
    if (width === 2500 && height === 1686) {
        validationHtml += '<span style="color: #28a745;">✅ 完美！標準全版面尺寸 (2500x1686)</span>';
    } else if (width === 2500 && height === 843) {
        validationHtml += '<span style="color: #28a745;">✅ 完美！標準半版面尺寸 (2500x843)</span>';
    } else if (width === 2500) {
        validationHtml += `<span style="color: #ffc107;">⚠️ 寬度正確，但高度 ${height}px 不是標準尺寸</span>`;
    } else {
        validationHtml += `<span style="color: #dc3545;">❌ 尺寸 ${width}x${height} 不符合 Rich Menu 要求</span>`;
    }
    
    validationHtml += '</p>';
    return validationHtml;
}

function validateTemplateImageDimensions(width, height) {
    let message = '';
    let type = 'success';
    
    if (width === 2500 && height === 1686) {
        message = '✅ 完美！這是標準的全版面 Rich Menu 尺寸';
        type = 'success';
        // 自動設定尺寸類型
        const sizeTypeField = document.getElementById('id_size_type');
        if (sizeTypeField) sizeTypeField.value = 'full';
    } else if (width === 2500 && height === 843) {
        message = '✅ 完美！這是標準的半版面 Rich Menu 尺寸';
        type = 'success';
        // 自動設定尺寸類型
        const sizeTypeField = document.getElementById('id_size_type');
        if (sizeTypeField) sizeTypeField.value = 'half';
    } else if (width === 2500) {
        message = `⚠️ 寬度正確 (2500px)，但高度 ${height}px 不是標準尺寸。建議使用 1686px (全版面) 或 843px (半版面)`;
        type = 'warning';
    } else {
        message = `❌ 圖片尺寸 ${width}x${height} 不符合 Rich Menu 要求。請使用 2500x1686 (全版面) 或 2500x843 (半版面)`;
        type = 'error';
    }
    
    // 顯示尺寸驗證結果
    setTimeout(() => {
        showTemplateNotification(message, type);
    }, 100);
}

function removeTemplatePreview(fieldType) {
    const preview = document.getElementById(`rich-menu-template-${fieldType}-preview`);
    if (preview) {
        preview.remove();
    }
}

function showTemplateNotification(message, type) {
    // 移除舊的通知
    const oldNotification = document.getElementById('rich-menu-template-notification');
    if (oldNotification) {
        oldNotification.remove();
    }
    
    // 建立新通知
    const notification = document.createElement('div');
    notification.id = 'rich-menu-template-notification';
    notification.style.cssText = `
        margin-top: 10px;
        padding: 8px 12px;
        border-radius: 4px;
        font-size: 14px;
        font-weight: 500;
    `;
    
    if (type === 'success') {
        notification.style.cssText += `
            color: #155724;
            background-color: #d4edda;
            border: 1px solid #c3e6cb;
        `;
    } else if (type === 'warning') {
        notification.style.cssText += `
            color: #856404;
            background-color: #fff3cd;
            border: 1px solid #ffeaa7;
        `;
    } else if (type === 'error') {
        notification.style.cssText += `
            color: #721c24;
            background-color: #f8d7da;
            border: 1px solid #f5c6cb;
        `;
    }
    
    notification.textContent = message;
    
    // 插入到範本圖片網址欄位後面
    const urlField = document.getElementById('id_template_image_url');
    if (urlField && urlField.parentNode) {
        urlField.parentNode.appendChild(notification);
        
        // 3秒後自動移除成功通知
        if (type === 'success') {
            setTimeout(() => {
                if (notification.parentNode) {
                    notification.remove();
                }
            }, 3000);
        }
    }
}

// 工具函數：移除字串右邊的字符
String.prototype.rstrip = function(chars) {
    let regex = chars ? new RegExp('[' + chars + ']+$') : /\s+$/;
    return this.replace(regex, '');
};
