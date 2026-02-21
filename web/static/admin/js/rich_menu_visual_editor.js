/**
 * Rich Menu 視覺化編輯器
 * 提供拖拉式編輯、即時預覽、座標視覺化等強大功能
 */

document.addEventListener('DOMContentLoaded', function() {
    // 只在 Rich Menu 編輯頁面執行
    if (window.location.pathname.includes('richmenu') && 
        (window.location.pathname.includes('/add/') || window.location.pathname.includes('/change/'))) {
        console.log('🎨 Rich Menu 視覺化編輯器載入');
        initRichMenuVisualEditor();
    }
});

let currentMenuImage = null;
let currentMenuWidth = 2500;
let currentMenuHeight = 1686;
let areas = [];
let selectedAreaIndex = -1;
let isDragging = false;
let isResizing = false;
let dragStartX = 0;
let dragStartY = 0;
let resizeHandle = '';

function initRichMenuVisualEditor() {
    // 等待 DOM 完全載入後再初始化
    setTimeout(() => {
        createVisualEditor();
        bindEditorEvents();
        loadExistingAreas();
    }, 500);
}

function createVisualEditor() {
    // 找到適當的插入位置（在內嵌表格前）
    const inlineGroup = document.querySelector('.inline-group');
    if (!inlineGroup) {
        console.log('❌ 找不到內嵌表格容器');
        return;
    }
    
    // 建立視覺化編輯器容器
    const editorContainer = document.createElement('div');
    editorContainer.id = 'rich-menu-visual-editor';
    editorContainer.style.cssText = `
        background: #ffffff;
        border: 2px solid #007bff;
        border-radius: 10px;
        padding: 20px;
        margin-bottom: 20px;
        box-shadow: 0 4px 12px rgba(0,123,255,0.15);
    `;
    
    editorContainer.innerHTML = `
        <div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 20px;">
            <h3 style="margin: 0; color: #007bff; font-size: 18px;">
                🎨 Rich Menu 視覺化編輯器
            </h3>
            <div>
                <button type="button" id="add-area-btn" 
                        style="background: #28a745; color: white; border: none; padding: 8px 16px; border-radius: 4px; cursor: pointer; margin-right: 10px;">
                    ➕ 新增區域
                </button>
                <button type="button" id="clear-areas-btn" 
                        style="background: #dc3545; color: white; border: none; padding: 8px 16px; border-radius: 4px; cursor: pointer; margin-right: 10px;">
                    🗑️ 清除全部
                </button>
                <button type="button" id="sync-areas-btn" 
                        style="background: #17a2b8; color: white; border: none; padding: 8px 16px; border-radius: 4px; cursor: pointer;">
                    🔄 同步到表格
                </button>
            </div>
        </div>
        
        <div style="display: grid; grid-template-columns: 1fr 300px; gap: 20px;">
            <!-- 左側：視覺化編輯區域 -->
            <div id="visual-editor-canvas" style="background: #f8f9fa; border: 1px solid #dee2e6; border-radius: 8px; position: relative; overflow: hidden;">
                <div id="menu-preview-container" style="position: relative; margin: 0 auto;">
                    <img id="menu-preview-image" style="width: 100%; height: auto; display: block;" alt="Rich Menu 預覽">
                    <div id="areas-overlay" style="position: absolute; top: 0; left: 0; width: 100%; height: 100%;"></div>
                </div>
                <div id="canvas-info" style="padding: 10px; background: #e9ecef; font-size: 12px; color: #666;">
                    📐 畫布資訊：載入中...
                </div>
            </div>
            
            <!-- 右側：控制面板 -->
            <div id="editor-control-panel" style="background: #f8f9fa; border: 1px solid #dee2e6; border-radius: 8px; padding: 15px;">
                <h4 style="margin-top: 0; color: #495057;">🎛️ 控制面板</h4>
                
                <!-- 圖片控制 -->
                <div class="control-section" style="margin-bottom: 20px; padding-bottom: 15px; border-bottom: 1px solid #dee2e6;">
                    <h5 style="color: #6c757d; margin-bottom: 10px;">🖼️ 圖片設定</h5>
                    <button type="button" id="load-image-btn" 
                            style="background: #007bff; color: white; border: none; padding: 6px 12px; border-radius: 3px; cursor: pointer; width: 100%; margin-bottom: 10px;">
                        📷 載入當前圖片
                    </button>
                    <div id="image-info" style="font-size: 12px; color: #666;">
                        尚未載入圖片
                    </div>
                </div>
                
                <!-- 區域控制 -->
                <div class="control-section" style="margin-bottom: 20px; padding-bottom: 15px; border-bottom: 1px solid #dee2e6;">
                    <h5 style="color: #6c757d; margin-bottom: 10px;">📍 選中區域</h5>
                    <div id="selected-area-info" style="font-size: 13px; color: #666; min-height: 60px;">
                        點擊區域進行編輯
                    </div>
                    <div id="area-controls" style="display: none;">
                        <input type="text" id="area-name-input" placeholder="區域名稱" 
                               style="width: 100%; padding: 4px 8px; border: 1px solid #ccc; border-radius: 3px; margin-bottom: 8px;">
                        <select id="area-action-type" style="width: 100%; padding: 4px 8px; border: 1px solid #ccc; border-radius: 3px; margin-bottom: 8px;">
                            <option value="message">發送訊息</option>
                            <option value="uri">開啟網址</option>
                            <option value="postback">Postback</option>
                        </select>
                        <input type="text" id="area-action-value" placeholder="動作內容" 
                               style="width: 100%; padding: 4px 8px; border: 1px solid #ccc; border-radius: 3px; margin-bottom: 8px;">
                        <div style="display: flex; gap: 5px;">
                            <button type="button" id="update-area-btn" 
                                    style="background: #28a745; color: white; border: none; padding: 4px 8px; border-radius: 3px; cursor: pointer; flex: 1; font-size: 12px;">
                                ✅ 更新
                            </button>
                            <button type="button" id="delete-area-btn" 
                                    style="background: #dc3545; color: white; border: none; padding: 4px 8px; border-radius: 3px; cursor: pointer; flex: 1; font-size: 12px;">
                                🗑️ 刪除
                            </button>
                        </div>
                    </div>
                </div>
                
                <!-- 快速佈局 -->
                <div class="control-section">
                    <h5 style="color: #6c757d; margin-bottom: 10px;">⚡ 快速佈局</h5>
                    <div style="display: grid; grid-template-columns: 1fr 1fr; gap: 8px;">
                        <button type="button" class="quick-layout-btn" data-layout="2x2">
                            2×2
                        </button>
                        <button type="button" class="quick-layout-btn" data-layout="2x1">
                            2×1
                        </button>
                        <button type="button" class="quick-layout-btn" data-layout="1x2">
                            1×2
                        </button>
                        <button type="button" class="quick-layout-btn" data-layout="3x1">
                            3×1
                        </button>
                    </div>
                </div>
            </div>
        </div>
        
        <!-- 座標顯示 -->
        <div id="coordinates-display" style="margin-top: 15px; padding: 10px; background: #e9ecef; border-radius: 5px; font-family: monospace; font-size: 12px;">
            🎯 滑鼠座標：(0, 0) | 選中區域：無
        </div>
    `;
    
    // 插入到內嵌表格前
    inlineGroup.parentNode.insertBefore(editorContainer, inlineGroup);
    
    // 添加樣式
    addVisualEditorStyles();
}

