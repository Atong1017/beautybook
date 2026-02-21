/**
 * Rich Menu Template 視覺化編輯器
 * 專為範本庫設計的完整編輯器，包含圖片和互動區域
 */

document.addEventListener('DOMContentLoaded', function() {
    // 只在 Rich Menu Template 編輯頁面執行
    if (window.location.pathname.includes('richmenutemplate') && 
        (window.location.pathname.includes('/add/') || window.location.pathname.includes('/change/'))) {
        console.log('🎨 Rich Menu Template 視覺化編輯器載入');
        setTimeout(initTemplateVisualEditor, 800); // 等待其他腳本載入
    }
});

let templateCurrentImage = null;
let templateCurrentWidth = 2500;
let templateCurrentHeight = 1686;
let templateAreas = [];
let templateSelectedAreaIndex = -1;

function initTemplateVisualEditor() {
    createTemplateVisualEditor();
    bindTemplateEditorEvents();
    loadExistingTemplateAreas();
}

function createTemplateVisualEditor() {
    // 找到內嵌表格容器
    const inlineGroup = document.querySelector('.inline-group');
    if (!inlineGroup) {
        console.log('❌ 找不到內嵌表格容器');
        return;
    }
    
    // 建立範本視覺化編輯器容器
    const editorContainer = document.createElement('div');
    editorContainer.id = 'template-visual-editor';
    editorContainer.style.cssText = `
        background: #ffffff;
        border: 2px solid #28a745;
        border-radius: 10px;
        padding: 20px;
        margin-bottom: 20px;
        box-shadow: 0 4px 12px rgba(40,167,69,0.15);
    `;
    
    editorContainer.innerHTML = `
        <div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 20px;">
            <h3 style="margin: 0; color: #28a745; font-size: 18px;">
                🎨 範本視覺化編輯器
            </h3>
            <div>
                <button type="button" id="template-load-image-btn" 
                        style="background: #007bff; color: white; border: none; padding: 8px 16px; border-radius: 4px; cursor: pointer; margin-right: 10px;">
                    📷 載入範本圖片
                </button>
                <button type="button" id="template-add-area-btn" 
                        style="background: #28a745; color: white; border: none; padding: 8px 16px; border-radius: 4px; cursor: pointer; margin-right: 10px;">
                    ➕ 新增區域
                </button>
                <button type="button" id="template-sync-areas-btn" 
                        style="background: #17a2b8; color: white; border: none; padding: 8px 16px; border-radius: 4px; cursor: pointer;">
                    🔄 同步到表格
                </button>
            </div>
        </div>
        
        <div style="display: grid; grid-template-columns: 1fr 300px; gap: 20px;">
            <!-- 左側：視覺化編輯區域 -->
            <div id="template-visual-canvas" style="background: #f8f9fa; border: 1px solid #dee2e6; border-radius: 8px; position: relative; overflow: hidden;">
                <div id="template-preview-container" style="position: relative; margin: 0 auto;">
                    <img id="template-preview-image" style="width: 100%; height: auto; display: block;" alt="範本預覽">
                    <div id="template-areas-overlay" style="position: absolute; top: 0; left: 0; width: 100%; height: 100%;"></div>
                </div>
                <div id="template-canvas-info" style="padding: 10px; background: #e9ecef; font-size: 12px; color: #666;">
                    📐 範本資訊：載入中...
                </div>
            </div>
            
            <!-- 右側：範本控制面板 -->
            <div id="template-control-panel" style="background: #f8f9fa; border: 1px solid #dee2e6; border-radius: 8px; padding: 15px;">
                <h4 style="margin-top: 0; color: #495057;">🎛️ 範本控制面板</h4>
                
                <!-- 範本資訊 -->
                <div class="template-control-section" style="margin-bottom: 20px; padding-bottom: 15px; border-bottom: 1px solid #dee2e6;">
                    <h5 style="color: #6c757d; margin-bottom: 10px;">📋 範本資訊</h5>
                    <div id="template-info" style="font-size: 12px; color: #666;">
                        尚未載入範本圖片
                    </div>
                </div>
                
                <!-- 選中區域控制 -->
                <div class="template-control-section" style="margin-bottom: 20px; padding-bottom: 15px; border-bottom: 1px solid #dee2e6;">
                    <h5 style="color: #6c757d; margin-bottom: 10px;">📍 選中區域</h5>
                    <div id="template-selected-area-info" style="font-size: 13px; color: #666; min-height: 60px;">
                        點擊區域進行編輯
                    </div>
                    <div id="template-area-controls" style="display: none;">
                        <input type="text" id="template-area-name-input" placeholder="區域名稱" 
                               style="width: 100%; padding: 4px 8px; border: 1px solid #ccc; border-radius: 3px; margin-bottom: 8px;">
                        <select id="template-area-action-type" style="width: 100%; padding: 4px 8px; border: 1px solid #ccc; border-radius: 3px; margin-bottom: 8px;">
                            <option value="message">發送訊息</option>
                            <option value="uri">開啟網址</option>
                            <option value="postback">Postback</option>
                        </select>
                        <input type="text" id="template-area-action-value" placeholder="動作內容" 
                               style="width: 100%; padding: 4px 8px; border: 1px solid #ccc; border-radius: 3px; margin-bottom: 8px;">
                        <div style="display: flex; gap: 5px;">
                            <button type="button" id="template-update-area-btn" 
                                    style="background: #28a745; color: white; border: none; padding: 4px 8px; border-radius: 3px; cursor: pointer; flex: 1; font-size: 12px;">
                                ✅ 更新
                            </button>
                            <button type="button" id="template-delete-area-btn" 
                                    style="background: #dc3545; color: white; border: none; padding: 4px 8px; border-radius: 3px; cursor: pointer; flex: 1; font-size: 12px;">
                                🗑️ 刪除
                            </button>
                        </div>
                    </div>
                </div>
                
                <!-- 快速佈局 -->
                <div class="template-control-section">
                    <h5 style="color: #6c757d; margin-bottom: 10px;">⚡ 快速佈局</h5>
                    <div style="display: grid; grid-template-columns: 1fr 1fr; gap: 8px;">
                        <button type="button" class="template-quick-layout-btn" data-layout="2x2">2×2</button>
                        <button type="button" class="template-quick-layout-btn" data-layout="2x1">2×1</button>
                        <button type="button" class="template-quick-layout-btn" data-layout="1x2">1×2</button>
                        <button type="button" class="template-quick-layout-btn" data-layout="3x1">3×1</button>
                    </div>
                </div>
            </div>
        </div>
        
        <!-- 座標顯示 -->
        <div id="template-coordinates-display" style="margin-top: 15px; padding: 10px; background: #e9ecef; border-radius: 5px; font-family: monospace; font-size: 12px;">
            🎯 滑鼠座標：(0, 0) | 選中區域：無
        </div>
    `;
    
    // 插入到內嵌表格前
    inlineGroup.parentNode.insertBefore(editorContainer, inlineGroup);
    
    // 添加樣式
    addTemplateVisualEditorStyles();
}

