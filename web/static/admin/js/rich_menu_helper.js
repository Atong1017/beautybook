/**
 * Rich Menu 輔助工具
 * 幫助管理員更容易建立和編輯 Rich Menu
 */

document.addEventListener('DOMContentLoaded', function() {
    // 只在 Rich Menu 相關頁面執行
    if (window.location.pathname.includes('richmenu')) {
        console.log('🎨 Rich Menu 輔助工具載入');
        initRichMenuHelper();
    }
});

function initRichMenuHelper() {
    // 監聽尺寸類型變化
    const sizeTypeField = document.getElementById('id_size_type');
    if (sizeTypeField) {
        sizeTypeField.addEventListener('change', function() {
            updateDimensions(this.value);
        });
        
        // 初始化時也執行一次
        updateDimensions(sizeTypeField.value);
    }
    
    // 添加 Rich Menu 設計輔助工具
    addRichMenuDesignHelper();
    
    // 添加座標計算器
    addCoordinateCalculator();
}

function updateDimensions(sizeType) {
    const widthField = document.getElementById('id_width');
    const heightField = document.getElementById('id_height');
    
    if (!widthField || !heightField) return;
    
    if (sizeType === 'full') {
        widthField.value = 2500;
        heightField.value = 1686;
        widthField.readOnly = true;
        heightField.readOnly = true;
    } else if (sizeType === 'half') {
        widthField.value = 2500;
        heightField.value = 843;
        widthField.readOnly = true;
        heightField.readOnly = true;
    } else {
        widthField.readOnly = false;
        heightField.readOnly = false;
    }
}

function addRichMenuDesignHelper() {
    // 在圖片設定區域後面添加設計輔助工具
    const imageSection = document.querySelector('fieldset:has(#id_menu_image)');
    if (!imageSection) return;
    
    const helperDiv = document.createElement('div');
    helperDiv.id = 'rich-menu-design-helper';
    helperDiv.style.cssText = `
        background: #f8f9fa;
        border: 1px solid #dee2e6;
        border-radius: 5px;
        padding: 15px;
        margin-top: 15px;
        font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
    `;
    
    helperDiv.innerHTML = `
        <h4 style="margin-top: 0; color: #495057;">🎨 Rich Menu 設計輔助</h4>
        
        <div style="display: grid; grid-template-columns: 1fr 1fr; gap: 20px;">
            <div>
                <h5 style="color: #28a745;">📐 標準尺寸參考</h5>
                <ul style="font-size: 14px; color: #666;">
                    <li><strong>全版面：</strong>2500 x 1686 像素</li>
                    <li><strong>半版面：</strong>2500 x 843 像素</li>
                    <li><strong>檔案格式：</strong>JPG 或 PNG</li>
                    <li><strong>檔案大小：</strong>不超過 1MB</li>
                    <li><strong>色彩模式：</strong>RGB</li>
                </ul>
            </div>
            
            <div>
                <h5 style="color: #17a2b8;">🎯 設計建議</h5>
                <ul style="font-size: 14px; color: #666;">
                    <li>使用高對比度的顏色</li>
                    <li>文字大小至少 24px</li>
                    <li>按鈕區域要明顯可辨識</li>
                    <li>避免過於複雜的設計</li>
                    <li>考慮不同螢幕尺寸的顯示效果</li>
                </ul>
            </div>
        </div>
        
        <div style="margin-top: 15px; padding-top: 15px; border-top: 1px solid #dee2e6;">
            <h5 style="color: #6f42c1;">🛠️ 設計工具推薦</h5>
            <div style="display: flex; gap: 10px; flex-wrap: wrap;">
                <button type="button" onclick="window.open('https://www.canva.com/', '_blank')" 
                        style="background: #6f42c1; color: white; border: none; padding: 6px 12px; border-radius: 3px; cursor: pointer; font-size: 12px;">
                    🎨 Canva
                </button>
                <button type="button" onclick="window.open('https://www.figma.com/', '_blank')" 
                        style="background: #f24e1e; color: white; border: none; padding: 6px 12px; border-radius: 3px; cursor: pointer; font-size: 12px;">
                    🎯 Figma
                </button>
                <button type="button" onclick="window.open('https://www.adobe.com/products/photoshop.html', '_blank')" 
                        style="background: #31a8ff; color: white; border: none; padding: 6px 12px; border-radius: 3px; cursor: pointer; font-size: 12px;">
                    🖼️ Photoshop
                </button>
            </div>
        </div>
        
        <div style="margin-top: 15px; padding-top: 15px; border-top: 1px solid #dee2e6;">
            <button type="button" id="preview-rich-menu" 
                    style="background: #28a745; color: white; border: none; padding: 8px 16px; border-radius: 4px; cursor: pointer;">
                👀 預覽 Rich Menu
            </button>
            <button type="button" id="validate-areas" 
                    style="background: #17a2b8; color: white; border: none; padding: 8px 16px; border-radius: 4px; cursor: pointer; margin-left: 10px;">
                ✅ 驗證互動區域
            </button>
        </div>
        
        <div id="rich-menu-validation-result" style="margin-top: 10px;"></div>
    `;
    
    imageSection.appendChild(helperDiv);
    
    // 綁定事件
    document.getElementById('preview-rich-menu').addEventListener('click', previewRichMenu);
    document.getElementById('validate-areas').addEventListener('click', validateAreas);
}