function addVisualEditorStyles() {
    if (document.getElementById('visual-editor-styles')) return;
    
    const style = document.createElement('style');
    style.id = 'visual-editor-styles';
    style.textContent = `
        .area-overlay {
            position: absolute;
            border: 2px solid #007bff;
            background: rgba(0, 123, 255, 0.2);
            cursor: move;
            user-select: none;
            box-sizing: border-box;
        }
        
        .area-overlay.selected {
            border-color: #dc3545;
            background: rgba(220, 53, 69, 0.3);
            z-index: 10;
        }
        
        .area-overlay:hover {
            border-color: #28a745;
            background: rgba(40, 167, 69, 0.3);
        }
        
        .area-label {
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
        
        .resize-handle {
            position: absolute;
            width: 8px;
            height: 8px;
            background: #007bff;
            border: 1px solid white;
            border-radius: 50%;
        }
        
        .resize-handle.nw { top: -4px; left: -4px; cursor: nw-resize; }
        .resize-handle.ne { top: -4px; right: -4px; cursor: ne-resize; }
        .resize-handle.sw { bottom: -4px; left: -4px; cursor: sw-resize; }
        .resize-handle.se { bottom: -4px; right: -4px; cursor: se-resize; }
        
        .quick-layout-btn {
            background: #6c757d;
            color: white;
            border: none;
            padding: 6px 8px;
            border-radius: 3px;
            cursor: pointer;
            font-size: 11px;
            transition: background-color 0.2s;
        }
        
        .quick-layout-btn:hover {
            background: #5a6268;
        }
        
        #menu-preview-container {
            max-width: 500px;
            box-shadow: 0 2px 8px rgba(0,0,0,0.1);
        }
    `;
    document.head.appendChild(style);
}