function addTemplateVisualEditorStyles() {
    if (document.getElementById('template-visual-editor-styles')) return;
    
    const style = document.createElement('style');
    style.id = 'template-visual-editor-styles';
    style.textContent = `
        .template-area-overlay {
            position: absolute;
            border: 2px solid #28a745;
            background: rgba(40, 167, 69, 0.2);
            cursor: move;
            user-select: none;
            box-sizing: border-box;
        }
        
        .template-area-overlay.selected {
            border-color: #dc3545;
            background: rgba(220, 53, 69, 0.3);
            z-index: 10;
        }
        
        .template-area-overlay:hover {
            border-color: #ffc107;
            background: rgba(255, 193, 7, 0.3);
        }
        
        .template-area-label {
            position: absolute;
            top: 2px;
            left: 2px;
            background: rgba(0, 0, 0, 0.8);
            color: white;
            padding: 2px 6px;
            border-radius: 3px;
            font-size: 10px;
            font-weight: bold;
            pointer-events: none;
        }
        
        .template-resize-handle {
            position: absolute;
            width: 8px;
            height: 8px;
            background: #28a745;
            border: 1px solid white;
            border-radius: 50%;
        }
        
        .template-resize-handle.nw { top: -4px; left: -4px; cursor: nw-resize; }
        .template-resize-handle.ne { top: -4px; right: -4px; cursor: ne-resize; }
        .template-resize-handle.sw { bottom: -4px; left: -4px; cursor: sw-resize; }
        .template-resize-handle.se { bottom: -4px; right: -4px; cursor: se-resize; }
        
        .template-quick-layout-btn {
            background: #6c757d;
            color: white;
            border: none;
            padding: 6px 8px;
            border-radius: 3px;
            cursor: pointer;
            font-size: 11px;
            transition: background-color 0.2s;
        }
        
        .template-quick-layout-btn:hover {
            background: #5a6268;
        }
        
        #template-preview-container {
            max-width: 500px;
            box-shadow: 0 2px 8px rgba(0,0,0,0.1);
        }
    `;
    document.head.appendChild(style);
}

