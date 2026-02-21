/**
 * Rich Menu 圖片自動 URL 生成工具
 * 當用戶選擇圖片後自動生成 URL
 */

document.addEventListener('DOMContentLoaded', function() {
    // 只在 Rich Menu 編輯頁面執行
    if (window.location.pathname.includes('richmenu') && 
        (window.location.pathname.includes('/add/') || window.location.pathname.includes('/change/'))) {
        console.log('🎨 Rich Menu 圖片自動 URL 生成工具載入');
        initRichMenuImageAutoUrl();
    }
});

function initRichMenuImageAutoUrl() {
    const imageField = document.getElementById('id_menu_image');
    const urlField = document.getElementById('id_menu_image_url');
    
    if (!imageField || !urlField) {
        console.log('❌ 找不到必要的欄位: menu_image 或 menu_image_url');
        return;
    }
    
    console.log('✅ 找到 Rich Menu 圖片欄位，開始監聽變化');
    
    // 監聽檔案選擇變化
    imageField.addEventListener('change', function() {
        console.log('📁 Rich Menu 圖片檔案變化偵測');
        
        if (this.files && this.files.length > 0) {
            const file = this.files[0];
            console.log('📷 選擇的檔案:', file.name, '大小:', file.size, '類型:', file.type);
            
            // 驗證檔案類型
            if (!file.type.startsWith('image/')) {
                alert('⚠️ 請選擇圖片檔案 (JPG, PNG 等)');
                return;
            }
            
            // 驗證檔案大小 (1MB = 1048576 bytes)
            if (file.size > 1048576) {
                alert('⚠️ 圖片檔案不能超過 1MB');
                return;
            }
            
            generateRichMenuImageUrl(file);
        } else {
            console.log('🗑️ 沒有選擇檔案或檔案被清除');
            urlField.value = '';
        }
    });
    
    // 如果已經有檔案，也執行一次 URL 生成
    if (imageField.files && imageField.files.length > 0) {
        generateRichMenuImageUrl(imageField.files[0]);
    }
    
    // 添加範本選擇器
    addRichMenuTemplateGallery();
}

function generateRichMenuImageUrl(file) {
    console.log('🔄 開始生成 Rich Menu 圖片 URL');
    
    const urlField = document.getElementById('id_menu_image_url');
    if (!urlField) return;
    
    // 注意：Django 會自動處理檔案名稱，我們只需要提供基本的路徑結構
    // 實際的檔案名稱會由 Django 在上傳時決定
    const fileExtension = file.name.split('.').pop().toLowerCase();
    const fileName = `rich_menu_placeholder.${fileExtension}`;
    
    // 生成預期的檔案路徑 (匹配 Django 的 upload_to 格式)
    const now = new Date();
    const year = now.getFullYear();
    const month = String(now.getMonth() + 1).padStart(2, '0');
    const expectedPath = `/media/rich_menu_images/${year}/${month}/${fileName}`;
    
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
              updateRichMenuUrlField(fullUrl);
              console.log('✅ 從後端獲取 BASE_URL 成功:', data.base_url);
          }
      }).catch(() => {
          // 如果 AJAX 失敗，使用預設值（應該與 settings.py 中的 DEFAULT_NGROK_URL 一致）
          console.log('⚠️ 無法從後端獲取 BASE_URL，使用預設值');
          const baseUrl = 'http://localhost:8000';
          const fullUrl = baseUrl + expectedPath;
          updateRichMenuUrlField(fullUrl);
      });
    
    function updateRichMenuUrlField(fullUrl) {
        // 不要自動填入 URL，而是顯示提示讓用戶知道需要儲存
        console.log('🌐 預期的 Rich Menu 圖片 URL:', fullUrl);
        
        // 顯示提示訊息
        showRichMenuUrlNotification('ℹ️ 圖片已選擇，請儲存後系統將自動生成網址', 'info');
        
        // 添加圖片預覽
        addRichMenuImagePreview(fullUrl, file);
        
        // 驗證圖片尺寸
        validateRichMenuImageDimensions(file);
    }
}

function showRichMenuUrlNotification(message, type) {
    // 移除舊的通知
    const oldNotification = document.getElementById('rich-menu-url-notification');
    if (oldNotification) {
        oldNotification.remove();
    }
    
    // 建立新通知
    const notification = document.createElement('div');
    notification.id = 'rich-menu-url-notification';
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
    } else if (type === 'info') {
        notification.style.cssText += `
            color: #0c5460;
            background-color: #d1ecf1;
            border: 1px solid #bee5eb;
        `;
    }
    
    notification.textContent = message;
    
    // 插入到 URL 欄位後面
    const urlField = document.getElementById('id_menu_image_url');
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

function addRichMenuImagePreview(imageUrl, file) {
    // 移除舊的預覽
    const oldPreview = document.getElementById('rich-menu-image-preview');
    if (oldPreview) {
        oldPreview.remove();
    }
    
    // 建立預覽容器
    const previewContainer = document.createElement('div');
    previewContainer.id = 'rich-menu-image-preview';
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
            previewContainer.innerHTML = `
                <h5 style="margin-top: 0; color: #495057;">🖼️ Rich Menu 圖片預覽</h5>
                <div style="display: grid; grid-template-columns: 200px 1fr; gap: 15px; align-items: start;">
                    <div>
                        <img src="${e.target.result}" 
                             style="width: 100%; height: auto; border: 1px solid #ddd; border-radius: 4px;" 
                             alt="Rich Menu 預覽">
                    </div>
                    <div>
                        <p style="margin: 0 0 8px 0; font-size: 14px;"><strong>檔案資訊：</strong></p>
                        <ul style="margin: 0; padding-left: 20px; font-size: 13px; color: #666;">
                            <li>檔案名稱：${file.name}</li>
                            <li>檔案大小：${(file.size / 1024).toFixed(1)} KB</li>
                            <li>圖片尺寸：${this.width} x ${this.height} 像素</li>
                            <li>檔案類型：${file.type}</li>
                        </ul>
                        <p style="margin: 10px 0 0 0; font-size: 13px; color: #666;">
                            <strong>生成的網址：</strong><br>
                            <code style="background: #e9ecef; padding: 2px 4px; border-radius: 3px; font-size: 11px; word-break: break-all;">
                                ${imageUrl}
                            </code>
                        </p>
                    </div>
                </div>
            `;
            
            // 檢查圖片尺寸是否符合 Rich Menu 要求
            validateImageDimensions(this.width, this.height);
        };
        img.src = e.target.result;
    };
    reader.readAsDataURL(file);
    
    // 插入預覽到適當位置
    const urlField = document.getElementById('id_menu_image_url');
    if (urlField && urlField.parentNode) {
        urlField.parentNode.appendChild(previewContainer);
    }
}