function bindEditorEvents() {
    // 載入圖片按鈕
    document.getElementById('load-image-btn').addEventListener('click', loadCurrentImage);
    
    // 新增區域按鈕
    document.getElementById('add-area-btn').addEventListener('click', addNewArea);
    
    // 清除區域按鈕
    document.getElementById('clear-areas-btn').addEventListener('click', clearAllAreas);
    
    // 同步到表格按鈕
    document.getElementById('sync-areas-btn').addEventListener('click', syncAreasToForm);
    
    // 快速佈局按鈕
    document.querySelectorAll('.quick-layout-btn').forEach(btn => {
        btn.addEventListener('click', function() {
            applyQuickLayout(this.getAttribute('data-layout'));
        });
    });
    
    // 區域控制按鈕
    document.getElementById('update-area-btn').addEventListener('click', updateSelectedArea);
    document.getElementById('delete-area-btn').addEventListener('click', deleteSelectedArea);
    
    // 畫布滑鼠事件
    const canvas = document.getElementById('visual-editor-canvas');
    if (canvas) {
        canvas.addEventListener('mousemove', updateMouseCoordinates);
        canvas.addEventListener('mousedown', startAreaCreation);
        canvas.addEventListener('mouseup', endAreaCreation);
    }
}

function loadCurrentImage() {
    const imageField = document.getElementById('id_menu_image');
    const urlField = document.getElementById('id_menu_image_url');
    const previewImage = document.getElementById('menu-preview-image');
    
    let imageUrl = '';
    
    // 優先使用上傳的圖片
    if (imageField && imageField.files && imageField.files.length > 0) {
        const file = imageField.files[0];
        const reader = new FileReader();
        reader.onload = function(e) {
            imageUrl = e.target.result;
            loadImageToCanvas(imageUrl, file.name);
        };
        reader.readAsDataURL(file);
        return;
    }
    
    // 使用網址圖片
    if (urlField && urlField.value) {
        imageUrl = urlField.value;
        loadImageToCanvas(imageUrl, 'URL 圖片');
        return;
    }
    
    alert('⚠️ 請先選擇圖片或填入圖片網址');
}

