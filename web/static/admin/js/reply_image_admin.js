// ReplyImage Admin 自動填入圖片 URL
(function() {
    'use strict';
    
    // 防止重複初始化
    if (window.imageAutoUrlInitialized) {
        console.log('⚠️ 圖片 URL 自動填入功能已初始化，跳過重複初始化');
        return;
    }
    
    console.log('🚀 ReplyImage Admin JS 已載入');
    
    // 等待 jQuery 和 DOM 準備完成
    function initImageAutoUrl() {
        if (window.imageAutoUrlInitialized) {
            return;
        }
        
        console.log('🔧 開始初始化圖片 URL 自動填入功能');
        window.imageAutoUrlInitialized = true;
        
        // 查找所有可能的圖片上傳欄位
        var imageFields = document.querySelectorAll('input[type="file"]');
        console.log('找到的檔案上傳欄位數量:', imageFields.length);
        
        imageFields.forEach(function(imageField, index) {
            console.log('處理檔案欄位 #' + index + ':', imageField.id || imageField.name);
            
            // 尋找對應的 URL 欄位
            var urlField = null;
            var fieldId = imageField.id;
            
            if (fieldId === 'id_image') {
                urlField = document.getElementById('id_image_url');
            } else if (fieldId === 'id_reply_image') {
                urlField = document.getElementById('id_reply_image_url');
            }
            
            if (urlField) {
                console.log('✅ 找到對應的 URL 欄位:', urlField.id);
                
                imageField.addEventListener('change', function(event) {
                    console.log('📁 檔案欄位發生變化:', event.target.id);
                    var file = event.target.files[0];
                    
                    if (file) {
                        console.log('📷 選擇的檔案:', file.name);
                        
                        // 生成預期的檔案 URL
                        var now = new Date();
                        var year = now.getFullYear();
                        var month = String(now.getMonth() + 1).padStart(2, '0');
                        
                        var folderPath = '';
                        if (fieldId === 'id_image') {
                            folderPath = 'reply_images';
                        } else if (fieldId === 'id_reply_image') {
                            folderPath = 'auto_reply_images';
                        }
                        
                        var expectedPath = '/media/' + folderPath + '/' + year + '/' + month + '/' + file.name;
                        
                        // 嘗試從後端獲取 BASE_URL，如果失敗則使用當前頁面的 origin
                        var baseUrl = window.location.origin;
                        
                        // 如果是本地環境，嘗試從 Django 設定獲取 BASE_URL
                        if (baseUrl.includes('localhost') || baseUrl.includes('127.0.0.1')) {
                            // 發送 AJAX 請求獲取 BASE_URL（可選實現）
                            // 目前先使用硬編碼，但集中在 settings.py 管理
                            fetch('/admin/get-base-url/', {
                                method: 'GET',
                                headers: {
                                    'X-Requested-With': 'XMLHttpRequest',
                                }
                            }).then(response => response.json())
                              .then(data => {
                                  if (data.base_url) {
                                      baseUrl = data.base_url;
                                      updateUrlField(baseUrl + expectedPath);
                                  }
                              }).catch(() => {
                                  // 如果 AJAX 失敗，使用預設值（應該與 settings.py 中的 DEFAULT_NGROK_URL 一致）
                                  console.log('⚠️ 無法從後端獲取 BASE_URL，使用預設值');
                                  baseUrl = 'http://localhost:8000';
                                  updateUrlField(baseUrl + expectedPath);
                              });
                            
                            console.log('🔄 檢測到本地環境，嘗試從後端獲取 BASE_URL');
                        }
                        
                        function updateUrlField(fullUrl) {
                            urlField.value = fullUrl;
                            showSuccessMessage(urlField, '✅ 圖片上傳後將自動生成網址：' + fullUrl);
                            console.log('🌐 最終生成的 URL:', fullUrl);
                        }
                        
                        var fullUrl = baseUrl + expectedPath;
                        
                        console.log('🌐 當前頁面 origin:', window.location.origin);
                        console.log('🎯 使用的 base URL:', baseUrl);
                        console.log('📁 預期檔案路徑:', expectedPath);
                        
                        console.log('🌐 生成的 URL:', fullUrl);
                        
                        // 自動填入 URL 欄位
                        urlField.value = fullUrl;
                        
                        // 顯示成功訊息
                        showSuccessMessage(urlField, '✅ 圖片上傳後將自動生成網址：' + fullUrl);
                        
                        // 創建圖片預覽
                        createImagePreview(file, imageField);
                    }
                });
            } else {
                console.log('❌ 找不到對應的 URL 欄位 for:', fieldId);
            }
        });
    }
    
    // 顯示成功訊息
    function showSuccessMessage(targetElement, message) {
        // 移除舊訊息
        var oldMessage = document.querySelector('.auto-url-message');
        if (oldMessage) {
            oldMessage.remove();
        }
        
        // 創建新訊息
        var messageDiv = document.createElement('div');
        messageDiv.className = 'auto-url-message';
        messageDiv.style.cssText = 'background-color: #d4edda; color: #155724; padding: 8px 12px; margin: 10px 0; border-radius: 4px; font-size: 13px; border: 1px solid rgba(0,0,0,0.1);';
        messageDiv.textContent = message;
        
        // 插入到目標元素後面
        targetElement.parentNode.insertBefore(messageDiv, targetElement.nextSibling);
        
        // 3秒後自動消失
        setTimeout(function() {
            if (messageDiv.parentNode) {
                messageDiv.style.transition = 'opacity 0.5s';
                messageDiv.style.opacity = '0';
                setTimeout(function() {
                    if (messageDiv.parentNode) {
                        messageDiv.remove();
                    }
                }, 500);
            }
        }, 3000);
    }
    
    // 創建圖片預覽
    function createImagePreview(file, targetElement) {
        // 移除所有舊預覽（使用更精確的選擇器）
        var fieldContainer = targetElement.closest('.form-row') || targetElement.parentNode;
        var oldPreviews = fieldContainer.querySelectorAll('.image-preview');
        oldPreviews.forEach(function(preview) {
            preview.remove();
        });
        
        var reader = new FileReader();
        reader.onload = function(e) {
            var previewDiv = document.createElement('div');
            previewDiv.className = 'image-preview';
            previewDiv.style.cssText = 'margin-top: 10px; clear: both;';
            
            var img = document.createElement('img');
            img.src = e.target.result;
            img.style.cssText = 'max-width: 200px; max-height: 150px; border: 1px solid #ddd; border-radius: 4px; display: block;';
            
            var caption = document.createElement('p');
            caption.textContent = '圖片預覽';
            caption.style.cssText = 'font-size: 12px; color: #666; margin: 5px 0 0 0;';
            
            previewDiv.appendChild(img);
            previewDiv.appendChild(caption);
            
            // 找到最佳的插入位置
            var insertTarget = targetElement.nextSibling;
            while (insertTarget && insertTarget.nodeType !== 1) {
                insertTarget = insertTarget.nextSibling;
            }
            
            if (insertTarget) {
                fieldContainer.insertBefore(previewDiv, insertTarget);
            } else {
                fieldContainer.appendChild(previewDiv);
            }
        };
        reader.readAsDataURL(file);
    }
    
    // 初始化
    if (document.readyState === 'loading') {
        document.addEventListener('DOMContentLoaded', initImageAutoUrl);
    } else {
        initImageAutoUrl();
    }
    
    // 如果有 jQuery，也監聽 jQuery ready 事件
    if (typeof $ !== 'undefined') {
        $(document).ready(initImageAutoUrl);
    }
    
})();