function validateImageDimensions(width, height) {
    let message = '';
    let type = 'success';
    
    // Rich Menu 標準尺寸
    if (width === 2500 && height === 1686) {
        message = '✅ 完美！這是標準的全版面 Rich Menu 尺寸 (2500x1686)';
        type = 'success';
    } else if (width === 2500 && height === 843) {
        message = '✅ 完美！這是標準的半版面 Rich Menu 尺寸 (2500x843)';
        type = 'success';
    } else if (width === 2500) {
        message = `⚠️ 寬度正確 (2500px)，但高度 ${height}px 不是標準尺寸。建議使用 1686px (全版面) 或 843px (半版面)`;
        type = 'warning';
    } else {
        message = `❌ 圖片尺寸 ${width}x${height} 不符合 Rich Menu 要求。請使用 2500x1686 (全版面) 或 2500x843 (半版面)`;
        type = 'error';
    }
    
    // 顯示尺寸驗證結果
    setTimeout(() => {
        showRichMenuUrlNotification(message, type);
    }, 100);
}

function validateRichMenuImageDimensions(file) {
    // 這個函數會在 addRichMenuImagePreview 中的 img.onload 裡調用 validateImageDimensions
    // 所以這裡不需要重複實現
}

function addRichMenuTemplateGallery() {
    const imageField = document.getElementById('id_menu_image');
    if (!imageField || !imageField.parentNode) return;
    
    // 檢查是否已經添加過範本選擇器
    if (document.getElementById('rich-menu-template-gallery')) return;
    
    // 建立範本選擇器容器
    const galleryContainer = document.createElement('div');
    galleryContainer.id = 'rich-menu-template-gallery';
    galleryContainer.style.cssText = `
        background: #f0f8ff;
        border: 1px solid #b3d9ff;
        border-radius: 5px;
        padding: 15px;
        margin-bottom: 15px;
        font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
    `;
    
    galleryContainer.innerHTML = `
        <h4 style="margin-top: 0; color: #0066cc;">🎨 Rich Menu 範本圖庫</h4>
        <p style="color: #666; font-size: 14px; margin-bottom: 15px;">
            選擇預設範本快速開始，或上傳自己的圖片。所有範本都符合 LINE Rich Menu 規範。
        </p>
        
        <div id="template-categories" style="margin-bottom: 15px;">
            <button type="button" class="template-category-btn active" data-category="business">
                🏢 商業服務
            </button>
            <button type="button" class="template-category-btn" data-category="restaurant">
                🍽️ 餐飲美食
            </button>
            <button type="button" class="template-category-btn" data-category="beauty">
                💄 美容美髮
            </button>
            <button type="button" class="template-category-btn" data-category="retail">
                🛍️ 零售購物
            </button>
            <button type="button" class="template-category-btn" data-category="basic">
                📱 基本樣式
            </button>
        </div>
        
        <div id="template-gallery" style="display: grid; grid-template-columns: repeat(auto-fill, minmax(200px, 1fr)); gap: 15px;">
            <!-- 範本會動態載入到這裡 -->
        </div>
        
        <div style="margin-top: 15px; padding-top: 15px; border-top: 1px solid #b3d9ff;">
            <small style="color: #666;">
                💡 <strong>提示：</strong>點擊範本會自動設定圖片網址，您也可以下載範本後修改再上傳。
            </small>
        </div>
    `;
    
    // 插入到圖片欄位前面
    imageField.parentNode.insertBefore(galleryContainer, imageField.parentNode.firstChild);
    
    // 添加樣式
    addTemplateGalleryStyles();
    
    // 綁定事件
    bindTemplateGalleryEvents();
    
    // 載入預設分類的範本
    loadTemplatesByCategory('business');
}

function addTemplateGalleryStyles() {
    if (document.getElementById('template-gallery-styles')) return;
    
    const style = document.createElement('style');
    style.id = 'template-gallery-styles';
    style.textContent = `
        .template-category-btn {
            background: #e6f3ff;
            color: #0066cc;
            border: 1px solid #b3d9ff;
            padding: 8px 15px;
            margin-right: 10px;
            margin-bottom: 10px;
            border-radius: 20px;
            cursor: pointer;
            font-size: 13px;
            transition: all 0.2s;
        }
        .template-category-btn:hover {
            background: #cce7ff;
        }
        .template-category-btn.active {
            background: #0066cc;
            color: white;
        }
        .template-item {
            background: white;
            border: 2px solid #e0e0e0;
            border-radius: 8px;
            padding: 10px;
            cursor: pointer;
            transition: all 0.2s;
            text-align: center;
        }
        .template-item:hover {
            border-color: #0066cc;
            transform: translateY(-2px);
            box-shadow: 0 4px 8px rgba(0,0,0,0.1);
        }
        .template-item.selected {
            border-color: #0066cc;
            background: #f0f8ff;
        }
        .template-preview {
            width: 100%;
            height: 120px;
            object-fit: cover;
            border-radius: 4px;
            margin-bottom: 8px;
        }
        .template-info h5 {
            margin: 0 0 5px 0;
            font-size: 14px;
            color: #333;
        }
        .template-info p {
            margin: 0;
            font-size: 12px;
            color: #666;
        }
    `;
    document.head.appendChild(style);
}

function bindTemplateGalleryEvents() {
    // 分類按鈕事件
    document.querySelectorAll('.template-category-btn').forEach(btn => {
        btn.addEventListener('click', function() {
            // 更新活躍狀態
            document.querySelectorAll('.template-category-btn').forEach(b => b.classList.remove('active'));
            this.classList.add('active');
            
            // 載入對應分類的範本
            loadTemplatesByCategory(this.getAttribute('data-category'));
        });
    });
}

function loadTemplatesByCategory(category) {
    const gallery = document.getElementById('template-gallery');
    if (!gallery) return;
    
    // 顯示載入中
    gallery.innerHTML = '<div style="text-align: center; padding: 40px; color: #666;"><div style="font-size: 24px;">⏳</div><div>載入範本中...</div></div>';
    
    // 從後端 API 獲取範本 (包含區域資料)
    fetch(`/admin/get-rich-menu-templates/?category=${category}&include_areas=true`, {
        method: 'GET',
        headers: {
            'X-Requested-With': 'XMLHttpRequest',
        }
    })
    .then(response => response.json())
    .then(data => {
        const templates = data.templates || [];
        
        if (templates.length === 0) {
            gallery.innerHTML = `
                <div style="text-align: center; padding: 40px; color: #666;">
                    <div style="font-size: 24px;">📭</div>
                    <div>此分類暫無範本</div>
                    <div style="margin-top: 10px; font-size: 12px;">
                        <a href="/admin/line/richmenutemplate/add/" target="_blank" style="color: #007bff;">
                            ➕ 新增範本
                        </a>
                    </div>
                </div>
            `;
            return;
        }
        
        gallery.innerHTML = templates.map(template => `
            <div class="template-item" data-template-id="${template.id}" data-template-url="${template.template_url}">
                <img src="${template.preview_url || template.template_url}" alt="${template.name}" class="template-preview">
                <div class="template-info">
                <h5>${template.name}</h5>
                <p>${template.size_display} • ${template.description}</p>
                ${template.area_count ? `<span style="background: #17a2b8; color: white; padding: 2px 6px; border-radius: 10px; font-size: 10px;">📍 ${template.area_count} 區域</span>` : ''}
                ${template.is_featured ? '<span style="background: #ffc107; color: #212529; padding: 2px 6px; border-radius: 10px; font-size: 10px;">⭐ 精選</span>' : ''}
                ${template.download_count > 0 ? `<span style="color: #28a745; font-size: 11px;">📥 ${template.download_count}</span>` : ''}
                </div>
            </div>
        `).join('');
        
        // 綁定範本點擊事件
        gallery.querySelectorAll('.template-item').forEach(item => {
            item.addEventListener('click', function() {
                const templateId = this.getAttribute('data-template-id');
                const templateUrl = this.getAttribute('data-template-url');
                selectRealRichMenuTemplate(templateId, templateUrl);
                
                // 更新選中狀態
                gallery.querySelectorAll('.template-item').forEach(t => t.classList.remove('selected'));
                this.classList.add('selected');
            });
        });
    })
    .catch(error => {
        console.error('載入範本失敗:', error);
        gallery.innerHTML = `
            <div style="text-align: center; padding: 40px; color: #dc3545;">
                <div style="font-size: 24px;">❌</div>
                <div>載入範本失敗</div>
                <div style="margin-top: 10px; font-size: 12px;">
                    請檢查網路連線或聯絡管理員
                </div>
            </div>
        `;
    });
}