function loadImageToCanvas(imageUrl, imageName) {
    const previewImage = document.getElementById('menu-preview-image');
    const canvasInfo = document.getElementById('canvas-info');
    const imageInfo = document.getElementById('image-info');
    
    previewImage.onload = function() {
        currentMenuImage = imageUrl;
        
        // 更新畫布資訊
        const displayWidth = this.offsetWidth;
        const displayHeight = this.offsetHeight;
        const scale = displayWidth / currentMenuWidth;
        
        canvasInfo.innerHTML = `
            📐 實際尺寸：${currentMenuWidth} x ${currentMenuHeight} px | 
            📱 顯示尺寸：${displayWidth} x ${displayHeight} px | 
            🔍 縮放比例：${(scale * 100).toFixed(1)}%
        `;
        
        imageInfo.innerHTML = `
            ✅ 已載入：${imageName}<br>
            📏 尺寸：${currentMenuWidth} x ${currentMenuHeight}
        `;
        
        // 重新渲染區域
        renderAreas();
        
        console.log('✅ 圖片載入成功，開始視覺化編輯');
    };
    
    previewImage.onerror = function() {
        alert('❌ 圖片載入失敗，請檢查網址是否正確');
        imageInfo.innerHTML = '❌ 圖片載入失敗';
    };
    
    previewImage.src = imageUrl;
}

function addNewArea() {
    const newArea = {
        id: Date.now(),
        name: `區域 ${areas.length + 1}`,
        x: 100,
        y: 100,
        width: 400,
        height: 300,
        action_type: 'message',
        action_value: '點擊了新區域'
    };
    
    areas.push(newArea);
    renderAreas();
    selectArea(areas.length - 1);
    
    console.log('➕ 新增區域:', newArea);
}

function clearAllAreas() {
    if (areas.length === 0) {
        alert('沒有區域需要清除');
        return;
    }
    
    if (confirm(`確定要清除所有 ${areas.length} 個區域嗎？`)) {
        areas = [];
        selectedAreaIndex = -1;
        renderAreas();
        updateSelectedAreaInfo();
        console.log('🗑️ 已清除所有區域');
    }
}

function renderAreas() {
    const overlay = document.getElementById('areas-overlay');
    const previewImage = document.getElementById('menu-preview-image');
    
    if (!overlay || !previewImage) return;
    
    // 清除現有區域
    overlay.innerHTML = '';
    
    if (!currentMenuImage) return;
    
    // 計算縮放比例
    const displayWidth = previewImage.offsetWidth;
    const scale = displayWidth / currentMenuWidth;
    
    // 渲染每個區域
    areas.forEach((area, index) => {
        const areaDiv = document.createElement('div');
        areaDiv.className = 'area-overlay';
        areaDiv.setAttribute('data-area-index', index);
        
        if (index === selectedAreaIndex) {
            areaDiv.classList.add('selected');
        }
        
        // 計算顯示位置和尺寸
        const displayX = area.x * scale;
        const displayY = area.y * scale;
        const displayWidth = area.width * scale;
        const displayHeight = area.height * scale;
        
        areaDiv.style.cssText = `
            left: ${displayX}px;
            top: ${displayY}px;
            width: ${displayWidth}px;
            height: ${displayHeight}px;
        `;
        
        // 添加標籤
        const label = document.createElement('div');
        label.className = 'area-label';
        label.textContent = `${index + 1}. ${area.name}`;
        areaDiv.appendChild(label);
        
        // 如果是選中的區域，添加調整控制點
        if (index === selectedAreaIndex) {
            ['nw', 'ne', 'sw', 'se'].forEach(direction => {
                const handle = document.createElement('div');
                handle.className = `resize-handle ${direction}`;
                handle.setAttribute('data-direction', direction);
                areaDiv.appendChild(handle);
            });
        }
        
        // 綁定事件
        areaDiv.addEventListener('click', (e) => {
            e.stopPropagation();
            selectArea(index);
        });
        
        areaDiv.addEventListener('mousedown', (e) => {
            if (e.target.classList.contains('resize-handle')) {
                startResize(e, index);
            } else {
                startDrag(e, index);
            }
        });
        
        overlay.appendChild(areaDiv);
    });
}

function selectArea(index) {
    selectedAreaIndex = index;
    renderAreas();
    updateSelectedAreaInfo();
    
    if (index >= 0 && index < areas.length) {
        console.log('🎯 選中區域:', areas[index]);
    }
}