function addCoordinateCalculator() {
    // 在互動區域的內嵌表格中添加座標計算器
    const areasTable = document.querySelector('.tabular.inline-related');
    if (!areasTable) return;
    
    const calculatorDiv = document.createElement('div');
    calculatorDiv.id = 'coordinate-calculator';
    calculatorDiv.style.cssText = `
        background: #fff3cd;
        border: 1px solid #ffeaa7;
        border-radius: 5px;
        padding: 10px;
        margin-bottom: 15px;
        font-size: 14px;
    `;
    
    calculatorDiv.innerHTML = `
        <h5 style="margin-top: 0; color: #856404;">📐 座標計算器</h5>
        <div style="display: grid; grid-template-columns: repeat(4, 1fr); gap: 10px; align-items: center;">
            <div>
                <label>區域數量：</label>
                <select id="area-layout" style="width: 100%;">
                    <option value="2x1">2x1 (左右)</option>
                    <option value="1x2">1x2 (上下)</option>
                    <option value="2x2">2x2 (四宮格)</option>
                    <option value="3x1">3x1 (三等分)</option>
                    <option value="1x3">1x3 (三層)</option>
                    <option value="custom">自訂</option>
                </select>
            </div>
            <div>
                <label>選單尺寸：</label>
                <select id="menu-size" style="width: 100%;">
                    <option value="full">全版面 (2500x1686)</option>
                    <option value="half">半版面 (2500x843)</option>
                </select>
            </div>
            <div>
                <button type="button" id="calculate-coordinates" 
                        style="background: #ffc107; color: #212529; border: none; padding: 6px 12px; border-radius: 3px; cursor: pointer; width: 100%;">
                    計算座標
                </button>
            </div>
            <div>
                <button type="button" id="apply-coordinates" 
                        style="background: #28a745; color: white; border: none; padding: 6px 12px; border-radius: 3px; cursor: pointer; width: 100%;">
                    套用座標
                </button>
            </div>
        </div>
        <div id="calculated-coordinates" style="margin-top: 10px; font-family: monospace; font-size: 12px;"></div>
    `;
    
    areasTable.parentNode.insertBefore(calculatorDiv, areasTable);
    
    // 綁定事件
    document.getElementById('calculate-coordinates').addEventListener('click', calculateCoordinates);
    document.getElementById('apply-coordinates').addEventListener('click', applyCalculatedCoordinates);
}

let calculatedCoords = [];

function calculateCoordinates() {
    const layout = document.getElementById('area-layout').value;
    const menuSize = document.getElementById('menu-size').value;
    
    const width = 2500;
    const height = menuSize === 'full' ? 1686 : 843;
    
    calculatedCoords = [];
    
    switch (layout) {
        case '2x1':
            calculatedCoords = [
                { name: '左側區域', x: 0, y: 0, width: width/2, height: height },
                { name: '右側區域', x: width/2, y: 0, width: width/2, height: height }
            ];
            break;
        case '1x2':
            calculatedCoords = [
                { name: '上方區域', x: 0, y: 0, width: width, height: height/2 },
                { name: '下方區域', x: 0, y: height/2, width: width, height: height/2 }
            ];
            break;
        case '2x2':
            calculatedCoords = [
                { name: '左上區域', x: 0, y: 0, width: width/2, height: height/2 },
                { name: '右上區域', x: width/2, y: 0, width: width/2, height: height/2 },
                { name: '左下區域', x: 0, y: height/2, width: width/2, height: height/2 },
                { name: '右下區域', x: width/2, y: height/2, width: width/2, height: height/2 }
            ];
            break;
        case '3x1':
            calculatedCoords = [
                { name: '左側區域', x: 0, y: 0, width: width/3, height: height },
                { name: '中間區域', x: width/3, y: 0, width: width/3, height: height },
                { name: '右側區域', x: width*2/3, y: 0, width: width/3, height: height }
            ];
            break;
        case '1x3':
            calculatedCoords = [
                { name: '上方區域', x: 0, y: 0, width: width, height: height/3 },
                { name: '中間區域', x: 0, y: height/3, width: width, height: height/3 },
                { name: '下方區域', x: 0, y: height*2/3, width: width, height: height/3 }
            ];
            break;
    }
    
    // 顯示計算結果
    const resultDiv = document.getElementById('calculated-coordinates');
    let html = '<strong>計算結果：</strong><br>';
    calculatedCoords.forEach((coord, index) => {
        html += `${index + 1}. ${coord.name}: (${Math.round(coord.x)}, ${Math.round(coord.y)}, ${Math.round(coord.width)}, ${Math.round(coord.height)})<br>`;
    });
    resultDiv.innerHTML = html;
}