function bindTemplateEditorEvents() {
    // 載入圖片按鈕
    document.getElementById('template-load-image-btn').addEventListener('click', loadCurrentTemplateImage);
    
    // 新增區域按鈕
    document.getElementById('template-add-area-btn').addEventListener('click', addNewTemplateArea);
    
    // 同步到表格按鈕
    document.getElementById('template-sync-areas-btn').addEventListener('click', syncTemplateAreasToForm);
    
    // 快速佈局按鈕
    document.querySelectorAll('.template-quick-layout-btn').forEach(btn => {
        btn.addEventListener('click', function() {
            applyTemplateQuickLayout(this.getAttribute('data-layout'));
        });
    });
    
    // 區域控制按鈕
    document.getElementById('template-update-area-btn').addEventListener('click', updateSelectedTemplateArea);
    document.getElementById('template-delete-area-btn').addEventListener('click', deleteSelectedTemplateArea);
    
    // 畫布滑鼠事件
    const canvas = document.getElementById('template-visual-canvas');
    if (canvas) {
        canvas.addEventListener('mousemove', updateTemplateMouseCoordinates);
    }
}

function loadCurrentTemplateImage() {
    const imageField = document.getElementById('id_template_image');
    const urlField = document.getElementById('id_template_image_url');
    const previewImage = document.getElementById('template-preview-image');
    
    let imageUrl = '';
    
    // 優先使用上傳的圖片
    if (imageField && imageField.files && imageField.files.length > 0) {
        const file = imageField.files[0];
        const reader = new FileReader();
        reader.onload = function(e) {
            imageUrl = e.target.result;
            loadTemplateImageToCanvas(imageUrl, file.name);
        };
        reader.readAsDataURL(file);
        return;
    }
    
    // 使用網址圖片
    if (urlField && urlField.value) {
        imageUrl = urlField.value;
        loadTemplateImageToCanvas(imageUrl, 'URL 圖片');
        return;
    }
    
    alert('⚠️ 請先選擇範本圖片或填入圖片網址');
}

function loadTemplateImageToCanvas(imageUrl, imageName) {
    const previewImage = document.getElementById('template-preview-image');
    const canvasInfo = document.getElementById('template-canvas-info');
    const imageInfo = document.getElementById('template-info');
    
    // 獲取尺寸設定
    const sizeTypeField = document.getElementById('id_size_type');
    if (sizeTypeField && sizeTypeField.value === 'half') {
        templateCurrentHeight = 843;
    } else {
        templateCurrentHeight = 1686;
    }
    
    previewImage.onload = function() {
        templateCurrentImage = imageUrl;
        
        // 更新畫布資訊
        const displayWidth = this.offsetWidth;
        const displayHeight = this.offsetHeight;
        const scale = displayWidth / templateCurrentWidth;
        
        canvasInfo.innerHTML = `
            📐 範本尺寸：${templateCurrentWidth} x ${templateCurrentHeight} px | 
            📱 顯示尺寸：${displayWidth} x ${displayHeight} px | 
            🔍 縮放比例：${(scale * 100).toFixed(1)}%
        `;
        
        imageInfo.innerHTML = `
            ✅ 已載入：${imageName}<br>
            📏 尺寸：${templateCurrentWidth} x ${templateCurrentHeight}<br>
            🎨 範本編輯模式已啟用
        `;
        
        // 重新渲染區域
        renderTemplateAreas();
        
        console.log('✅ 範本圖片載入成功，開始視覺化編輯');
    };
    
    previewImage.onerror = function() {
        alert('❌ 圖片載入失敗，請檢查網址是否正確');
        imageInfo.innerHTML = '❌ 圖片載入失敗';
    };
    
    previewImage.src = imageUrl;
}

function addNewTemplateArea() {
    const newArea = {
        id: Date.now(),
        name: `區域 ${templateAreas.length + 1}`,
        x: 100,
        y: 100,
        width: 400,
        height: 300,
        action_type: 'message',
        action_value: '點擊了新區域'
    };
    
    templateAreas.push(newArea);
    renderTemplateAreas();
    selectTemplateArea(templateAreas.length - 1);
    
    console.log('➕ 新增範本區域:', newArea);
}