function updateSelectedAreaInfo() {
    const infoDiv = document.getElementById('selected-area-info');
    const controlsDiv = document.getElementById('area-controls');
    
    if (selectedAreaIndex >= 0 && selectedAreaIndex < areas.length) {
        const area = areas[selectedAreaIndex];
        
        infoDiv.innerHTML = `
            <strong>${area.name}</strong><br>
            📍 座標：(${area.x}, ${area.y})<br>
            📏 尺寸：${area.width} x ${area.height}<br>
            🎯 動作：${area.action_type} - ${area.action_value}
        `;
        
        // 填入控制項
        document.getElementById('area-name-input').value = area.name;
        document.getElementById('area-action-type').value = area.action_type;
        document.getElementById('area-action-value').value = area.action_value;
        
        controlsDiv.style.display = 'block';
    } else {
        infoDiv.innerHTML = '點擊區域進行編輯';
        controlsDiv.style.display = 'none';
    }
}

function updateSelectedArea() {
    if (selectedAreaIndex < 0 || selectedAreaIndex >= areas.length) return;
    
    const area = areas[selectedAreaIndex];
    area.name = document.getElementById('area-name-input').value || area.name;
    area.action_type = document.getElementById('area-action-type').value;
    area.action_value = document.getElementById('area-action-value').value || area.action_value;
    
    renderAreas();
    updateSelectedAreaInfo();
    
    console.log('✅ 更新區域:', area);
}

function deleteSelectedArea() {
    if (selectedAreaIndex < 0 || selectedAreaIndex >= areas.length) return;
    
    const area = areas[selectedAreaIndex];
    if (confirm(`確定要刪除區域「${area.name}」嗎？`)) {
        areas.splice(selectedAreaIndex, 1);
        selectedAreaIndex = -1;
        renderAreas();
        updateSelectedAreaInfo();
        
        console.log('🗑️ 刪除區域:', area);
    }
}

function applyQuickLayout(layout) {
    if (!currentMenuImage) {
        alert('⚠️ 請先載入圖片');
        return;
    }
    
    areas = [];
    
    switch (layout) {
        case '2x2':
            areas = [
                { id: 1, name: '左上區域', x: 0, y: 0, width: currentMenuWidth/2, height: currentMenuHeight/2, action_type: 'message', action_value: '點擊左上' },
                { id: 2, name: '右上區域', x: currentMenuWidth/2, y: 0, width: currentMenuWidth/2, height: currentMenuHeight/2, action_type: 'message', action_value: '點擊右上' },
                { id: 3, name: '左下區域', x: 0, y: currentMenuHeight/2, width: currentMenuWidth/2, height: currentMenuHeight/2, action_type: 'message', action_value: '點擊左下' },
                { id: 4, name: '右下區域', x: currentMenuWidth/2, y: currentMenuHeight/2, width: currentMenuWidth/2, height: currentMenuHeight/2, action_type: 'message', action_value: '點擊右下' }
            ];
            break;
        case '2x1':
            areas = [
                { id: 1, name: '左側區域', x: 0, y: 0, width: currentMenuWidth/2, height: currentMenuHeight, action_type: 'message', action_value: '點擊左側' },
                { id: 2, name: '右側區域', x: currentMenuWidth/2, y: 0, width: currentMenuWidth/2, height: currentMenuHeight, action_type: 'message', action_value: '點擊右側' }
            ];
            break;
        case '1x2':
            areas = [
                { id: 1, name: '上方區域', x: 0, y: 0, width: currentMenuWidth, height: currentMenuHeight/2, action_type: 'message', action_value: '點擊上方' },
                { id: 2, name: '下方區域', x: 0, y: currentMenuHeight/2, width: currentMenuWidth, height: currentMenuHeight/2, action_type: 'message', action_value: '點擊下方' }
            ];
            break;
        case '3x1':
            areas = [
                { id: 1, name: '左側區域', x: 0, y: 0, width: currentMenuWidth/3, height: currentMenuHeight, action_type: 'message', action_value: '點擊左側' },
                { id: 2, name: '中間區域', x: currentMenuWidth/3, y: 0, width: currentMenuWidth/3, height: currentMenuHeight, action_type: 'message', action_value: '點擊中間' },
                { id: 3, name: '右側區域', x: currentMenuWidth*2/3, y: 0, width: currentMenuWidth/3, height: currentMenuHeight, action_type: 'message', action_value: '點擊右側' }
            ];
            break;
    }
    
    selectedAreaIndex = -1;
    renderAreas();
    updateSelectedAreaInfo();
    
    console.log(`⚡ 套用快速佈局: ${layout}，建立了 ${areas.length} 個區域`);
}

