/**
 * 員工管理 JavaScript
 * 實現公司選擇後動態更新分店選項，以及工作日和休息時間的友善界面
 */

document.addEventListener('DOMContentLoaded', function() {
    console.log('🚀 員工管理界面初始化');
    
    initializeCompanyBranchFilter();
    initializeWorkingDaysUI();
    initializeBreaksUI();
});

// 初始化公司-分店過濾邏輯
function initializeCompanyBranchFilter() {
    const companyField = document.getElementById('id_company');
    const branchField = document.getElementById('id_branch');
    
    if (!companyField || !branchField) {
        console.log('找不到公司或分店欄位');
        return;
    }
    
    console.log('🏢 初始化公司-分店過濾');
    
    // 公司選擇變更事件
    companyField.addEventListener('change', function() {
        const companyId = this.value;
        console.log('🏢 選擇公司 ID:', companyId);
        
        if (companyId) {
            // 載入該公司的分店
            loadBranchesForCompany(companyId, branchField);
        } else {
            // 清空分店選項
            branchField.innerHTML = '<option value="">請先選擇公司</option>';
            branchField.disabled = true;
        }
    });
    
    // 初始化時如果已選擇公司，載入對應分店
    if (companyField.value) {
        loadBranchesForCompany(companyField.value, branchField);
    } else {
        branchField.innerHTML = '<option value="">請先選擇公司</option>';
        branchField.disabled = true;
    }
}

// 載入指定公司的分店
async function loadBranchesForCompany(companyId, branchField) {
    try {
        branchField.innerHTML = '<option value="">載入中...</option>';
        branchField.disabled = true;
        
        const response = await fetch(`/api/branches/?company_id=${companyId}`);
        const data = await response.json();
        
        if (data.success) {
            let optionsHtml = '<option value="">請選擇分店</option>';
            data.branches.forEach(branch => {
                optionsHtml += `<option value="${branch.id}">${branch.name}</option>`;
            });
            
            branchField.innerHTML = optionsHtml;
            branchField.disabled = false;
            
            console.log(`🏪 載入了 ${data.branches.length} 個分店`);
        } else {
            branchField.innerHTML = '<option value="">載入失敗</option>';
        }
        
    } catch (error) {
        console.error('載入分店失敗:', error);
        branchField.innerHTML = '<option value="">載入失敗</option>';
    }
}

// 初始化工作日界面（新版：包含時間設定）
function initializeWorkingDaysUI() {
    const workingDaysField = document.getElementById('id_working_days');
    if (!workingDaysField) return;
    
    console.log('📅 初始化工作日界面（含時間設定）');
    
    // 隱藏原始的 textarea
    workingDaysField.style.display = 'none';
    
    // 創建工作日時間設定界面
    const daysContainer = document.createElement('div');
    daysContainer.className = 'working-days-container';
    daysContainer.innerHTML = `
        <div class="working-days-cards">
            <h4>工作日與時間設定</h4>
            <div class="days-time-grid">
                ${createDayTimeCard('monday', '週一')}
                ${createDayTimeCard('tuesday', '週二')}
                ${createDayTimeCard('wednesday', '週三')}
                ${createDayTimeCard('thursday', '週四')}
                ${createDayTimeCard('friday', '週五')}
                ${createDayTimeCard('saturday', '週六')}
                ${createDayTimeCard('sunday', '週日')}
            </div>
            <div class="quick-actions">
                <button type="button" class="btn btn-sm btn-outline-primary" onclick="applyToAllDays()">
                    <i class="fas fa-copy"></i> 套用第一個時間到所有已選日期
                </button>
                <button type="button" class="btn btn-sm btn-outline-secondary" onclick="clearAllTimes()">
                    <i class="fas fa-eraser"></i> 清除所有時間
                </button>
            </div>
        </div>
    `;
    
    // 插入到原始欄位後面
    workingDaysField.parentNode.insertBefore(daysContainer, workingDaysField.nextSibling);
    
    // 載入現有值
    loadWorkingDaysValues();
    
    // 綁定變更事件
    daysContainer.querySelectorAll('input').forEach(input => {
        input.addEventListener('change', updateWorkingDaysValue);
    });
}

// 創建日期時間卡片
function createDayTimeCard(day, dayName) {
    return `
        <div class="day-time-card" data-day="${day}">
            <div class="day-header">
                <input type="checkbox" id="day-${day}" class="day-checkbox">
                <label for="day-${day}" class="day-label">${dayName}</label>
            </div>
            <div class="time-inputs" style="display: none;">
                <div class="time-row">
                    <label>開始:</label>
                    <input type="time" id="start-${day}" class="start-time" value="09:00">
                </div>
                <div class="time-row">
                    <label>結束:</label>
                    <input type="time" id="end-${day}" class="end-time" value="18:00">
                </div>
            </div>
        </div>
    `;
}