function renderTemplateAreas() {
    const overlay = document.getElementById('template-areas-overlay');
    const previewImage = document.getElementById('template-preview-image');
    
    if (!overlay || !previewImage || !templateCurrentImage) return;
    
    // 清除現有區域
    overlay.innerHTML = '';
    
    // 計算縮放比例
    const displayWidth = previewImage.offsetWidth;
    const scale = displayWidth / templateCurrentWidth;
    
    // 渲染每個區域
    templateAreas.forEach((area, index) => {
        const areaDiv = document.createElement('div');
        areaDiv.className = 'template-area-overlay';
        areaDiv.setAttribute('data-area-index', index);
        
        if (index === templateSelectedAreaIndex) {
            areaDiv.classList.add('selected');
        }
        
        // 計算顯示位置和尺寸
        const displayX = area.x * scale;
        const displayY = area.y * scale;
        const displayAreaWidth = area.width * scale;
        const displayAreaHeight = area.height * scale;
        
        areaDiv.style.cssText = `
            left: ${displayX}px;
            top: ${displayY}px;
            width: ${displayAreaWidth}px;
            height: ${displayAreaHeight}px;
        `;
        
        // 添加標籤
        const label = document.createElement('div');
        label.className = 'template-area-label';
        label.textContent = `${index + 1}. ${area.name}`;
        areaDiv.appendChild(label);
        
        // 如果是選中的區域，添加調整控制點
        if (index === templateSelectedAreaIndex) {
            ['nw', 'ne', 'sw', 'se'].forEach(direction => {
                const handle = document.createElement('div');
                handle.className = `template-resize-handle ${direction}`;
                handle.setAttribute('data-direction', direction);
                areaDiv.appendChild(handle);
            });
        }
        
        // 綁定事件
        areaDiv.addEventListener('click', (e) => {
            e.stopPropagation();
            selectTemplateArea(index);
        });
        
        overlay.appendChild(areaDiv);
    });
}

function selectTemplateArea(index) {
    templateSelectedAreaIndex = index;
    renderTemplateAreas();
    updateSelectedTemplateAreaInfo();
    
    if (index >= 0 && index < templateAreas.length) {
        console.log('🎯 選中範本區域:', templateAreas[index]);
    }
}

function updateSelectedTemplateAreaInfo() {
    const infoDiv = document.getElementById('template-selected-area-info');
    const controlsDiv = document.getElementById('template-area-controls');
    
    if (templateSelectedAreaIndex >= 0 && templateSelectedAreaIndex < templateAreas.length) {
        const area = templateAreas[templateSelectedAreaIndex];
        
        infoDiv.innerHTML = `
            <strong>${area.name}</strong><br>
            📍 座標：(${area.x}, ${area.y})<br>
            📏 尺寸：${area.width} x ${area.height}<br>
            🎯 動作：${area.action_type} - ${area.action_value}
        `;
        
        // 填入控制項
        document.getElementById('template-area-name-input').value = area.name;
        document.getElementById('template-area-action-type').value = area.action_type;
        document.getElementById('template-area-action-value').value = area.action_value;
        
        controlsDiv.style.display = 'block';
    } else {
        infoDiv.innerHTML = '點擊區域進行編輯';
        controlsDiv.style.display = 'none';
    }
}

function updateSelectedTemplateArea() {
    if (templateSelectedAreaIndex < 0 || templateSelectedAreaIndex >= templateAreas.length) return;
    
    const area = templateAreas[templateSelectedAreaIndex];
    area.name = document.getElementById('template-area-name-input').value || area.name;
    area.action_type = document.getElementById('template-area-action-type').value;
    area.action_value = document.getElementById('template-area-action-value').value || area.action_value;
    
    renderTemplateAreas();
    updateSelectedTemplateAreaInfo();
    
    console.log('✅ 更新範本區域:', area);
}

function deleteSelectedTemplateArea() {
    if (templateSelectedAreaIndex < 0 || templateSelectedAreaIndex >= templateAreas.length) return;
    
    const area = templateAreas[templateSelectedAreaIndex];
    if (confirm(`確定要刪除區域「${area.name}」嗎？`)) {
        templateAreas.splice(templateSelectedAreaIndex, 1);
        templateSelectedAreaIndex = -1;
        renderTemplateAreas();
        updateSelectedTemplateAreaInfo();
        
        console.log('🗑️ 刪除範本區域:', area);
    }
}