function updateMouseCoordinates(e) {
    const previewImage = document.getElementById('menu-preview-image');
    const coordDisplay = document.getElementById('coordinates-display');
    
    if (!previewImage || !coordDisplay) return;
    
    const rect = previewImage.getBoundingClientRect();
    const x = e.clientX - rect.left;
    const y = e.clientY - rect.top;
    
    // 轉換為實際座標
    const scale = previewImage.offsetWidth / currentMenuWidth;
    const actualX = Math.round(x / scale);
    const actualY = Math.round(y / scale);
    
    let selectedInfo = '無';
    if (selectedAreaIndex >= 0 && selectedAreaIndex < areas.length) {
        const area = areas[selectedAreaIndex];
        selectedInfo = `${area.name} (${area.x}, ${area.y}, ${area.width}x${area.height})`;
    }
    
    coordDisplay.innerHTML = `
        🎯 滑鼠座標：(${actualX}, ${actualY}) | 
        📍 選中區域：${selectedInfo} |
        🔍 縮放比例：${(scale * 100).toFixed(1)}%
    `;
}

function startAreaCreation(e) {
    // 這裡可以實現拖拉建立新區域的功能
    // 暫時先用點擊新增的方式
}

function endAreaCreation(e) {
    // 結束區域建立
}

function startDrag(e, areaIndex) {
    e.preventDefault();
    isDragging = true;
    selectedAreaIndex = areaIndex;
    
    const rect = document.getElementById('menu-preview-image').getBoundingClientRect();
    dragStartX = e.clientX - rect.left;
    dragStartY = e.clientY - rect.top;
    
    document.addEventListener('mousemove', dragArea);
    document.addEventListener('mouseup', endDrag);
    
    console.log('🖱️ 開始拖拉區域:', areaIndex);
}

function dragArea(e) {
    if (!isDragging || selectedAreaIndex < 0) return;
    
    const rect = document.getElementById('menu-preview-image').getBoundingClientRect();
    const currentX = e.clientX - rect.left;
    const currentY = e.clientY - rect.top;
    
    const deltaX = currentX - dragStartX;
    const deltaY = currentY - dragStartY;
    
    // 轉換為實際座標
    const scale = rect.width / currentMenuWidth;
    const actualDeltaX = deltaX / scale;
    const actualDeltaY = deltaY / scale;
    
    const area = areas[selectedAreaIndex];
    area.x = Math.max(0, Math.min(currentMenuWidth - area.width, area.x + actualDeltaX));
    area.y = Math.max(0, Math.min(currentMenuHeight - area.height, area.y + actualDeltaY));
    
    dragStartX = currentX;
    dragStartY = currentY;
    
    renderAreas();
    updateSelectedAreaInfo();
}

function endDrag() {
    isDragging = false;
    document.removeEventListener('mousemove', dragArea);
    document.removeEventListener('mouseup', endDrag);
    
    console.log('🛑 結束拖拉');
}

function startResize(e, areaIndex) {
    e.preventDefault();
    e.stopPropagation();
    
    isResizing = true;
    selectedAreaIndex = areaIndex;
    resizeHandle = e.target.getAttribute('data-direction');
    
    const rect = document.getElementById('menu-preview-image').getBoundingClientRect();
    dragStartX = e.clientX - rect.left;
    dragStartY = e.clientY - rect.top;
    
    document.addEventListener('mousemove', resizeArea);
    document.addEventListener('mouseup', endResize);
    
    console.log('🔄 開始調整大小:', areaIndex, resizeHandle);
}