function selectRealRichMenuTemplate(templateId, templateUrl) {
    // 設定圖片網址
    const urlField = document.getElementById('id_menu_image_url');
    if (urlField) {
        urlField.value = templateUrl;
        console.log('✅ 選擇真實範本 ID:', templateId);
        
        // 載入範本的互動區域資料
        loadTemplateAreas(templateId);
        
        // 增加下載次數
        fetch(`/admin/get-rich-menu-templates/?increment=${templateId}`, {
            method: 'POST',
            headers: {
                'X-Requested-With': 'XMLHttpRequest',
                'X-CSRFToken': getCsrfToken()
            }
        }).catch(error => console.log('無法更新下載次數:', error));
        
        // 顯示成功通知
        showRichMenuUrlNotification(`✅ 已選擇範本並載入互動區域 (ID: ${templateId})`, 'success');
        
        // 添加真實範本預覽
        addRealTemplatePreview(templateId, templateUrl);
    }
}

function selectRichMenuTemplate(templateId) {
    const templates = getAllRichMenuTemplates();
    const template = templates.find(t => t.id === templateId);
    
    if (!template) return;
    
    // 設定圖片網址
    const urlField = document.getElementById('id_menu_image_url');
    if (urlField) {
        urlField.value = template.url;
        console.log('✅ 選擇範本:', template.name);
        
        // 顯示成功通知
        showRichMenuUrlNotification(`✅ 已選擇範本：${template.name}`, 'success');
        
        // 添加範本預覽
        addTemplatePreview(template);
        
        // 自動設定尺寸
        setRichMenuSize(template.size);
    }
}

function addTemplatePreview(template) {
    // 移除舊的預覽
    const oldPreview = document.getElementById('rich-menu-image-preview');
    if (oldPreview) {
        oldPreview.remove();
    }
    
    // 建立預覽容器
    const previewContainer = document.createElement('div');
    previewContainer.id = 'rich-menu-image-preview';
    previewContainer.style.cssText = `
        margin-top: 15px;
        padding: 15px;
        background: #f8f9fa;
        border: 1px solid #dee2e6;
        border-radius: 5px;
    `;
    
    previewContainer.innerHTML = `
        <h5 style="margin-top: 0; color: #495057;">🖼️ 選擇的範本預覽</h5>
        <div style="display: grid; grid-template-columns: 200px 1fr; gap: 15px; align-items: start;">
            <div>
                <img src="${template.preview}" 
                     style="width: 100%; height: auto; border: 1px solid #ddd; border-radius: 4px;" 
                     alt="${template.name}">
            </div>
            <div>
                <p style="margin: 0 0 8px 0; font-size: 14px;"><strong>範本資訊：</strong></p>
                <ul style="margin: 0; padding-left: 20px; font-size: 13px; color: #666;">
                    <li>範本名稱：${template.name}</li>
                    <li>尺寸規格：${template.size}</li>
                    <li>適用行業：${template.category}</li>
                    <li>範本說明：${template.description}</li>
                </ul>
                <p style="margin: 10px 0 0 0; font-size: 13px; color: #666;">
                    <strong>圖片網址：</strong><br>
                    <code style="background: #e9ecef; padding: 2px 4px; border-radius: 3px; font-size: 11px; word-break: break-all;">
                        ${template.url}
                    </code>
                </p>
                <div style="margin-top: 10px;">
                    <button type="button" onclick="downloadTemplate('${template.id}')" 
                            style="background: #28a745; color: white; border: none; padding: 6px 12px; border-radius: 3px; cursor: pointer; font-size: 12px; margin-right: 10px;">
                        📥 下載範本
                    </button>
                    <button type="button" onclick="customizeTemplate('${template.id}')" 
                            style="background: #17a2b8; color: white; border: none; padding: 6px 12px; border-radius: 3px; cursor: pointer; font-size: 12px;">
                        ✏️ 自訂編輯
                    </button>
                </div>
            </div>
        </div>
    `;
    
    // 插入預覽到適當位置
    const urlField = document.getElementById('id_menu_image_url');
    if (urlField && urlField.parentNode) {
        urlField.parentNode.appendChild(previewContainer);
    }
}

function setRichMenuSize(sizeString) {
    const sizeTypeField = document.getElementById('id_size_type');
    if (!sizeTypeField) return;
    
    if (sizeString.includes('2500x1686')) {
        sizeTypeField.value = 'full';
    } else if (sizeString.includes('2500x843')) {
        sizeTypeField.value = 'half';
    }
    
    // 觸發尺寸變化事件
    sizeTypeField.dispatchEvent(new Event('change'));
}