// 載入工作日值（新版：支援時間）
function loadWorkingDaysValues() {
    const workingDaysField = document.getElementById('id_working_days');
    let workingDays = {};
    
    try {
        const value = workingDaysField.value.trim();
        if (value) {
            const parsed = JSON.parse(value);
            // 支援舊格式（陣列）和新格式（物件）
            if (Array.isArray(parsed)) {
                // 舊格式：轉換為新格式
                parsed.forEach(day => {
                    workingDays[day] = {start: '09:00', end: '18:00'};
                });
            } else {
                workingDays = parsed;
            }
        }
    } catch (e) {
        console.log('解析工作日資料失敗，使用預設值');
        workingDays = {
            'monday': {start: '09:00', end: '18:00'},
            'tuesday': {start: '09:00', end: '18:00'},
            'wednesday': {start: '09:00', end: '18:00'},
            'thursday': {start: '09:00', end: '18:00'},
            'friday': {start: '09:00', end: '18:00'},
            'saturday': {start: '09:00', end: '18:00'}
        };
    }
    
    // 設定複選框和時間
    Object.keys(workingDays).forEach(day => {
        const checkbox = document.getElementById(`day-${day}`);
        const startTime = document.getElementById(`start-${day}`);
        const endTime = document.getElementById(`end-${day}`);
        const timeInputs = checkbox.closest('.day-time-card').querySelector('.time-inputs');
        
        if (checkbox && workingDays[day]) {
            checkbox.checked = true;
            timeInputs.style.display = 'block';
            
            if (startTime) startTime.value = workingDays[day].start;
            if (endTime) endTime.value = workingDays[day].end;
        }
    });
    
    // 綁定複選框變更事件
    document.querySelectorAll('.day-checkbox').forEach(checkbox => {
        checkbox.addEventListener('change', function() {
            const timeInputs = this.closest('.day-time-card').querySelector('.time-inputs');
            if (this.checked) {
                timeInputs.style.display = 'block';
                
                // 如果是第一次選擇，檢查是否要套用第一個時間
                const checkedDays = document.querySelectorAll('.day-checkbox:checked');
                if (checkedDays.length > 1) {
                    const firstDay = checkedDays[0].closest('.day-time-card');
                    const firstStart = firstDay.querySelector('.start-time').value;
                    const firstEnd = firstDay.querySelector('.end-time').value;
                    
                    if (confirm('是否要套用第一個工作日的時間到這個日期？')) {
                        const currentCard = this.closest('.day-time-card');
                        currentCard.querySelector('.start-time').value = firstStart;
                        currentCard.querySelector('.end-time').value = firstEnd;
                    }
                }
            } else {
                timeInputs.style.display = 'none';
            }
            updateWorkingDaysValue();
        });
    });
}

// 更新工作日值（新版：包含時間）
function updateWorkingDaysValue() {
    const workingDaysField = document.getElementById('id_working_days');
    const workingDays = {};
    
    document.querySelectorAll('.day-checkbox:checked').forEach(checkbox => {
        const dayCard = checkbox.closest('.day-time-card');
        const day = dayCard.dataset.day;
        const startTime = dayCard.querySelector('.start-time').value;
        const endTime = dayCard.querySelector('.end-time').value;
        
        workingDays[day] = {
            start: startTime,
            end: endTime
        };
    });
    
    workingDaysField.value = JSON.stringify(workingDays);
    console.log('📅 更新工作日時間:', workingDays);
}

// 套用第一個時間到所有已選日期
function applyToAllDays() {
    const checkedDays = document.querySelectorAll('.day-checkbox:checked');
    
    if (checkedDays.length === 0) {
        alert('請先選擇至少一個工作日');
        return;
    }
    
    const firstDay = checkedDays[0].closest('.day-time-card');
    const firstStart = firstDay.querySelector('.start-time').value;
    const firstEnd = firstDay.querySelector('.end-time').value;
    
    if (!firstStart || !firstEnd) {
        alert('請先設定第一個工作日的時間');
        return;
    }
    
    // 套用到所有已選日期
    checkedDays.forEach(checkbox => {
        const dayCard = checkbox.closest('.day-time-card');
        dayCard.querySelector('.start-time').value = firstStart;
        dayCard.querySelector('.end-time').value = firstEnd;
    });
    
    updateWorkingDaysValue();
    alert(`已套用時間 ${firstStart} - ${firstEnd} 到所有已選工作日`);
}