function applyTemplateQuickLayout(layout) {
    if (!templateCurrentImage) {
        alert('⚠️ 請先載入範本圖片');
        return;
    }
    
    templateAreas = [];
    
    switch (layout) {
        case '2x2':
            templateAreas = [
                { id: 1, name: '左上功能', x: 0, y: 0, width: templateCurrentWidth/2, height: templateCurrentHeight/2, action_type: 'message', action_value: '點擊左上' },
                { id: 2, name: '右上功能', x: templateCurrentWidth/2, y: 0, width: templateCurrentWidth/2, height: templateCurrentHeight/2, action_type: 'message', action_value: '點擊右上' },
                { id: 3, name: '左下功能', x: 0, y: templateCurrentHeight/2, width: templateCurrentWidth/2, height: templateCurrentHeight/2, action_type: 'message', action_value: '點擊左下' },
                { id: 4, name: '右下功能', x: templateCurrentWidth/2, y: templateCurrentHeight/2, width: templateCurrentWidth/2, height: templateCurrentHeight/2, action_type: 'message', action_value: '點擊右下' }
            ];
            break;
        case '2x1':
            templateAreas = [
                { id: 1, name: '左側功能', x: 0, y: 0, width: templateCurrentWidth/2, height: templateCurrentHeight, action_type: 'message', action_value: '點擊左側' },
                { id: 2, name: '右側功能', x: templateCurrentWidth/2, y: 0, width: templateCurrentWidth/2, height: templateCurrentHeight, action_type: 'message', action_value: '點擊右側' }
            ];
            break;
        case '1x2':
            templateAreas = [
                { id: 1, name: '上方功能', x: 0, y: 0, width: templateCurrentWidth, height: templateCurrentHeight/2, action_type: 'message', action_value: '點擊上方' },
                { id: 2, name: '下方功能', x: 0, y: templateCurrentHeight/2, width: templateCurrentWidth, height: templateCurrentHeight/2, action_type: 'message', action_value: '點擊下方' }
            ];
            break;
        case '3x1':
            templateAreas = [
                { id: 1, name: '左側功能', x: 0, y: 0, width: templateCurrentWidth/3, height: templateCurrentHeight, action_type: 'message', action_value: '點擊左側' },
                { id: 2, name: '中間功能', x: templateCurrentWidth/3, y: 0, width: templateCurrentWidth/3, height: templateCurrentHeight, action_type: 'message', action_value: '點擊中間' },
                { id: 3, name: '右側功能', x: templateCurrentWidth*2/3, y: 0, width: templateCurrentWidth/3, height: templateCurrentHeight, action_type: 'message', action_value: '點擊右側' }
            ];
            break;
    }
    
    templateSelectedAreaIndex = -1;
    renderTemplateAreas();
    updateSelectedTemplateAreaInfo();
    
    console.log(`⚡ 套用範本快速佈局: ${layout}，建立了 ${templateAreas.length} 個區域`);
}

function updateTemplateMouseCoordinates(e) {
    const previewImage = document.getElementById('template-preview-image');
    const coordDisplay = document.getElementById('template-coordinates-display');
    
    if (!previewImage || !coordDisplay) return;
    
    const rect = previewImage.getBoundingClientRect();
    const x = e.clientX - rect.left;
    const y = e.clientY - rect.top;
    
    // 轉換為實際座標
    const scale = previewImage.offsetWidth / templateCurrentWidth;
    const actualX = Math.round(x / scale);
    const actualY = Math.round(y / scale);
    
    let selectedInfo = '無';
    if (templateSelectedAreaIndex >= 0 && templateSelectedAreaIndex < templateAreas.length) {
        const area = templateAreas[templateSelectedAreaIndex];
        selectedInfo = `${area.name} (${area.x}, ${area.y}, ${area.width}x${area.height})`;
    }
    
    coordDisplay.innerHTML = `
        🎯 滑鼠座標：(${actualX}, ${actualY}) | 
        📍 選中區域：${selectedInfo} |
        🔍 縮放比例：${(scale * 100).toFixed(1)}%
    `;
}