function getRichMenuTemplates() {
    return {
        business: [
            {
                id: 'business_01',
                name: '商業服務 - 四宮格',
                size: '2500x1686 (全版面)',
                category: '商業服務',
                description: '預約、查詢、服務、聯絡',
                preview: 'https://via.placeholder.com/200x134/4A90E2/FFFFFF?text=Business+4Grid',
                url: 'https://via.placeholder.com/2500x1686/4A90E2/FFFFFF?text=Business+Service+4+Grid+Menu'
            },
            {
                id: 'business_02',
                name: '商業服務 - 上下分割',
                size: '2500x1686 (全版面)',
                category: '商業服務',
                description: '主要服務、次要功能',
                preview: 'https://via.placeholder.com/200x134/5C9BD5/FFFFFF?text=Business+Split',
                url: 'https://via.placeholder.com/2500x1686/5C9BD5/FFFFFF?text=Business+Service+Split+Menu'
            }
        ],
        restaurant: [
            {
                id: 'restaurant_01',
                name: '餐廳選單 - 分類式',
                size: '2500x1686 (全版面)',
                category: '餐飲美食',
                description: '菜單、訂位、外送、活動',
                preview: 'https://via.placeholder.com/200x134/E67E22/FFFFFF?text=Restaurant+Menu',
                url: 'https://via.placeholder.com/2500x1686/E67E22/FFFFFF?text=Restaurant+Category+Menu'
            },
            {
                id: 'restaurant_02',
                name: '餐廳選單 - 半版面',
                size: '2500x843 (半版面)',
                category: '餐飲美食',
                description: '訂位、菜單、聯絡',
                preview: 'https://via.placeholder.com/200x67/D35400/FFFFFF?text=Restaurant+Half',
                url: 'https://via.placeholder.com/2500x843/D35400/FFFFFF?text=Restaurant+Half+Menu'
            }
        ],
        beauty: [
            {
                id: 'beauty_01',
                name: '美容美髮 - 服務導向',
                size: '2500x1686 (全版面)',
                category: '美容美髮',
                description: '預約、服務、優惠、會員',
                preview: 'https://via.placeholder.com/200x134/E91E63/FFFFFF?text=Beauty+Service',
                url: 'https://via.placeholder.com/2500x1686/E91E63/FFFFFF?text=Beauty+Salon+Service+Menu'
            },
            {
                id: 'beauty_02',
                name: '美容美髮 - 優雅風格',
                size: '2500x1686 (全版面)',
                category: '美容美髮',
                description: '精緻設計，專業形象',
                preview: 'https://via.placeholder.com/200x134/AD1457/FFFFFF?text=Beauty+Elegant',
                url: 'https://via.placeholder.com/2500x1686/AD1457/FFFFFF?text=Beauty+Elegant+Menu'
            }
        ],
        retail: [
            {
                id: 'retail_01',
                name: '零售購物 - 商品分類',
                size: '2500x1686 (全版面)',
                category: '零售購物',
                description: '商品、促銷、會員、客服',
                preview: 'https://via.placeholder.com/200x134/9C27B0/FFFFFF?text=Retail+Shop',
                url: 'https://via.placeholder.com/2500x1686/9C27B0/FFFFFF?text=Retail+Shopping+Menu'
            }
        ],
        basic: [
            {
                id: 'basic_01',
                name: '基本樣式 - 簡約四格',
                size: '2500x1686 (全版面)',
                category: '基本樣式',
                description: '簡潔明瞭，適合各行業',
                preview: 'https://via.placeholder.com/200x134/607D8B/FFFFFF?text=Basic+4Grid',
                url: 'https://via.placeholder.com/2500x1686/607D8B/FFFFFF?text=Basic+Simple+4+Grid+Menu'
            },
            {
                id: 'basic_02',
                name: '基本樣式 - 半版面',
                size: '2500x843 (半版面)',
                category: '基本樣式',
                description: '半版面設計，節省空間',
                preview: 'https://via.placeholder.com/200x67/546E7A/FFFFFF?text=Basic+Half',
                url: 'https://via.placeholder.com/2500x843/546E7A/FFFFFF?text=Basic+Half+Menu'
            }
        ]
    };
}

function getAllRichMenuTemplates() {
    const templates = getRichMenuTemplates();
    return Object.values(templates).flat();
}

function downloadTemplate(templateId) {
    const template = getAllRichMenuTemplates().find(t => t.id === templateId);
    if (!template) return;
    
    // 創建下載連結
    const link = document.createElement('a');
    link.href = template.url;
    link.download = `${template.name.replace(/\s+/g, '_')}.png`;
    link.target = '_blank';
    document.body.appendChild(link);
    link.click();
    document.body.removeChild(link);
    
    showRichMenuUrlNotification(`📥 開始下載：${template.name}`, 'success');
}

function customizeTemplate(templateId) {
    const template = getAllRichMenuTemplates().find(t => t.id === templateId);
    if (!template) return;
    
    // 提供設計工具連結
    const designTools = [
        { name: 'Canva', url: 'https://www.canva.com/create/rich-menu/' },
        { name: 'Figma', url: 'https://www.figma.com/' },
        { name: 'Adobe Photoshop', url: 'https://www.adobe.com/products/photoshop.html' }
    ];
    
    let message = `🎨 自訂編輯 ${template.name}\n\n`;
    message += `建議使用以下設計工具：\n`;
    designTools.forEach(tool => {
        message += `• ${tool.name}\n`;
    });
    message += `\n圖片尺寸：${template.size}\n`;
    message += `\n編輯完成後，請上傳新圖片或填入新的圖片網址。`;
    
    alert(message);
}

// 添加全域變數來防止重複載入
let isLoadingAreas = false;

// 緊急停止載入的函數（可以在 Console 中呼叫）
window.stopAreaLoading = function() {
    console.log('🛑 緊急停止區域載入');
    isLoadingAreas = false;
    showRichMenuUrlNotification('🛑 區域載入已停止', 'warning');
};

// 清除所有區域的函數（可以在 Console 中呼叫）
window.clearAllAreas = function() {
    console.log('🧹 清除所有區域');
    clearExistingAreas();
    showRichMenuUrlNotification('🧹 已清除所有區域', 'info');
};

function loadTemplateAreas(templateId) {
    if (isLoadingAreas) {
        console.log('⚠️ 已經在載入區域中，忽略重複請求');
        return;
    }
    
    console.log('🔄 載入範本互動區域:', templateId);
    isLoadingAreas = true;
    
    // 獲取範本詳細資料（包含互動區域）
    fetch(`/admin/get-rich-menu-templates/?template_id=${templateId}&include_areas=true`, {
        method: 'GET',
        headers: {
            'X-Requested-With': 'XMLHttpRequest',
        }
    })
    .then(response => {
        console.log('🔍 API 響應狀態:', response.status);
        return response.json();
    })
    .then(data => {
        console.log('🔍 API 返回的完整資料:', data);
        
        if (data.success && data.template) {
            console.log('🔍 範本資料:', data.template);
            
            if (data.template.areas && data.template.areas.length > 0) {
                const areas = data.template.areas;
                console.log(`✅ 找到 ${areas.length} 個互動區域`);
                console.log('🔍 區域詳細資料:', areas);
                
                // 清除現有的區域
                clearExistingAreas();
                
                // 使用簡化的批次載入方法
                setTimeout(() => {
                    console.log('🔄 開始批次載入範本區域...');
                    loadAreasBatch(areas);
                }, 500);
            } else {
                console.log('⚠️ 範本沒有互動區域資料或區域陣列為空');
                console.log('🔍 areas 內容:', data.template.areas);
                showRichMenuUrlNotification('⚠️ 此範本沒有預設互動區域', 'warning');
                isLoadingAreas = false;
            }
        } else {
            console.log('❌ API 返回失敗或資料格式錯誤');
            console.log('🔍 data.success:', data.success);
            console.log('🔍 data.template:', data.template);
            showRichMenuUrlNotification('❌ 載入範本資料失敗', 'error');
            isLoadingAreas = false;
        }
    })
    .catch(error => {
        console.error('❌ 載入範本區域失敗:', error);
        showRichMenuUrlNotification('❌ 載入範本區域失敗', 'error');
        isLoadingAreas = false;
    });
}