// 清除所有時間
function clearAllTimes() {
    if (confirm('確定要清除所有工作日的時間設定嗎？')) {
        document.querySelectorAll('.day-checkbox').forEach(checkbox => {
            checkbox.checked = false;
            const timeInputs = checkbox.closest('.day-time-card').querySelector('.time-inputs');
            timeInputs.style.display = 'none';
        });
        
        updateWorkingDaysValue();
    }
}

// 初始化休息時間界面
function initializeBreaksUI() {
    const breaksField = document.getElementById('id_breaks');
    if (!breaksField) return;
    
    console.log('⏰ 初始化休息時間界面');
    
    // 隱藏原始的 textarea
    breaksField.style.display = 'none';
    
    // 創建休息時間界面
    const breaksContainer = document.createElement('div');
    breaksContainer.className = 'breaks-container';
    breaksContainer.innerHTML = `
        <div class="breaks-section">
            <h4>休息時間設定</h4>
            <div id="breaks-list">
                <!-- 休息時間項目會在這裡動態生成 -->
            </div>
            <button type="button" class="btn btn-sm btn-outline-primary" onclick="addBreakTime()">
                <i class="fas fa-plus"></i> 新增休息時間
            </button>
        </div>
    `;
    
    // 插入到原始欄位後面
    breaksField.parentNode.insertBefore(breaksContainer, breaksField.nextSibling);
    
    // 載入現有值
    loadBreaksValues();
}

// 載入休息時間值
function loadBreaksValues() {
    const breaksField = document.getElementById('id_breaks');
    let breaks = [];
    
    try {
        const value = breaksField.value.trim();
        if (value) {
            breaks = JSON.parse(value);
        }
    } catch (e) {
        console.log('解析休息時間資料失敗，使用預設值');
        breaks = [{'start': '12:00', 'end': '13:00'}];
    }
    
    // 如果沒有休息時間，添加預設的午休時間
    if (breaks.length === 0) {
        breaks = [{'start': '12:00', 'end': '13:00'}];
    }
    
    // 渲染休息時間項目
    const breaksList = document.getElementById('breaks-list');
    breaksList.innerHTML = '';
    
    breaks.forEach((breakTime, index) => {
        addBreakTimeItem(breakTime, index);
    });
    
    updateBreaksValue();
}

// 新增休息時間項目
function addBreakTime() {
    const defaultBreak = {'start': '12:00', 'end': '13:00'};
    const breaksList = document.getElementById('breaks-list');
    const index = breaksList.children.length;
    
    addBreakTimeItem(defaultBreak, index);
    updateBreaksValue();
}

// 添加休息時間項目到界面
function addBreakTimeItem(breakTime, index) {
    const breaksList = document.getElementById('breaks-list');
    
    const breakItem = document.createElement('div');
    breakItem.className = 'break-time-item';
    breakItem.innerHTML = `
        <div class="break-time-row">
            <label>休息時間 ${index + 1}:</label>
            <input type="time" class="break-start" value="${breakTime.start}" onchange="updateBreaksValue()">
            <span>到</span>
            <input type="time" class="break-end" value="${breakTime.end}" onchange="updateBreaksValue()">
            <button type="button" class="btn btn-sm btn-outline-danger" onclick="removeBreakTime(this)">
                <i class="fas fa-trash"></i>
            </button>
        </div>
    `;
    
    breaksList.appendChild(breakItem);
}

// 移除休息時間項目
function removeBreakTime(button) {
    const breakItem = button.closest('.break-time-item');
    breakItem.remove();
    updateBreaksValue();
    
    // 重新編號
    const breaksList = document.getElementById('breaks-list');
    Array.from(breaksList.children).forEach((item, index) => {
        const label = item.querySelector('label');
        label.textContent = `休息時間 ${index + 1}:`;
    });
}

// 更新休息時間值
function updateBreaksValue() {
    const breaksField = document.getElementById('id_breaks');
    const breaks = [];
    
    document.querySelectorAll('.break-time-item').forEach(item => {
        const start = item.querySelector('.break-start').value;
        const end = item.querySelector('.break-end').value;
        
        if (start && end) {
            breaks.push({start, end});
        }
    });
    
    breaksField.value = JSON.stringify(breaks);
    console.log('⏰ 更新休息時間:', breaks);
}