function applyCalculatedCoordinates() {
    if (calculatedCoords.length === 0) {
        alert('請先計算座標');
        return;
    }
    
    // 找到所有互動區域的輸入框
    const areaRows = document.querySelectorAll('.dynamic-richmenuarea_set');
    
    calculatedCoords.forEach((coord, index) => {
        if (index < areaRows.length) {
            const row = areaRows[index];
            const nameField = row.querySelector('input[name*="name"]');
            const xField = row.querySelector('input[name*="x"]');
            const yField = row.querySelector('input[name*="y"]');
            const widthField = row.querySelector('input[name*="width"]');
            const heightField = row.querySelector('input[name*="height"]');
            
            if (nameField) nameField.value = coord.name;
            if (xField) xField.value = Math.round(coord.x);
            if (yField) yField.value = Math.round(coord.y);
            if (widthField) widthField.value = Math.round(coord.width);
            if (heightField) heightField.value = Math.round(coord.height);
        }
    });
    
    alert(`已套用 ${Math.min(calculatedCoords.length, areaRows.length)} 個區域的座標`);
}

function previewRichMenu() {
    // 這裡可以實現 Rich Menu 預覽功能
    alert('Rich Menu 預覽功能開發中...\n\n建議使用 LINE Developers Console 的 Rich Menu 預覽功能進行測試。');
}

function validateAreas() {
    const areaRows = document.querySelectorAll('.dynamic-richmenuarea_set:not(.empty-form)');
    const menuWidth = parseInt(document.getElementById('id_width').value) || 2500;
    const menuHeight = parseInt(document.getElementById('id_height').value) || 1686;
    
    let errors = [];
    let warnings = [];
    
    areaRows.forEach((row, index) => {
        const deleteCheckbox = row.querySelector('input[name*="DELETE"]');
        if (deleteCheckbox && deleteCheckbox.checked) return; // 跳過要刪除的項目
        
        const nameField = row.querySelector('input[name*="name"]');
        const xField = row.querySelector('input[name*="x"]');
        const yField = row.querySelector('input[name*="y"]');
        const widthField = row.querySelector('input[name*="width"]');
        const heightField = row.querySelector('input[name*="height"]');
        const actionTypeField = row.querySelector('select[name*="action_type"]');
        
        if (!nameField || !xField || !yField || !widthField || !heightField) return;
        
        const name = nameField.value || `區域 ${index + 1}`;
        const x = parseInt(xField.value) || 0;
        const y = parseInt(yField.value) || 0;
        const width = parseInt(widthField.value) || 0;
        const height = parseInt(heightField.value) || 0;
        const actionType = actionTypeField ? actionTypeField.value : '';
        
        // 檢查座標是否超出邊界
        if (x < 0 || y < 0) {
            errors.push(`${name}: 座標不能為負數`);
        }
        if (x + width > menuWidth) {
            errors.push(`${name}: 右邊界超出選單寬度 (${x + width} > ${menuWidth})`);
        }
        if (y + height > menuHeight) {
            errors.push(`${name}: 下邊界超出選單高度 (${y + height} > ${menuHeight})`);
        }
        
        // 檢查尺寸
        if (width <= 0 || height <= 0) {
            errors.push(`${name}: 寬度和高度必須大於 0`);
        }
        if (width < 50 || height < 50) {
            warnings.push(`${name}: 區域太小 (${width}x${height})，建議至少 50x50 像素`);
        }
        
        // 檢查動作設定
        if (!actionType) {
            warnings.push(`${name}: 未設定動作類型`);
        }
    });
    
    // 顯示驗證結果
    const resultDiv = document.getElementById('rich-menu-validation-result');
    let html = '';
    
    if (errors.length > 0) {
        html += '<div style="color: #721c24; background: #f8d7da; border: 1px solid #f5c6cb; padding: 8px 12px; border-radius: 4px; margin-bottom: 10px;">';
        html += '<strong>❌ 錯誤：</strong><br>';
        errors.forEach(error => html += `• ${error}<br>`);
        html += '</div>';
    }
    
    if (warnings.length > 0) {
        html += '<div style="color: #856404; background: #fff3cd; border: 1px solid #ffeaa7; padding: 8px 12px; border-radius: 4px; margin-bottom: 10px;">';
        html += '<strong>⚠️ 警告：</strong><br>';
        warnings.forEach(warning => html += `• ${warning}<br>`);
        html += '</div>';
    }
    
    if (errors.length === 0 && warnings.length === 0) {
        html = '<div style="color: #155724; background: #d4edda; border: 1px solid #c3e6cb; padding: 8px 12px; border-radius: 4px;">';
        html += '✅ 所有互動區域設定正確！';
        html += '</div>';
    }
    
    resultDiv.innerHTML = html;
    
    // 3秒後自動清除成功訊息
    if (errors.length === 0 && warnings.length === 0) {
        setTimeout(() => {
            resultDiv.innerHTML = '';
        }, 3000);
    }
}