function loadAreasBatch(areas) {
    console.log(`🔄 批次載入 ${areas.length} 個區域`);
    console.log('🔧 嘗試直接操作 Django formset');
    
    // 嘗試找到 Django formset 管理器
    const formsetPrefix = 'areas'; // Rich Menu areas 的 formset prefix
    
    // 直接操作 Django 的 formset 機制
    setTimeout(() => {
        loadAreasWithFormset(areas, formsetPrefix);
    }, 500);
}

function loadAreasWithFormset(areas, prefix) {
    console.log(`🔧 使用 Django formset 載入 ${areas.length} 個區域`);
    
    // 找到 TOTAL_FORMS 隱藏欄位
    const totalFormsField = document.querySelector(`#id_${prefix}-TOTAL_FORMS`);
    if (!totalFormsField) {
        console.error('❌ 找不到 TOTAL_FORMS 欄位，回到簡化方案');
        fillAllAreaFormsSimple(areas);
        return;
    }
    
    console.log(`🔍 找到 TOTAL_FORMS 欄位:`, totalFormsField);
    console.log(`📊 當前 TOTAL_FORMS 值: ${totalFormsField.value}`);
    
    // 設定總表單數量為區域數量
    totalFormsField.value = areas.length;
    console.log(`📝 設定 TOTAL_FORMS 為: ${areas.length}`);
    
    // 確保有足夠的空表單
    const emptyForm = document.querySelector('.empty-form');
    if (!emptyForm) {
        console.error('❌ 找不到空表單模板');
        fillAllAreaFormsSimple(areas);
        return;
    }
    
    console.log('🔍 找到空表單模板:', emptyForm);
    
    // 創建所需的表單
    const container = emptyForm.parentNode;
    
    for (let i = 0; i < areas.length; i++) {
        const area = areas[i];
        
        // 複製空表單模板
        const newForm = emptyForm.cloneNode(true);
        newForm.classList.remove('empty-form');
        newForm.style.display = 'block';
        
        // 替換表單中的 __prefix__ 為實際索引
        newForm.innerHTML = newForm.innerHTML.replace(/__prefix__/g, i);
        
        // 填入區域資料
        const nameField = newForm.querySelector(`[id$="-${i}-name"]`);
        const actionTypeField = newForm.querySelector(`[id$="-${i}-action_type"]`);
        const xField = newForm.querySelector(`[id$="-${i}-x"]`);
        const yField = newForm.querySelector(`[id$="-${i}-y"]`);
        const widthField = newForm.querySelector(`[id$="-${i}-width"]`);
        const heightField = newForm.querySelector(`[id$="-${i}-height"]`);
        const actionTextField = newForm.querySelector(`[id$="-${i}-action_text"]`);
        const actionUriField = newForm.querySelector(`[id$="-${i}-action_uri"]`);
        const actionDataField = newForm.querySelector(`[id$="-${i}-action_data"]`);
        const sortOrderField = newForm.querySelector(`[id$="-${i}-sort_order"]`);
        
        // 填入資料
        if (nameField) nameField.value = area.name;
        if (actionTypeField) actionTypeField.value = area.action_type;
        if (xField) xField.value = area.x;
        if (yField) yField.value = area.y;
        if (widthField) widthField.value = area.width;
        if (heightField) heightField.value = area.height;
        if (sortOrderField) sortOrderField.value = area.sort_order || i + 1;
        
        // 根據動作類型填入動作內容
        if (area.action_type === 'uri' && actionUriField && area.action_uri) {
            actionUriField.value = area.action_uri;
        } else if (area.action_type === 'message' && actionTextField && area.action_text) {
            actionTextField.value = area.action_text;
        } else if (area.action_type === 'postback' && actionDataField && area.action_data) {
            actionDataField.value = area.action_data;
        }
        
        // 插入到容器中（在空表單之前）
        container.insertBefore(newForm, emptyForm);
        
        console.log(`✅ 創建並填入區域 ${i + 1}: ${area.name} (${area.action_type})`);
    }
    
    console.log(`🎉 成功載入所有 ${areas.length} 個區域！`);
    showRichMenuUrlNotification(`✅ 已載入所有 ${areas.length} 個互動區域`, 'success');
    isLoadingAreas = false;
}

function fillAllAreaFormsSimple(areas) {
    console.log('📝 簡化填入方式 - 顯示區域資料供手動輸入');
    
    // 建立區域資料表格
    let areaDataHtml = `
        <div style="max-width: 800px; max-height: 600px; overflow-y: auto; font-family: monospace; font-size: 12px;">
            <h3>🎯 Rich Menu 區域配置資料</h3>
            <p><strong>請手動新增以下 ${areas.length} 個區域：</strong></p>
            <table border="1" style="border-collapse: collapse; width: 100%; font-size: 11px;">
                <thead>
                    <tr style="background-color: #f0f0f0;">
                        <th style="padding: 5px;">區域</th>
                        <th style="padding: 5px;">名稱</th>
                        <th style="padding: 5px;">動作類型</th>
                        <th style="padding: 5px;">X座標</th>
                        <th style="padding: 5px;">Y座標</th>
                        <th style="padding: 5px;">寬度</th>
                        <th style="padding: 5px;">高度</th>
                        <th style="padding: 5px;">動作內容</th>
                    </tr>
                </thead>
                <tbody>
    `;
    
    areas.forEach((area, index) => {
        const actionContent = area.action_uri || area.action_text || area.action_data || '無';
        areaDataHtml += `
            <tr>
                <td style="padding: 5px; text-align: center;"><strong>${index + 1}</strong></td>
                <td style="padding: 5px;">${area.name}</td>
                <td style="padding: 5px;">${area.action_type}</td>
                <td style="padding: 5px;">${area.x}</td>
                <td style="padding: 5px;">${area.y}</td>
                <td style="padding: 5px;">${area.width}</td>
                <td style="padding: 5px;">${area.height}</td>
                <td style="padding: 5px; max-width: 200px; word-wrap: break-word;">${actionContent}</td>
            </tr>
        `;
    });
    
    areaDataHtml += `
                </tbody>
            </table>
            <br>
            <p><strong>📱 操作步驟：</strong></p>
            <ol>
                <li>點擊「新增另一個 Rich Menu 互動區域」</li>
                <li>根據上表填入每個區域的資料</li>
                <li>動作類型選擇後，在對應欄位填入動作內容</li>
                <li>重複直到完成所有 ${areas.length} 個區域</li>
            </ol>
            <p><em>💡 提示：可以保持此視窗開啟，方便參考資料</em></p>
        </div>
    `;
    
    // 創建並顯示模態視窗
    const modal = document.createElement('div');
    modal.style.cssText = `
        position: fixed;
        top: 0;
        left: 0;
        width: 100%;
        height: 100%;
        background-color: rgba(0, 0, 0, 0.7);
        z-index: 10000;
        display: flex;
        justify-content: center;
        align-items: center;
    `;
    
    const modalContent = document.createElement('div');
    modalContent.style.cssText = `
        background: white;
        padding: 20px;
        border-radius: 8px;
        max-width: 90%;
        max-height: 90%;
        overflow-y: auto;
        position: relative;
    `;
    
    const closeButton = document.createElement('button');
    closeButton.innerHTML = '✕ 關閉';
    closeButton.style.cssText = `
        position: absolute;
        top: 10px;
        right: 10px;
        background: #dc3545;
        color: white;
        border: none;
        padding: 5px 10px;
        border-radius: 4px;
        cursor: pointer;
    `;
    
    closeButton.onclick = () => {
        document.body.removeChild(modal);
    };
    
    modalContent.innerHTML = areaDataHtml;
    modalContent.appendChild(closeButton);
    modal.appendChild(modalContent);
    document.body.appendChild(modal);
    
    console.log('✅ 已顯示區域配置資料視窗');
    showRichMenuUrlNotification('📋 區域配置資料已顯示，請手動新增', 'info');
    isLoadingAreas = false;
}