function syncTemplateAreasToForm() {
    if (templateAreas.length === 0) {
        alert('⚠️ 沒有區域需要同步');
        return;
    }
    
    // 找到範本區域的內嵌表格
    const areaRows = document.querySelectorAll('.dynamic-richmenutemplatearea_set');
    
    // 清除現有的內容
    areaRows.forEach(row => {
        const deleteCheckbox = row.querySelector('input[name*="DELETE"]');
        if (deleteCheckbox) {
            deleteCheckbox.checked = true;
        }
    });
    
    // 確保有足夠的行
    const addButton = document.querySelector('.add-row a');
    for (let i = areaRows.length; i < templateAreas.length; i++) {
        if (addButton) {
            addButton.click();
        }
    }
    
    // 等待新行生成後填入資料
    setTimeout(() => {
        const newAreaRows = document.querySelectorAll('.dynamic-richmenutemplatearea_set');
        
        templateAreas.forEach((area, index) => {
            if (index < newAreaRows.length) {
                const row = newAreaRows[index];
                
                // 取消刪除標記
                const deleteCheckbox = row.querySelector('input[name*="DELETE"]');
                if (deleteCheckbox) {
                    deleteCheckbox.checked = false;
                }
                
                // 填入資料
                const nameField = row.querySelector('input[name*="name"]');
                const actionTypeField = row.querySelector('select[name*="action_type"]');
                const xField = row.querySelector('input[name*="x"]');
                const yField = row.querySelector('input[name*="y"]');
                const widthField = row.querySelector('input[name*="width"]');
                const heightField = row.querySelector('input[name*="height"]');
                const actionDataField = row.querySelector('input[name*="action_data"]');
                const actionTextField = row.querySelector('input[name*="action_text"]');
                const actionUriField = row.querySelector('input[name*="action_uri"]');
                const sortOrderField = row.querySelector('input[name*="sort_order"]');
                
                if (nameField) nameField.value = area.name;
                if (actionTypeField) actionTypeField.value = area.action_type;
                if (xField) xField.value = Math.round(area.x);
                if (yField) yField.value = Math.round(area.y);
                if (widthField) widthField.value = Math.round(area.width);
                if (heightField) heightField.value = Math.round(area.height);
                if (sortOrderField) sortOrderField.value = index + 1;
                
                // 根據動作類型填入對應欄位
                if (area.action_type === 'message' && actionTextField) {
                    actionTextField.value = area.action_value;
                } else if (area.action_type === 'uri' && actionUriField) {
                    actionUriField.value = area.action_value;
                } else if (area.action_type === 'postback' && actionDataField) {
                    actionDataField.value = area.action_value;
                }
            }
        });
        
        alert(`✅ 已同步 ${templateAreas.length} 個區域到表格`);
        console.log('🔄 範本區域同步完成');
        
    }, 100);
}

function loadExistingTemplateAreas() {
    // 從現有的表格載入範本區域資料
    const areaRows = document.querySelectorAll('.dynamic-richmenutemplatearea_set:not(.empty-form)');
    
    templateAreas = [];
    areaRows.forEach((row, index) => {
        const deleteCheckbox = row.querySelector('input[name*="DELETE"]');
        if (deleteCheckbox && deleteCheckbox.checked) return; // 跳過要刪除的項目
        
        const nameField = row.querySelector('input[name*="name"]');
        const actionTypeField = row.querySelector('select[name*="action_type"]');
        const xField = row.querySelector('input[name*="x"]');
        const yField = row.querySelector('input[name*="y"]');
        const widthField = row.querySelector('input[name*="width"]');
        const heightField = row.querySelector('input[name*="height"]');
        const actionDataField = row.querySelector('input[name*="action_data"]');
        const actionTextField = row.querySelector('input[name*="action_text"]');
        const actionUriField = row.querySelector('input[name*="action_uri"]');
        
        if (nameField && xField && yField && widthField && heightField) {
            const area = {
                id: Date.now() + index,
                name: nameField.value || `區域 ${index + 1}`,
                x: parseInt(xField.value) || 0,
                y: parseInt(yField.value) || 0,
                width: parseInt(widthField.value) || 100,
                height: parseInt(heightField.value) || 100,
                action_type: actionTypeField ? actionTypeField.value : 'message',
                action_value: ''
            };
            
            // 根據動作類型獲取對應的值
            if (area.action_type === 'message' && actionTextField) {
                area.action_value = actionTextField.value || '點擊區域';
            } else if (area.action_type === 'uri' && actionUriField) {
                area.action_value = actionUriField.value || 'https://example.com';
            } else if (area.action_type === 'postback' && actionDataField) {
                area.action_value = actionDataField.value || 'postback_data';
            }
            
            templateAreas.push(area);
        }
    });
    
    console.log(`📋 載入了 ${templateAreas.length} 個現有範本區域`);
    
    // 自動載入圖片
    setTimeout(loadCurrentTemplateImage, 100);
}