function resizeArea(e) {
    if (!isResizing || selectedAreaIndex < 0) return;
    
    const rect = document.getElementById('menu-preview-image').getBoundingClientRect();
    const currentX = e.clientX - rect.left;
    const currentY = e.clientY - rect.top;
    
    const deltaX = currentX - dragStartX;
    const deltaY = currentY - dragStartY;
    
    // 轉換為實際座標
    const scale = rect.width / currentMenuWidth;
    const actualDeltaX = deltaX / scale;
    const actualDeltaY = deltaY / scale;
    
    const area = areas[selectedAreaIndex];
    
    // 根據調整控制點方向來調整區域
    switch (resizeHandle) {
        case 'se': // 右下角
            area.width = Math.max(50, Math.min(currentMenuWidth - area.x, area.width + actualDeltaX));
            area.height = Math.max(50, Math.min(currentMenuHeight - area.y, area.height + actualDeltaY));
            break;
        case 'sw': // 左下角
            const newWidth = area.width - actualDeltaX;
            if (newWidth >= 50 && area.x + actualDeltaX >= 0) {
                area.x += actualDeltaX;
                area.width = newWidth;
            }
            area.height = Math.max(50, Math.min(currentMenuHeight - area.y, area.height + actualDeltaY));
            break;
        case 'ne': // 右上角
            area.width = Math.max(50, Math.min(currentMenuWidth - area.x, area.width + actualDeltaX));
            const newHeight = area.height - actualDeltaY;
            if (newHeight >= 50 && area.y + actualDeltaY >= 0) {
                area.y += actualDeltaY;
                area.height = newHeight;
            }
            break;
        case 'nw': // 左上角
            const newWidthNW = area.width - actualDeltaX;
            const newHeightNW = area.height - actualDeltaY;
            if (newWidthNW >= 50 && area.x + actualDeltaX >= 0) {
                area.x += actualDeltaX;
                area.width = newWidthNW;
            }
            if (newHeightNW >= 50 && area.y + actualDeltaY >= 0) {
                area.y += actualDeltaY;
                area.height = newHeightNW;
            }
            break;
    }
    
    dragStartX = currentX;
    dragStartY = currentY;
    
    renderAreas();
    updateSelectedAreaInfo();
}

function endResize() {
    isResizing = false;
    resizeHandle = '';
    document.removeEventListener('mousemove', resizeArea);
    document.removeEventListener('mouseup', endResize);
    
    console.log('🛑 結束調整大小');
}

function syncAreasToForm() {
    if (areas.length === 0) {
        alert('⚠️ 沒有區域需要同步');
        return;
    }
    
    // 找到內嵌表格的所有行
    const areaRows = document.querySelectorAll('.dynamic-richmenuarea_set');
    
    // 清除現有的內容（但不刪除行）
    areaRows.forEach(row => {
        const deleteCheckbox = row.querySelector('input[name*="DELETE"]');
        if (deleteCheckbox) {
            deleteCheckbox.checked = true;
        }
    });
    
    // 確保有足夠的行
    const addButton = document.querySelector('.add-row a');
    for (let i = areaRows.length; i < areas.length; i++) {
        if (addButton) {
            addButton.click();
        }
    }
    
    // 等待新行生成後填入資料
    setTimeout(() => {
        const newAreaRows = document.querySelectorAll('.dynamic-richmenuarea_set');
        
        areas.forEach((area, index) => {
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
        
        alert(`✅ 已同步 ${areas.length} 個區域到表格`);
        console.log('🔄 同步完成，已更新表格資料');
        
    }, 100);
}

function loadExistingAreas() {
    // 從現有的表格載入區域資料
    const areaRows = document.querySelectorAll('.dynamic-richmenuarea_set:not(.empty-form)');
    
    areas = [];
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
            
            areas.push(area);
        }
    });
    
    console.log(`📋 載入了 ${areas.length} 個現有區域`);
    
    // 自動載入圖片
    setTimeout(loadCurrentImage, 100);
}