function fillAllAreaForms(areas) {
    console.log('📝 開始填入所有區域資料');
    
    // 使用相同的邏輯找到表單
    const selectors = [
        '.inline-related:not(.empty-form)',
        '.inline-related',
        '.form-row',
        '[class*="inline-related"]'
    ];
    
    let allForms = null;
    
    for (const selector of selectors) {
        const forms = document.querySelectorAll(selector);
        const nonEmptyForms = Array.from(forms).filter(form => {
            const hasEmptyClass = form.classList.contains('empty-form');
            const hasDisplay = window.getComputedStyle(form).display !== 'none';
            const hasNameField = form.querySelector('[id$="-name"]');
            return !hasEmptyClass && hasDisplay && hasNameField;
        });
        
        if (nonEmptyForms.length > 0) {
            allForms = nonEmptyForms;
            console.log(`📋 使用選擇器 "${selector}" 找到 ${allForms.length} 個表單，需要填入 ${areas.length} 個區域`);
            break;
        }
    }
    
    if (!allForms || allForms.length === 0) {
        console.error('❌ 填入階段找不到任何有效表單！');
        isLoadingAreas = false;
        return;
    }
    
    // 詳細列出每個表單和區域
    console.log('🔍 表單和區域詳情:');
    allForms.forEach((form, index) => {
        const nameField = form.querySelector('[id$="-name"]');
        console.log(`表單 ${index}: ID=${nameField ? nameField.id : 'unknown'}, 類名=${form.className}`);
    });
    
    areas.forEach((area, index) => {
        console.log(`區域 ${index}: ${area.name} (${area.action_type}) - 座標:(${area.x},${area.y},${area.width},${area.height})`);
    });
    
    const actualCount = Math.min(allForms.length, areas.length);
    
    // 使用 Promise 來確保所有區域都被處理
    const fillPromises = [];
    
    for (let i = 0; i < actualCount; i++) {
        const promise = new Promise((resolve) => {
            setTimeout(() => {
                const area = areas[i];
                const form = allForms[i];
                
                console.log(`📝 填入區域 ${i + 1}/${actualCount}: ${area.name} -> 表單 ${i}`);
                
                const success = fillAreaFormDirect(area, i, form);
                if (success) {
                    console.log(`✅ 區域 ${i + 1} 填入成功`);
                } else {
                    console.log(`❌ 區域 ${i + 1} 填入失敗`);
                }
                resolve(success);
            }, i * 200);
        });
        fillPromises.push(promise);
    }
    
    // 等待所有區域處理完成
    Promise.all(fillPromises).then(results => {
        const successCount = results.filter(success => success).length;
        console.log(`🎉 所有區域處理完成！成功填入 ${successCount}/${areas.length} 個區域`);
        console.log(`📊 詳細處理結果:`);
        results.forEach((success, index) => {
            console.log(`  區域 ${index + 1} (${areas[index].name}): ${success ? '✅ 成功' : '❌ 失敗'}`);
        });
        
        // 檢查最終表單狀態
        setTimeout(() => {
            const finalForms = document.querySelectorAll('.inline-related:not(.empty-form)');
            console.log(`🔍 最終檢查 - 找到 ${finalForms.length} 個表單:`);
            finalForms.forEach((form, index) => {
                const nameField = form.querySelector('[id$="-name"]');
                const actionTypeField = form.querySelector('[id$="-action_type"]');
                const xField = form.querySelector('[id$="-x"]');
                const yField = form.querySelector('[id$="-y"]');
                
                console.log(`  表單 ${index}: 名稱="${nameField ? nameField.value : 'N/A'}", 類型="${actionTypeField ? actionTypeField.value : 'N/A'}", 座標=(${xField ? xField.value : 'N/A'},${yField ? yField.value : 'N/A'})`);
            });
        }, 500);
        
        showRichMenuUrlNotification(`✅ 已載入 ${successCount} 個互動區域`, 'success');
        isLoadingAreas = false;
    }).catch(error => {
        console.error('❌ Promise.all 失敗:', error);
        isLoadingAreas = false;
    });
}

function fillAreaFormDirect(area, index, form) {
    try {
        console.log(`🔄 直接填入區域 ${index + 1}: ${area.name} (${area.action_type})`);
        console.log(`📋 目標表單:`, form);
        
        // 找到所有欄位
        const fields = {
            name: form.querySelector('[id$="-name"]'),
            actionType: form.querySelector('[id$="-action_type"]'),
            x: form.querySelector('[id$="-x"]'),
            y: form.querySelector('[id$="-y"]'),
            width: form.querySelector('[id$="-width"]'),
            height: form.querySelector('[id$="-height"]'),
            actionData: form.querySelector('[id$="-action_data"]'),
            actionText: form.querySelector('[id$="-action_text"]'),
            actionUri: form.querySelector('[id$="-action_uri"]'),
            sortOrder: form.querySelector('[id$="-sort_order"]')
        };
        
        // 檢查欄位是否找到
        console.log(`🔍 欄位檢查:`, {
            name: !!fields.name,
            actionType: !!fields.actionType,
            x: !!fields.x,
            y: !!fields.y,
            width: !!fields.width,
            height: !!fields.height,
            actionData: !!fields.actionData,
            actionText: !!fields.actionText,
            actionUri: !!fields.actionUri,
            sortOrder: !!fields.sortOrder
        });
        
        // 如果關鍵欄位沒找到，記錄詳細信息
        if (!fields.name || !fields.actionType) {
            console.error(`❌ 關鍵欄位缺失 - name: ${!!fields.name}, actionType: ${!!fields.actionType}`);
            console.log('🔍 表單 HTML:', form.outerHTML.substring(0, 500) + '...');
            console.log('🔍 表單中的所有 input:', form.querySelectorAll('input, select'));
            return false;
        }
        
        // 填入基本資料並記錄每個步驟
        console.log(`📝 填入名稱: ${area.name}`);
        fields.name.value = area.name || `區域 ${index + 1}`;
        
        console.log(`📝 填入動作類型: ${area.action_type}`);
        fields.actionType.value = area.action_type || 'message';
        
        console.log(`📝 填入座標: (${area.x}, ${area.y})`);
        if (fields.x) fields.x.value = area.x || 0;
        if (fields.y) fields.y.value = area.y || 0;
        
        console.log(`📝 填入尺寸: ${area.width} x ${area.height}`);
        if (fields.width) fields.width.value = area.width || 100;
        if (fields.height) fields.height.value = area.height || 100;
        
        if (fields.sortOrder) {
            console.log(`📝 填入排序: ${index + 1}`);
            fields.sortOrder.value = area.sort_order || index + 1;
        }
        
        // 根據動作類型填入相應資料
        if (area.action_type === 'uri' && area.action_uri) {
            if (fields.actionUri) {
                console.log(`📝 填入目標網址: ${area.action_uri}`);
                fields.actionUri.value = area.action_uri;
            } else {
                console.warn(`⚠️ 找不到 actionUri 欄位`);
            }
        } else if (area.action_type === 'message' && area.action_text) {
            if (fields.actionText) {
                console.log(`📝 填入訊息文字: ${area.action_text}`);
                fields.actionText.value = area.action_text;
            } else {
                console.warn(`⚠️ 找不到 actionText 欄位`);
            }
        } else if (area.action_type === 'postback' && area.action_data) {
            if (fields.actionData) {
                console.log(`📝 填入 Postback 資料: ${area.action_data}`);
                fields.actionData.value = area.action_data;
            } else {
                console.warn(`⚠️ 找不到 actionData 欄位`);
            }
        }
        
        console.log(`✅ 成功填入區域 ${index + 1}: ${area.name} - ${area.action_type} (${area.x},${area.y},${area.width},${area.height})`);
        
        // 驗證填入結果
        console.log(`🔍 填入後驗證:`, {
            name: fields.name.value,
            actionType: fields.actionType.value,
            x: fields.x ? fields.x.value : 'N/A',
            y: fields.y ? fields.y.value : 'N/A',
            width: fields.width ? fields.width.value : 'N/A',
            height: fields.height ? fields.height.value : 'N/A'
        });
        
        return true;
        
    } catch (error) {
        console.error(`❌ 填入區域 ${index + 1} 失敗:`, error);
        console.error('錯誤詳情:', error.stack);
        return false;
    }
}

function loadAreasSequentially(areas, index, retryCount = 0) {
    const maxRetries = 3;
    
    if (index >= areas.length) {
        console.log('✅ 所有區域載入完成');
        showRichMenuUrlNotification(`✅ 已載入 ${areas.length} 個互動區域`, 'success');
        isLoadingAreas = false; // 重置載入狀態
        return;
    }
    
    const area = areas[index];
    console.log(`🔄 載入區域 ${index + 1}/${areas.length}:`, area.name, `(${area.action_type})`);
    
    // 檢查當前表單數量
    const currentForms = document.querySelectorAll('.inline-related:not(.empty-form)');
    console.log(`📋 當前表單數量: ${currentForms.length}, 需要: ${index + 1}`);
    
    if (currentForms.length <= index) {
        // 需要新增表單，但要防止無限循環
        if (retryCount >= maxRetries) {
            console.error(`❌ 創建表單 ${index + 1} 達到最大重試次數，跳過此區域`);
            // 跳過這個區域，繼續下一個
            if (index + 1 >= areas.length) {
                console.log('✅ 所有區域處理完成（部分跳過）');
                isLoadingAreas = false; // 重置載入狀態
                showRichMenuUrlNotification(`⚠️ 載入完成，但有 ${index + 1 - (areas.length - 1)} 個區域跳過`, 'warning');
                return;
            }
            setTimeout(() => {
                loadAreasSequentially(areas, index + 1, 0);
            }, 100);
            return;
        }
        
        const addButton = document.querySelector('.add-row a');
        if (addButton) {
            console.log(`➕ 點擊新增按鈕創建表單 ${index + 1} (重試 ${retryCount + 1}/${maxRetries})`);
            addButton.click();
            
            // 等待並檢查是否成功創建了表單
            setTimeout(() => {
                const newForms = document.querySelectorAll('.inline-related:not(.empty-form)');
                console.log(`📋 新增後表單數量: ${newForms.length}`);
                
                if (newForms.length > currentForms.length) {
                    // 成功創建了新表單，重新嘗試載入
                    console.log(`✅ 成功創建新表單，重新載入區域 ${index + 1}`);
                    loadAreasSequentially(areas, index, 0);
                } else {
                    // 沒有成功創建新表單，增加重試計數
                    console.log(`⚠️ 表單創建可能失敗，重試 ${retryCount + 1}`);
                    loadAreasSequentially(areas, index, retryCount + 1);
                }
            }, 600);
            return;
        } else {
            console.error('❌ 找不到新增區域按鈕');
            return;
        }
    }
    
    // 現在有足夠的表單，填入資料
    const targetForm = currentForms[index];
    console.log(`✅ 使用表單 ${index} 填入區域資料`);
    
    const success = fillAreaForm(area, index, targetForm);
    
    if (success) {
        // 成功填入後，繼續下一個區域
        setTimeout(() => {
            loadAreasSequentially(areas, index + 1, 0);
        }, 150);
    } else {
        console.error(`❌ 填入區域 ${index + 1} 失敗`);
        // 即使失敗也繼續下一個
        setTimeout(() => {
            loadAreasSequentially(areas, index + 1, 0);
        }, 150);
    }
}

function clearExistingAreas() {
    console.log('🧹 清除現有的互動區域...');
    
    // 找到所有現有的互動區域表單（排除空表單模板）
    const areaForms = document.querySelectorAll('.inline-related:not(.empty-form)');
    console.log(`📋 找到 ${areaForms.length} 個現有區域表單`);
    
    areaForms.forEach((form, index) => {
        // 如果有刪除按鈕，點擊它
        const deleteButton = form.querySelector('.inline-deletelink');
        if (deleteButton) {
            console.log(`🗑️ 刪除區域表單 ${index + 1}`);
            deleteButton.click();
        } else {
            // 如果沒有刪除按鈕，嘗試標記為刪除
            const deleteField = form.querySelector('[id$="-DELETE"]');
            if (deleteField) {
                deleteField.checked = true;
                console.log(`☑️ 標記區域表單 ${index + 1} 為刪除`);
            }
        }
    });
    
    console.log('✅ 現有區域清除完成');
}

function addAreaFromTemplate(area, index) {
    // 點擊「新增另一個 Rich Menu 互動區域」按鈕
    const addButton = document.querySelector('.add-row a');
    if (addButton) {
        addButton.click();
        
        // 等待新表單載入後填入資料，使用更長的延遲和遞迴檢查
        setTimeout(() => {
            fillAreaFormWithRetry(area, index, 0);
        }, 200);
    }
}

function fillAreaFormWithRetry(area, index, retryCount) {
    const maxRetries = 10;
    
    // 找到所有區域表單
    const areaForms = document.querySelectorAll('.inline-related:not(.empty-form)');
    const targetForm = areaForms[index];
    
    if (targetForm) {
        fillAreaForm(area, index, targetForm);
    } else if (retryCount < maxRetries) {
        // 如果還沒找到對應的表單，繼續重試
        setTimeout(() => {
            fillAreaFormWithRetry(area, index, retryCount + 1);
        }, 100);
    } else {
        console.error(`❌ 無法找到區域表單 ${index + 1}`);
    }
}

function fillAreaForm(area, index, targetForm = null) {
    // 使用指定的表單，或找到最新的區域表單
    let formToFill;
    if (targetForm) {
        formToFill = targetForm;
        console.log(`📝 使用指定表單填入區域 ${index + 1}`);
    } else {
        const areaForms = document.querySelectorAll('.inline-related:not(.empty-form)');
        formToFill = areaForms[areaForms.length - 1];
        console.log(`📝 使用最後一個表單填入區域 ${index + 1}`);
    }
    
    if (!formToFill) {
        console.error(`❌ 找不到要填入的表單 (區域 ${index + 1})`);
        return false;
    }
    
    // 找到所有欄位
    const nameField = formToFill.querySelector('[id$="-name"]');
    const actionTypeField = formToFill.querySelector('[id$="-action_type"]');
    const xField = formToFill.querySelector('[id$="-x"]');
    const yField = formToFill.querySelector('[id$="-y"]');
    const widthField = formToFill.querySelector('[id$="-width"]');
    const heightField = formToFill.querySelector('[id$="-height"]');
    const actionDataField = formToFill.querySelector('[id$="-action_data"]');
    const actionTextField = formToFill.querySelector('[id$="-action_text"]');
    const actionUriField = formToFill.querySelector('[id$="-action_uri"]');
    const sortOrderField = formToFill.querySelector('[id$="-sort_order"]');
    
    console.log(`🔍 找到的欄位:`, {
        name: !!nameField,
        actionType: !!actionTypeField,
        x: !!xField,
        y: !!yField,
        width: !!widthField,
        height: !!heightField,
        actionData: !!actionDataField,
        actionText: !!actionTextField,
        actionUri: !!actionUriField,
        sortOrder: !!sortOrderField
    });
    
    // 填入資料
    try {
        if (nameField) {
            nameField.value = area.name || `區域 ${index + 1}`;
            console.log(`✅ 設定名稱: ${nameField.value}`);
        }
        
        if (actionTypeField) {
            actionTypeField.value = area.action_type || 'message';
            console.log(`✅ 設定動作類型: ${actionTypeField.value}`);
        }
        
        if (xField) {
            xField.value = area.x || 0;
            console.log(`✅ 設定 X 座標: ${xField.value}`);
        }
        
        if (yField) {
            yField.value = area.y || 0;
            console.log(`✅ 設定 Y 座標: ${yField.value}`);
        }
        
        if (widthField) {
            widthField.value = area.width || 100;
            console.log(`✅ 設定寬度: ${widthField.value}`);
        }
        
        if (heightField) {
            heightField.value = area.height || 100;
            console.log(`✅ 設定高度: ${heightField.value}`);
        }
        
        if (actionDataField && area.action_data) {
            actionDataField.value = area.action_data;
            console.log(`✅ 設定 Postback 資料: ${actionDataField.value}`);
        }
        
        if (actionTextField && area.action_text) {
            actionTextField.value = area.action_text;
            console.log(`✅ 設定訊息文字: ${actionTextField.value}`);
        }
        
        if (actionUriField && area.action_uri) {
            actionUriField.value = area.action_uri;
            console.log(`✅ 設定目標網址: ${actionUriField.value}`);
        }
        
        if (sortOrderField) {
            sortOrderField.value = area.sort_order || index + 1;
            console.log(`✅ 設定排序: ${sortOrderField.value}`);
        }
        
        console.log(`🎉 成功填入區域 ${index + 1}: ${area.name}`);
        return true;
        
    } catch (error) {
        console.error(`❌ 填入區域 ${index + 1} 時發生錯誤:`, error);
        return false;
    }
}

function addRealTemplatePreview(templateId, templateUrl) {
    // 移除舊的預覽
    const oldPreview = document.getElementById('rich-menu-image-preview');
    if (oldPreview) {
        oldPreview.remove();
    }
    
    // 建立預覽容器
    const previewContainer = document.createElement('div');
    previewContainer.id = 'rich-menu-image-preview';
    previewContainer.style.cssText = `
        margin-top: 15px;
        padding: 15px;
        background: #f8f9fa;
        border: 1px solid #dee2e6;
        border-radius: 5px;
    `;
    
    previewContainer.innerHTML = `
        <h5 style="margin-top: 0; color: #495057;">🖼️ 選擇的範本預覽</h5>
        <div style="display: grid; grid-template-columns: 200px 1fr; gap: 15px; align-items: start;">
            <div>
                <img src="${templateUrl}" 
                     style="width: 100%; height: auto; border: 1px solid #ddd; border-radius: 4px;" 
                     alt="範本預覽">
            </div>
            <div>
                <p style="margin: 0 0 8px 0; font-size: 14px;"><strong>範本資訊：</strong></p>
                <ul style="margin: 0; padding-left: 20px; font-size: 13px; color: #666;">
                    <li>範本 ID：${templateId}</li>
                    <li>圖片來源：資料庫範本</li>
                    <li>圖片品質：高解析度</li>
                    <li>符合 LINE 規範：✅</li>
                </ul>
                <p style="margin: 10px 0 0 0; font-size: 13px; color: #666;">
                    <strong>圖片網址：</strong><br>
                    <code style="background: #e9ecef; padding: 2px 4px; border-radius: 3px; font-size: 11px; word-break: break-all;">
                        ${templateUrl}
                    </code>
                </p>
                <div style="margin-top: 10px;">
                    <button type="button" onclick="loadToVisualEditor('${templateUrl}')" 
                            style="background: #007bff; color: white; border: none; padding: 6px 12px; border-radius: 3px; cursor: pointer; font-size: 12px; margin-right: 10px;">
                        🎨 載入到視覺編輯器
                    </button>
                    <button type="button" onclick="window.open('${templateUrl}', '_blank')" 
                            style="background: #28a745; color: white; border: none; padding: 6px 12px; border-radius: 3px; cursor: pointer; font-size: 12px;">
                        👀 查看原圖
                    </button>
                </div>
            </div>
        </div>
    `;
    
    // 插入預覽到適當位置
    const urlField = document.getElementById('id_menu_image_url');
    if (urlField && urlField.parentNode) {
        urlField.parentNode.appendChild(previewContainer);
    }
}

function loadToVisualEditor(imageUrl) {
    // 觸發視覺編輯器載入圖片
    if (typeof loadImageToCanvas === 'function') {
        loadImageToCanvas(imageUrl, '範本圖片');
        showRichMenuUrlNotification('🎨 已載入到視覺編輯器', 'success');
    } else {
        console.log('視覺編輯器尚未載入');
    }
}

function getCsrfToken() {
    // 獲取 CSRF Token
    const csrfInput = document.querySelector('input[name="csrfmiddlewaretoken"]');
    return csrfInput ? csrfInput.value : '';
}

// 工具函數：移除字串右邊的字符
String.prototype.rstrip = function(chars) {
    let regex = chars ? new RegExp('[' + chars + ']+$') : /\s+$/;
    return this.replace(regex, '');
};
