/**
 * 重新設計的預約系統 JavaScript
 * 流程：分店 → 服務人員 → 日期 → 時間 → 服務項目 → 確認
 */

let selectedBranch = null;

// 獲取公司代碼
function getCompanyCode() {
    const pathParts = window.location.pathname.split('/');
    const liffIndex = pathParts.indexOf('liff');
    return (liffIndex !== -1 && liffIndex + 1 < pathParts.length) ? pathParts[liffIndex + 1] : 'spa';
}

// 檢查用戶身份
function checkUserIdentity() {
    console.log('🔍 檢查用戶身份...');
    console.log('🔍 當前 URL:', window.location.href);
    console.log('🔍 當前路徑:', window.location.pathname);
    console.log('🔍 URL 參數:', window.location.search);

    const lineUserId = getLineUserId();
    console.log('🔍 獲取的 line_user_id:', lineUserId);

    if (!lineUserId) {
        console.log('⚠️ 沒有找到 line_user_id，等待 LIFF 身份認證...');
        // 不再立即跳轉到登入頁面，而是等待 LIFF 身份認證完成
        return false;
    } else {
        console.log('✅ 用戶身份驗證通過');
        return true;
    }
}
let selectedStaff = null;
let selectedDate = null;
let selectedTimeSlot = null;
let selectedRoom = null;
let selectedService = null;
let selectedPaymentMethod = null;

// 從 localStorage 載入用戶偏好
function loadUserPreferences() {
    const preferences = JSON.parse(localStorage.getItem('booking_preferences') || '{}');
    return preferences;
}

// 儲存用戶偏好
function saveUserPreferences(preferences) {
    localStorage.setItem('booking_preferences', JSON.stringify(preferences));
}

// 載入預約資料進行修改
async function loadAppointmentForModification(appointmentId) {
    console.log('🔧 載入預約資料進行修改:', appointmentId);

    try {
        // 從 API 獲取預約資料
        const response = await fetch(`/api/appointments/${appointmentId}/`);
        if (!response.ok) {
            throw new Error('無法載入預約資料');
        }

        const appointmentData = await response.json();
        console.log('📋 載入的預約資料:', appointmentData);

        // 解析時間資料
        const startDate = new Date(appointmentData.start_at);
        const endDate = new Date(appointmentData.end_at);

        // 預填表單資料
        selectedBranch = { id: appointmentData.branch.id, name: appointmentData.branch.name };
        selectedStaff = { id: appointmentData.staff.id, name: `${appointmentData.staff.user.first_name}${appointmentData.staff.user.last_name}` };
        selectedDate = startDate.toISOString().split('T')[0];
        selectedTimeSlot = {
            start_time: startDate.toTimeString().slice(0, 5),
            end_time: endDate.toTimeString().slice(0, 5),
            duration_minutes: Math.round((endDate - startDate) / (1000 * 60))
        };
        selectedRoom = { name: appointmentData.room.name };
        selectedService = { id: appointmentData.service.id, name: appointmentData.service.name };

        // 更新 UI 顯示
        console.log('✅ 預約資料載入成功，準備更新 UI');

        try {
            // 觸發分店選擇
            if (selectedBranch) {
                console.log('🔄 觸發分店選擇:', selectedBranch);
                handleBranchSelection();
            }

            // 觸發員工選擇
            if (selectedStaff) {
                console.log('🔄 觸發員工選擇:', selectedStaff);
                handleStaffSelection();
            }

            // 觸發日期選擇
            if (selectedDate) {
                console.log('🔄 觸發日期選擇:', selectedDate);
                handleDateSelection();
            }

            // 觸發時間選擇
            if (selectedTimeSlot) {
                console.log('🔄 觸發時間選擇:', selectedTimeSlot);
                handleTimeSelection();
            }

            // 觸發房間選擇
            if (selectedRoom) {
                console.log('🔄 觸發房間選擇:', selectedRoom);
                handleRoomSelection();
            }

            // 觸發服務選擇
            if (selectedService) {
                console.log('🔄 觸發服務選擇:', selectedService);
                handleServiceSelection();
            }

            console.log('✅ UI 更新完成');
        } catch (uiError) {
            console.error('❌ UI 更新失敗:', uiError);
            // 不要因為 UI 更新失敗就顯示錯誤，因為資料已經載入成功
        }

        // 顯示修改模式提示
        showModificationMode();

        // 儲存原始預約 ID 供後續使用
        window.modifyingAppointmentId = appointmentId;

        console.log('✅ 修改預約模式初始化完成');

    } catch (error) {
        console.error('❌ 載入預約資料失敗:', error);
        alert('載入預約資料失敗，請重試');
    }
}

// 顯示修改模式提示
function showModificationMode() {
    const title = document.querySelector('h2');
    if (title) {
        title.innerHTML = '<i class="fas fa-edit"></i> 修改預約';
    }

    // 添加修改模式提示
    const alertDiv = document.createElement('div');
    alertDiv.className = 'alert alert-info';
    alertDiv.innerHTML = '<i class="fas fa-info-circle"></i> 您正在修改現有預約，請選擇新的時間和服務項目。';
    document.querySelector('.row .col-12').insertBefore(alertDiv, document.querySelector('.row .col-12').firstChild);
}

// 頁面初始化 - 使用立即執行函數避免 DOMContentLoaded 衝突
(function () {
    console.log('🚀 預約系統初始化');

    // 保存 URL 參數中的 line_user_id 到 localStorage 和 sessionStorage
    const urlParams = new URLSearchParams(window.location.search);
    const lineUserId = urlParams.get('line_user_id');
    const customerName = urlParams.get('customer_name');

    if (lineUserId) {
        console.log('💾 保存 line_user_id 到本地儲存:', lineUserId);
        localStorage.setItem('line_user_id', lineUserId);
        sessionStorage.setItem('line_user_id', lineUserId);
    }

    if (customerName) {
        console.log('💾 保存 customer_name 到本地儲存:', customerName);
        localStorage.setItem('line_display_name', customerName);
        sessionStorage.setItem('line_display_name', customerName);
    }

    // 檢查用戶身份，如果沒有 line_user_id 則跳轉到登入頁面
    checkUserIdentity();

    // 等待 DOM 載入完成後再初始化其他功能
    if (document.readyState === 'loading') {
        document.addEventListener('DOMContentLoaded', function () {
            initializeBranchSelection();
            initializeServiceSelection();

            // 檢查是否為修改預約模式
            const modifyAppointmentId = urlParams.get('modify');
            if (modifyAppointmentId) {
                loadAppointmentForModification(modifyAppointmentId);
            }
        });
    } else {
        // DOM 已經載入完成，直接執行
        initializeBranchSelection();
        initializeServiceSelection();

        // 檢查是否為修改預約模式
        const modifyAppointmentId = urlParams.get('modify');
        if (modifyAppointmentId) {
            loadAppointmentForModification(modifyAppointmentId);
        }
    }
})();

// 初始化分店選擇
function initializeBranchSelection() {
    console.log('🔧 開始初始化分店選擇');

    const branchSelect = document.getElementById('branch-select');
    const autoSelectedBranch = document.getElementById('auto-selected-branch');

    console.log('🔍 元素檢查:', {
        branchSelect: branchSelect ? 'found' : 'not found',
        autoSelectedBranch: autoSelectedBranch ? 'found' : 'not found'
    });

    if (autoSelectedBranch) {
        console.log('🏪 個人工作室模式，自動選擇分店');

        // 個人工作室：自動選擇唯一分店
        const autoSelectedBranchName = document.getElementById('auto-selected-branch-name');

        selectedBranch = {
            id: autoSelectedBranch.value,
            name: autoSelectedBranchName ? autoSelectedBranchName.value : '工作室'
        };

        console.log('✅ 設定 selectedBranch:', selectedBranch);
        console.log('🏪 個人工作室，自動選擇分店:', selectedBranch.name);

        // 直接進入服務人員選擇
        console.log('🔄 準備載入員工列表...');
        loadStaffList();

    } else if (branchSelect) {
        console.log('🏢 多分店模式，設置下拉選單事件');

        // 多分店：使用下拉選單
        const preferences = loadUserPreferences();
        console.log('💾 用戶偏好:', preferences);

        if (preferences.preferredBranch) {
            branchSelect.value = preferences.preferredBranch;
            handleBranchSelection();
        }

        branchSelect.addEventListener('change', handleBranchSelection);
        console.log('✅ 分店選擇事件已綁定');
    } else {
        console.error('❌ 找不到分店選擇元素');
    }
}

function handleBranchSelection() {
    console.log('🔄 處理分店選擇');

    const branchSelect = document.getElementById('branch-select');
    const selectedOption = branchSelect.options[branchSelect.selectedIndex];

    console.log('📋 選擇狀態:', {
        value: branchSelect.value,
        selectedIndex: branchSelect.selectedIndex,
        optionText: selectedOption ? selectedOption.text : 'none'
    });

    if (branchSelect.value) {
        selectedBranch = {
            id: branchSelect.value,
            name: selectedOption.text,
            address: selectedOption.dataset.address
        };

        console.log('✅ 已選擇分店:', selectedBranch);

        // 儲存分店偏好
        const prefs = loadUserPreferences();
        prefs.preferredBranch = selectedBranch.id;
        saveUserPreferences(prefs);

        // 顯示選擇的分店資訊
        document.getElementById('branch-name').textContent = selectedBranch.name;
        document.getElementById('branch-address').textContent = selectedBranch.address;
        document.getElementById('selected-branch-info').style.display = 'block';

        console.log('🏪 選擇分店:', selectedBranch.name);

        // 載入服務人員
        loadStaffList();

        // 重置後續選擇
        resetSelections(['staff', 'datetime', 'services', 'confirm']);
    } else {
        console.log('⚠️ 未選擇分店');
        document.getElementById('selected-branch-info').style.display = 'none';
        resetSelections(['staff', 'datetime', 'services', 'confirm']);
    }
}

// 載入服務人員列表
async function loadStaffList() {
    if (!selectedBranch || !selectedBranch.id) {
        console.error('❌ selectedBranch 不存在');
        return;
    }

    const staffSelect = document.getElementById('staff-select');
    if (!staffSelect) {
        console.error('❌ 找不到 staff-select 元素');
        return;
    }

    staffSelect.innerHTML = '<option value="">載入中...</option>';

    try {
        const response = await fetch(`/api/staff/?branch_id=${selectedBranch.id}`);
        const data = await response.json();

        if (data.success) {
            console.log('✅ 載入員工資料成功:', data.staff.length, '個員工');
            populateStaffSelect(data.staff);
        } else {
            throw new Error(data.error || '載入員工失敗');
        }

    } catch (error) {
        console.error('❌ 載入服務人員失敗:', error);
        staffSelect.innerHTML = '<option value="">載入失敗，請重試</option>';
    }
}

function populateStaffSelect(staffList) {
    const staffSelect = document.getElementById('staff-select');
    const preferences = loadUserPreferences();

    // 按照已服務過的優先排序
    const sortedStaff = staffList.sort((a, b) => {
        if (a.has_served && !b.has_served) return -1;
        if (!a.has_served && b.has_served) return 1;
        return b.rating - a.rating;
    });

    let optionsHtml = '<option value="">請選擇服務人員</option>';
    sortedStaff.forEach(staff => {
        const priorityMark = staff.has_served ? ' ⭐' : '';
        const selected = preferences.preferredStaff == staff.id ? 'selected' : '';

        optionsHtml += `
            <option value="${staff.id}" 
                    data-rating="${staff.rating}" 
                    data-experience="${staff.experience_years}"
                    data-served="${staff.has_served}"
                    ${selected}>
                ${staff.name}${priorityMark}
            </option>
        `;
    });

    staffSelect.innerHTML = optionsHtml;

    // 如果有偏好服務人員，自動選擇
    if (preferences.preferredStaff) {
        staffSelect.value = preferences.preferredStaff;
        handleStaffSelection();
    }

    // 綁定選擇事件
    staffSelect.addEventListener('change', handleStaffSelection);

    // 顯示服務人員選擇區塊
    document.getElementById('staff-section').style.display = 'block';
}

function handleStaffSelection() {
    const staffSelect = document.getElementById('staff-select');
    const selectedOption = staffSelect.options[staffSelect.selectedIndex];

    if (staffSelect.value) {
        selectedStaff = {
            id: staffSelect.value,
            name: selectedOption.text.split(' (')[0], // 移除評分部分
            rating: selectedOption.dataset.rating,
            experience_years: selectedOption.dataset.experience,
            has_served: selectedOption.dataset.served === 'true'
        };

        // 儲存服務人員偏好
        const prefs = loadUserPreferences();
        prefs.preferredStaff = selectedStaff.id;
        saveUserPreferences(prefs);

        // 顯示選擇的服務人員資訊
        document.getElementById('staff-name').textContent = selectedStaff.name;
        // 評價功能暫未實作，隱藏相關 UI 更新
        // document.getElementById('staff-rating').textContent = selectedStaff.rating;
        // document.getElementById('staff-experience').textContent = selectedStaff.experience_years;

        const badge = selectedStaff.has_served ?
            '<span class="badge bg-warning text-dark ms-1"><i class="fas fa-star"></i> 已服務</span>' : '';
        document.getElementById('staff-badge').innerHTML = badge;

        document.getElementById('selected-staff-info').style.display = 'block';

        console.log('👨‍⚕️ 選擇服務人員:', selectedStaff.name);

        // 生成日期選擇器
        console.log('📅 準備顯示日期時間區塊');
        document.getElementById('datetime-section').style.display = 'block';

        // 檢查日期時間區塊是否正確顯示
        const datetimeSection = document.getElementById('datetime-section');
        console.log('📅 日期時間區塊狀態:', {
            exists: datetimeSection ? 'found' : 'not found',
            display: datetimeSection ? datetimeSection.style.display : 'N/A',
            visible: datetimeSection ? datetimeSection.offsetHeight > 0 : false
        });

        generateDatePicker();

        // 重置後續選擇（但不重置 datetime，因為我們剛剛顯示了它）
        resetSelections(['services', 'confirm']);
    } else {
        document.getElementById('selected-staff-info').style.display = 'none';
        resetSelections(['datetime', 'services', 'confirm']);
    }
}

// 處理日期選擇
function handleDateSelection() {
    if (selectedDate) {
        console.log('📅 處理日期選擇:', selectedDate);
        // 觸發日期選擇邏輯
        generateDatePicker();
        loadTimeSlots(selectedDate);
    }
}

// 處理時間選擇
function handleTimeSelection() {
    if (selectedTimeSlot) {
        console.log('⏰ 處理時間選擇:', selectedTimeSlot);
        // 觸發時間選擇邏輯
        // 這裡可以添加時間選擇的 UI 更新邏輯
    }
}

// 處理房間選擇
function handleRoomSelection() {
    if (selectedRoom) {
        console.log('🏠 處理房間選擇:', selectedRoom);

        // 等待房間卡片載入完成後再處理
        setTimeout(() => {
            const roomCards = document.querySelectorAll('.room-card');
            roomCards.forEach(card => {
                const roomData = JSON.parse(card.dataset.room);
                if (roomData.name === selectedRoom.name) {
                    // 更新卡片狀態
                    document.querySelectorAll('.room-card').forEach(c => {
                        c.classList.remove('border-primary', 'bg-light');
                        // 移除所有打勾圖示
                        const checkIcon = c.querySelector('.room-check-icon');
                        if (checkIcon) {
                            checkIcon.remove();
                        }
                    });

                    card.classList.add('border-primary', 'bg-light');

                    // 添加打勾圖示（在卡片下方）
                    const checkIcon = document.createElement('div');
                    checkIcon.className = 'room-check-icon text-center mt-2';
                    checkIcon.innerHTML = '<i class="fas fa-check-circle text-warning fa-lg"></i>';
                    card.appendChild(checkIcon);

                    console.log('✅ 房間選擇 UI 更新完成');
                }
            });
        }, 100);
    }
}

// 處理服務選擇
function handleServiceSelection() {
    if (selectedService) {
        console.log('🛍️ 處理服務選擇:', selectedService);

        // 等待服務卡片載入完成後再處理
        setTimeout(() => {
            const serviceCards = document.querySelectorAll('.service-card');
            serviceCards.forEach(card => {
                if (card.dataset.service === selectedService.id.toString()) {
                    // 更新卡片狀態
                    document.querySelectorAll('.service-card').forEach(c => {
                        c.classList.remove('border-primary', 'bg-light');
                        // 移除所有打勾圖示
                        const checkIcon = c.querySelector('.service-check-icon');
                        if (checkIcon) {
                            checkIcon.remove();
                        }
                    });

                    card.classList.add('border-primary', 'bg-light');

                    // 添加打勾圖示（在卡片下方）
                    const checkIcon = document.createElement('div');
                    checkIcon.className = 'service-check-icon text-center mt-2';
                    checkIcon.innerHTML = '<i class="fas fa-check-circle text-warning fa-lg"></i>';
                    card.appendChild(checkIcon);

                    console.log('✅ 服務選擇 UI 更新完成');
                }
            });
        }, 100);
    }
}

// 生成日期下拉選單
function generateDatePicker() {
    console.log('📅 開始生成日期下拉選單');

    const datePicker = document.getElementById('date-picker');
    const today = new Date();
    const oneMonthLater = new Date(today.getTime() + (30 * 24 * 60 * 60 * 1000));

    let optionsHtml = '<option value="">請選擇日期</option>';
    let dateCount = 0;
    const currentDate = new Date(today);

    while (currentDate <= oneMonthLater) {
        const dateStr = currentDate.toISOString().split('T')[0];
        const dayName = currentDate.toLocaleDateString('zh-TW', { weekday: 'long' });
        const dayNum = currentDate.getDate();
        const monthNum = currentDate.getMonth() + 1;

        // 跳過週日（假設週日不營業）
        if (currentDate.getDay() !== 0) {
            const displayText = `${monthNum}月${dayNum}日 (${dayName})`;
            optionsHtml += `<option value="${dateStr}">${displayText}</option>`;
            dateCount++;
        }

        currentDate.setDate(currentDate.getDate() + 1);
    }

    // 創建日期下拉選單
    const html = `
        <div class="mb-3">
            <select class="form-select" id="date-select">
                ${optionsHtml}
            </select>
        </div>
    `;

    datePicker.innerHTML = html;

    console.log('📅 生成日期選項數量:', dateCount);

    // 綁定日期選擇事件
    const dateSelect = document.getElementById('date-select');
    dateSelect.addEventListener('change', function () {
        selectedDate = this.value;

        if (selectedDate) {
            console.log('📅 選擇日期:', selectedDate);

            // 顯示時間選擇區塊
            document.getElementById('time-select-section').style.display = 'block';
            loadTimeSlots(selectedDate);
        } else {
            document.getElementById('time-select-section').style.display = 'none';
            resetSelections(['rooms', 'services', 'confirm']);
        }
    });
}

// 載入當日可用時間槽（手機日曆樣式）
async function loadTimeSlots(date) {
    const timeSelectContainer = document.getElementById('time-select-container');
    const loadingDiv = document.getElementById('time-loading');

    // 顯示載入狀態
    loadingDiv.style.display = 'block';
    timeSelectContainer.innerHTML = '';

    try {
        // 調用真實 API 獲取員工的詳細時間資訊
        let apiUrl = `/api/time-slots/?staff_id=${selectedStaff.id}&date=${date}`;

        // 如果是修改模式，排除原預約的時間
        if (window.modifyingAppointmentId) {
            apiUrl += `&exclude_appointment_id=${window.modifyingAppointmentId}`;
        }
        console.log('🔗 調用 API:', apiUrl);
        console.log('📋 選中的員工:', selectedStaff);

        const response = await fetch(apiUrl);
        console.log('📡 API 響應狀態:', response.status);

        const data = await response.json();
        console.log('📊 API 回應資料:', data);

        // 詳細調試信息
        if (data.time_slots) {
            console.log('🔍 所有時間槽詳情:');
            data.time_slots.forEach((slot, index) => {
                const status = slot.is_booked ? '🔴已預約' : (slot.is_break_time ? '🟡休息' : '🟢可用');
                console.log(`  ${index}: ${slot.start_time} - ${status}`);
                if (slot.booking_info) {
                    console.log(`    📋 預約資訊: ${slot.booking_info}`);
                }
                if (slot.is_booked && !slot.booking_info) {
                    console.warn(`    ⚠️ 警告: ${slot.start_time} 標記為已預約但無預約資訊`);
                }
            });

            // 統計已預約時間槽
            const bookedSlots = data.time_slots.filter(slot => slot.is_booked);
            console.log(`📊 已預約時間槽統計: ${bookedSlots.length} 個`);
            bookedSlots.forEach(slot => {
                console.log(`  🔴 ${slot.start_time}: ${slot.booking_info || '無資訊'}`);
            });

            // 移除測試標記，完全依賴後端數據
            console.log('📅 使用後端真實預約數據，不添加前端測試標記');
        }

        if (data.success) {
            if (data.is_working_day) {
                console.log('📅 載入時間槽資料:', data);
                displayCalendarTimeSlots(data);
            } else {
                timeSelectContainer.innerHTML = `
                    <div class="alert alert-warning">
                        <i class="fas fa-info-circle"></i> ${data.message}
                    </div>
                `;
            }
            loadingDiv.style.display = 'none';
        } else {
            throw new Error(data.error || '載入時間槽失敗');
        }

    } catch (error) {
        console.error('載入時間槽失敗:', error);
        timeSelectContainer.innerHTML = '<div class="text-danger">載入失敗，請重試</div>';
        loadingDiv.style.display = 'none';
    }
}

// 生成模擬時間槽資料
function generateMockTimeSlots(date) {
    const slots = [];
    const startHour = 9;
    const endHour = 18;

    for (let hour = startHour; hour < endHour; hour++) {
        for (let minute = 0; minute < 60; minute += 30) {
            const startTime = `${hour.toString().padStart(2, '0')}:${minute.toString().padStart(2, '0')}`;
            const endTime = `${(hour + 1).toString().padStart(2, '0')}:${minute.toString().padStart(2, '0')}`;

            // 隨機決定是否可用
            const isAvailable = Math.random() > 0.4;

            slots.push({
                start_time: startTime,
                end_time: endTime,
                is_available: isAvailable,
                staff_name: selectedStaff.name,
                room_name: `房間 ${Math.floor(Math.random() * 3) + 1}`
            });
        }
    }

    return slots;
}

// 顯示手機日曆樣式的時間槽（支援自由選擇時間段）
function displayCalendarTimeSlots(data) {
    const container = document.getElementById('time-select-container');

    if (data.time_slots.length === 0) {
        container.innerHTML = '<div class="text-muted">當日無工作時間</div>';
        return;
    }

    // 創建手機日曆樣式的時間表
    let html = `
        <div class="mobile-calendar-view">
            <div class="calendar-header">
                <h6>
                    <i class="fas fa-user-tie"></i> ${data.staff_name}
                    <span class="date-info">${data.date} (${data.work_start} - ${data.work_end})</span>
                </h6>
                <div class="time-stats">
                    <span class="stat-item available">${data.available_slots} 可預約</span>
                    <span class="stat-item booked">${data.booked_slots} 已預約</span>
                    <span class="stat-item break">${data.break_slots} 休息</span>
                </div>
            </div>
            
            <div class="time-selection-area">
                <div class="selection-instruction">
                    <i class="fas fa-hand-pointer"></i> 
                    點擊需要的時間段，可多選（時間必須連續）
                </div>
                
                <div class="time-grid-mobile">
    `;

    // 生成連續的時間軸（像手機日曆）
    data.time_slots.forEach((slot, index) => {
        let slotClass = 'time-slot-mobile';
        let statusIcon = '';
        let statusText = '';
        let clickable = '';

        // 優先檢查已預約狀態
        if (slot.is_booked) {
            slotClass += ' booked unavailable';
            statusIcon = '<i class="fas fa-user"></i>';
            statusText = slot.booking_info || '已預約';
            console.log(`🔴 前端標記 ${slot.start_time} 為已預約: ${statusText}`);
        } else if (slot.is_break_time) {
            slotClass += ' break unavailable';
            statusIcon = '<i class="fas fa-coffee"></i>';
            statusText = '休息';
        } else if (slot.is_available) {
            slotClass += ' available';
            statusIcon = '';
            clickable = `onclick="handleTimeSlotClick('${slot.start_time}', ${index})"`;
        } else {
            // 不可用但原因不明
            slotClass += ' unavailable';
            statusIcon = '<i class="fas fa-times"></i>';
            statusText = '不可用';
            console.warn(`⚠️ 時間槽 ${slot.start_time} 不可用，但原因不明: available=${slot.is_available}, booked=${slot.is_booked}, break=${slot.is_break_time}`);
        }

        html += `
            <div class="${slotClass}" 
                 data-time="${slot.start_time}" 
                 data-index="${index}"
                 data-available="${slot.is_available}"
                 ${clickable} 
                 title="${statusText}">
                <div class="time-label">${slot.start_time}</div>
                ${statusIcon ? `<div class="status-icon">${statusIcon}</div>` : ''}
                ${statusText ? `<div class="status-text">${statusText}</div>` : ''}
            </div>
        `;
    });

    html += `
                </div>
                
                <div class="selection-info" id="time-selection-info" style="display: none;">
                    <div class="selected-range">
                        <i class="fas fa-clock"></i>
                        已選擇：<span id="selected-start-time"></span> - <span id="selected-end-time"></span>
                        <span class="duration">（<span id="selected-duration"></span>）</span>
                    </div>
                    <button type="button" class="btn btn-primary btn-sm" onclick="confirmTimeSelection()">
                        <i class="fas fa-check"></i> 確認時間
                    </button>
                    <button type="button" class="btn btn-outline-secondary btn-sm" onclick="clearTimeSelection()">
                        <i class="fas fa-times"></i> 重新選擇
                    </button>
                </div>
            </div>
            
            <div class="time-legend-mobile">
                <div class="legend-row">
                    <div class="legend-item">
                        <span class="legend-dot available"></span>
                        <span>可預約</span>
                    </div>
                    <div class="legend-item">
                        <span class="legend-dot booked"></span>
                        <span>已預約</span>
                    </div>
                    <div class="legend-item">
                        <span class="legend-dot break"></span>
                        <span>休息</span>
                    </div>
                </div>
            </div>
        </div>
    `;

    container.innerHTML = html;

    // 初始化時間選擇狀態
    window.timeSelectionState = {
        startTime: null,
        endTime: null,
        startIndex: null,
        endIndex: null,
        isSelecting: false
    };
}

// 處理時間槽點擊（點擊式多選模式）
function handleTimeSlotClick(time, index) {
    const clickedSlot = document.querySelector(`[data-index="${index}"]`);

    // 檢查是否為不可用時間槽
    if (!clickedSlot.getAttribute('data-available') || clickedSlot.getAttribute('data-available') === 'false') {
        console.log('❌ 此時間槽不可選擇:', time);
        return;
    }

    // 初始化選擇狀態
    if (!window.selectedTimeSlots) {
        window.selectedTimeSlots = [];
    }

    // 檢查是否已選擇
    const existingIndex = window.selectedTimeSlots.findIndex(slot => slot.index === index);

    if (existingIndex >= 0) {
        // 取消選擇
        window.selectedTimeSlots.splice(existingIndex, 1);
        clickedSlot.classList.remove('selected-slot');
        console.log('❌ 取消選擇時間:', time);
    } else {
        // 添加選擇
        window.selectedTimeSlots.push({
            time: time,
            index: index
        });
        clickedSlot.classList.add('selected-slot');
        console.log('✅ 選擇時間:', time);
    }

    // 排序選擇的時間槽
    window.selectedTimeSlots.sort((a, b) => a.index - b.index);

    // 更新視覺效果
    updateTimeSlotSelection();

    // 顯示選擇結果
    if (window.selectedTimeSlots.length > 0) {
        showMultiTimeSelection();
    } else {
        hideTimeSelectionInfo();
    }
}

// 更新時間槽選擇的視覺效果
function updateTimeSlotSelection() {
    // 清除所有選擇狀態
    document.querySelectorAll('.time-slot-mobile').forEach(slot => {
        slot.classList.remove('selected-slot', 'range-start', 'range-middle', 'range-end');
    });

    // 重新應用選擇狀態
    window.selectedTimeSlots.forEach((slot, index) => {
        const slotElement = document.querySelector(`[data-index="${slot.index}"]`);
        if (slotElement) {
            slotElement.classList.add('selected-slot');

            // 添加範圍樣式
            if (window.selectedTimeSlots.length === 1) {
                slotElement.classList.add('range-start', 'range-end');
            } else if (index === 0) {
                slotElement.classList.add('range-start');
            } else if (index === window.selectedTimeSlots.length - 1) {
                slotElement.classList.add('range-end');
            } else {
                slotElement.classList.add('range-middle');
            }
        }
    });
}

// 顯示多重時間選擇結果
function showMultiTimeSelection() {
    if (window.selectedTimeSlots.length === 0) return;

    const startTime = window.selectedTimeSlots[0].time;
    const endTime = addMinutesToTime(window.selectedTimeSlots[window.selectedTimeSlots.length - 1].time, 30);
    const duration = calculateDurationFromSlots(window.selectedTimeSlots.length);

    document.getElementById('selected-start-time').textContent = startTime;
    document.getElementById('selected-end-time').textContent = endTime;
    document.getElementById('selected-duration').textContent = duration;
    document.getElementById('time-selection-info').style.display = 'block';

    // 更新確認按鈕狀態
    const confirmBtn = document.querySelector('#time-selection-info .btn-primary');
    confirmBtn.onclick = validateAndConfirmTimeSelection;
}

// 隱藏時間選擇資訊
function hideTimeSelectionInfo() {
    document.getElementById('time-selection-info').style.display = 'none';
}

// 驗證並確認時間選擇
function validateAndConfirmTimeSelection() {
    if (!window.selectedTimeSlots || window.selectedTimeSlots.length === 0) {
        showTimeSelectionError('請選擇至少一個時間段');
        return;
    }

    // 檢查時間連續性
    if (!areTimeSlotsConsecutive(window.selectedTimeSlots)) {
        showTimeSelectionError('選擇的時間必須連續，請重新選擇');
        return;
    }

    // 確認選擇
    const startTime = window.selectedTimeSlots[0].time;
    const endTime = addMinutesToTime(window.selectedTimeSlots[window.selectedTimeSlots.length - 1].time, 30);
    const durationMinutes = window.selectedTimeSlots.length * 30;

    selectedTimeSlot = {
        start_time: startTime,
        end_time: endTime,
        duration_minutes: durationMinutes
    };

    console.log('✅ 確認時間選擇:', selectedTimeSlot);

    // 顯示房間選擇區塊
    document.getElementById('rooms-section').style.display = 'block';
    loadAvailableRooms(selectedDate, selectedTimeSlot);
}

// 檢查時間槽是否連續
function areTimeSlotsConsecutive(slots) {
    if (slots.length <= 1) return true;

    for (let i = 1; i < slots.length; i++) {
        if (slots[i].index !== slots[i - 1].index + 1) {
            return false;
        }
    }
    return true;
}

// 計算時長（基於槽數）
function calculateDurationFromSlots(slotCount) {
    const totalMinutes = slotCount * 30;
    const hours = Math.floor(totalMinutes / 60);
    const minutes = totalMinutes % 60;

    if (hours > 0 && minutes > 0) {
        return `${hours}小時${minutes}分鐘`;
    } else if (hours > 0) {
        return `${hours}小時`;
    } else {
        return `${minutes}分鐘`;
    }
}

// 給時間添加分鐘數
function addMinutesToTime(timeStr, minutes) {
    const [hours, mins] = timeStr.split(':').map(Number);
    const date = new Date();
    date.setHours(hours, mins + minutes, 0, 0);
    return date.toTimeString().slice(0, 5);
}

// 檢查時間範圍是否有效（不包含已預約或休息時間）
function isTimeRangeValid(startIndex, endIndex) {
    for (let i = startIndex; i <= endIndex; i++) {
        const slot = document.querySelector(`[data-index="${i}"]`);
        if (!slot || slot.getAttribute('data-available') === 'false') {
            return false;
        }
    }
    return true;
}

// 顯示時間選擇錯誤
function showTimeSelectionError(message) {
    const hintElement = document.querySelector('.selection-instruction');
    hintElement.innerHTML = `<i class="fas fa-exclamation-triangle"></i> ${message}`;
    hintElement.classList.add('error');

    // 3秒後恢復正常提示
    setTimeout(() => {
        hintElement.innerHTML = `<i class="fas fa-hand-pointer"></i> 點擊開始時間，再點擊結束時間來選擇服務時段`;
        hintElement.classList.remove('error');
    }, 3000);
}

// 高亮時間範圍
function highlightTimeRange(startIndex, endIndex) {
    document.querySelectorAll('.time-slot-mobile').forEach((slot, index) => {
        slot.classList.remove('selected', 'range-start', 'range-middle', 'range-end');

        if (index === startIndex) {
            slot.classList.add('range-start');
        } else if (index === endIndex) {
            slot.classList.add('range-end');
        } else if (index > startIndex && index < endIndex) {
            slot.classList.add('range-middle');
        }
    });
}

// 顯示時間選擇提示
function showTimeSelectionHint(message) {
    const hintElement = document.querySelector('.selection-instruction');
    hintElement.innerHTML = `<i class="fas fa-hand-pointer"></i> ${message}`;
    hintElement.classList.add('active');
}

// 顯示時間選擇結果
function showTimeSelectionResult(startTime, endTime, duration) {
    document.getElementById('selected-start-time').textContent = startTime;
    document.getElementById('selected-end-time').textContent = endTime;
    document.getElementById('selected-duration').textContent = duration;
    document.getElementById('time-selection-info').style.display = 'block';
}

// 計算時長
function calculateDuration(startTime, endTime) {
    const start = new Date(`2000-01-01 ${startTime}`);
    const end = new Date(`2000-01-01 ${endTime}`);
    const diffMs = end - start;
    const diffMins = Math.floor(diffMs / (1000 * 60));

    const hours = Math.floor(diffMins / 60);
    const minutes = diffMins % 60;

    if (hours > 0 && minutes > 0) {
        return `${hours}小時${minutes}分鐘`;
    } else if (hours > 0) {
        return `${hours}小時`;
    } else {
        return `${minutes}分鐘`;
    }
}

// 確認時間選擇
function confirmTimeSelection() {
    const state = window.timeSelectionState;

    selectedTimeSlot = {
        start_time: state.startTime,
        end_time: state.endTime,
        duration_minutes: calculateDurationMinutes(state.startTime, state.endTime)
    };

    console.log('✅ 確認時間選擇:', selectedTimeSlot);

    // 顯示房間選擇區塊
    document.getElementById('rooms-section').style.display = 'block';
    loadAvailableRooms(selectedDate, selectedTimeSlot);
}

// 清除時間選擇
function clearTimeSelection() {
    // 清除多選狀態
    window.selectedTimeSlots = [];

    // 清除視覺狀態
    document.querySelectorAll('.time-slot-mobile').forEach(slot => {
        slot.classList.remove('selected-slot', 'selected', 'range-start', 'range-middle', 'range-end');
    });

    // 隱藏選擇資訊
    hideTimeSelectionInfo();

    // 重置提示
    const instructionElement = document.querySelector('.selection-instruction');
    if (instructionElement) {
        instructionElement.innerHTML = `
            <i class="fas fa-hand-pointer"></i> 點擊需要的時間段，可多選（時間必須連續）
        `;
        instructionElement.classList.remove('active', 'error');
    }
}

// 計算時長（分鐘）
function calculateDurationMinutes(startTime, endTime) {
    const start = new Date(`2000-01-01 ${startTime}`);
    const end = new Date(`2000-01-01 ${endTime}`);
    return Math.floor((end - start) / (1000 * 60));
}

// 顯示時間下拉選單（保留作為備用）
function displayTimeDropdown(timeSlots) {
    const container = document.getElementById('time-select-container');

    if (timeSlots.length === 0) {
        container.innerHTML = '<div class="text-muted">當日無可用時間</div>';
        return;
    }

    // 只顯示可用的時間槽
    const availableSlots = timeSlots.filter(slot => slot.is_available);

    if (availableSlots.length === 0) {
        container.innerHTML = '<div class="text-muted">當日無可用時間</div>';
        return;
    }

    let optionsHtml = '<option value="">請選擇時間</option>';
    availableSlots.forEach(slot => {
        const slotJson = JSON.stringify(slot);
        optionsHtml += `
            <option value='${slotJson}'>
                ${slot.start_time} - ${slot.end_time}
            </option>
        `;
    });

    const html = `
        <div class="mb-3">
            <select class="form-select" id="time-select">
                ${optionsHtml}
            </select>
        </div>
    `;

    container.innerHTML = html;

    // 綁定時間選擇事件
    const timeSelect = document.getElementById('time-select');
    timeSelect.addEventListener('change', function () {
        if (this.value) {
            selectedTimeSlot = JSON.parse(this.value);
            console.log('⏰ 選擇時間:', selectedTimeSlot.start_time);

            // 顯示房間選擇區塊
            document.getElementById('rooms-section').style.display = 'block';
            loadAvailableRooms(selectedDate, selectedTimeSlot);
        } else {
            document.getElementById('rooms-section').style.display = 'none';
            resetSelections(['rooms', 'services', 'confirm']);
        }
    });
}

// 載入可用房間
async function loadAvailableRooms(date, timeSlot) {
    console.log('🏠 載入可用房間', { date, timeSlot });

    if (!selectedBranch || !timeSlot) {
        console.error('❌ 缺少必要資訊:', { selectedBranch, timeSlot });
        return;
    }

    try {
        // 計算結束時間
        const startTime = timeSlot.start_time;
        const duration = timeSlot.duration_minutes || 60; // 預設60分鐘
        const endTime = addMinutesToTime(startTime, duration);

        console.log('🕐 計算時間範圍:', { startTime, endTime, duration });

        // 構建 API URL
        let apiUrl = `/api/rooms/availability/?branch_id=${selectedBranch.id}&date=${date}&start_time=${startTime}&end_time=${endTime}`;

        // 如果是修改模式，排除原預約
        if (window.modifyingAppointmentId) {
            apiUrl += `&exclude_appointment_id=${window.modifyingAppointmentId}`;
        }

        console.log('🌐 請求房間可用性 API:', apiUrl);

        const response = await fetch(apiUrl);
        if (!response.ok) {
            throw new Error(`API 請求失敗: ${response.status}`);
        }

        const data = await response.json();
        console.log('📋 房間可用性資料:', data);

        if (data.success) {
            displayRoomCards(data.rooms);
        } else {
            throw new Error(data.error || '獲取房間可用性失敗');
        }

    } catch (error) {
        console.error('❌ 載入房間失敗:', error);

        // 顯示錯誤訊息
        const container = document.getElementById('rooms-container');
        container.innerHTML = `
            <div class="col-12">
                <div class="alert alert-danger">
                    <i class="fas fa-exclamation-triangle"></i>
                    載入房間資料失敗: ${error.message}
                </div>
            </div>
        `;
    }
}

// 顯示房間卡片
function displayRoomCards(rooms) {
    const container = document.getElementById('rooms-container');

    let html = '';
    rooms.forEach(room => {
        const availableClass = room.is_available ? 'border-success' : 'border-secondary';
        const disabledClass = room.is_available ? '' : 'disabled';
        const statusIcon = room.is_available ? 'fas fa-check-circle text-success' : 'fas fa-times-circle text-secondary';
        const statusText = room.is_available ? '可預約' : '已滿';

        html += `
            <div class="col-md-6 mb-3">
                <div class="card room-card h-100 ${availableClass} ${disabledClass}" 
                     data-room='${JSON.stringify(room)}' 
                     style="${room.is_available ? 'cursor: pointer;' : 'opacity: 0.6;'}">
                    <div class="card-body">
                        <div class="d-flex justify-content-between align-items-start mb-2">
                            <h6 class="card-title mb-0">${room.name}</h6>
                            <span class="badge ${room.is_available ? 'bg-success' : 'bg-secondary'}">
                                <i class="${statusIcon}"></i> ${statusText}
                            </span>
                        </div>
                        <p class="card-text">
                            <small class="text-muted">
                                <i class="fas fa-home"></i> ${room.type} | 
                                <i class="fas fa-users"></i> 容納 ${room.capacity} 人
                            </small>
                        </p>
                        <div class="amenities">
                            ${room.amenities.map(amenity =>
            `<span class="badge bg-light text-dark me-1">${amenity}</span>`
        ).join('')}
                        </div>
                    </div>
                </div>
            </div>
        `;
    });

    container.innerHTML = html;

    // 綁定房間選擇事件
    document.querySelectorAll('.room-card:not(.disabled)').forEach(card => {
        card.addEventListener('click', function () {
            const roomData = JSON.parse(this.dataset.room);
            selectedRoom = roomData;

            // 更新卡片狀態
            document.querySelectorAll('.room-card').forEach(c => {
                c.classList.remove('border-primary', 'bg-light');
                // 移除所有打勾圖示
                const checkIcon = c.querySelector('.room-check-icon');
                if (checkIcon) {
                    checkIcon.remove();
                }
            });
            this.classList.add('border-primary', 'bg-light');

            // 添加打勾圖示（在卡片下方）
            const checkIcon = document.createElement('div');
            checkIcon.className = 'room-check-icon text-center mt-2';
            checkIcon.innerHTML = '<i class="fas fa-check-circle text-warning fa-lg"></i>';
            this.appendChild(checkIcon);

            console.log('🏠 選擇房間:', selectedRoom.name);

            // 顯示服務項目選擇
            document.getElementById('services-section').style.display = 'block';
        });
    });
}

// 初始化服務項目選擇
function initializeServiceSelection() {
    document.querySelectorAll('.service-card').forEach(card => {
        card.addEventListener('click', function () {
            selectedService = {
                id: this.dataset.service,
                name: this.querySelector('h6').textContent,
                price: this.dataset.price,
                duration: this.dataset.duration
            };

            // 更新選中狀態
            document.querySelectorAll('.service-card').forEach(c => {
                c.classList.remove('border-primary', 'bg-light');
                // 移除所有打勾圖示
                const checkIcon = c.querySelector('.service-check-icon');
                if (checkIcon) {
                    checkIcon.remove();
                }
            });
            this.classList.add('border-primary', 'bg-light');

            // 添加打勾圖示（在卡片下方）
            const checkIcon = document.createElement('div');
            checkIcon.className = 'service-check-icon text-center mt-2';
            checkIcon.innerHTML = '<i class="fas fa-check-circle text-warning fa-lg"></i>';
            this.appendChild(checkIcon);

            console.log('💆‍♀️ 選擇服務:', selectedService.name);

            // 顯示確認區塊
            updateConfirmationInfo();
            document.getElementById('confirm-section').style.display = 'block';
        });
    });
}

// 更新確認資訊
function updateConfirmationInfo() {
    document.getElementById('confirm-branch').textContent = selectedBranch.name;
    document.getElementById('confirm-service').textContent = selectedService.name;
    document.getElementById('confirm-staff').textContent = selectedStaff.name;
    document.getElementById('confirm-date').textContent = selectedDate;
    document.getElementById('confirm-time').textContent = `${selectedTimeSlot.start_time} - ${selectedTimeSlot.end_time}`;
    document.getElementById('confirm-room').textContent = selectedRoom.name;
    document.getElementById('confirm-duration').textContent = `${selectedService.duration} 分鐘`;
    document.getElementById('confirm-price').textContent = `$${selectedService.price}`;

    // 載入付款方式
    loadPaymentMethods();
}

// 載入付款方式
async function loadPaymentMethods() {
    try {
        const response = await fetch('/api/payment-methods/');
        const data = await response.json();

        if (data.success) {
            const container = document.getElementById('payment-methods');
            container.innerHTML = '';

            data.payment_methods.forEach(method => {
                const btn = document.createElement('button');
                btn.className = 'btn btn-outline-secondary payment-method-btn w-100 mb-2';
                btn.innerHTML = `
                    <i class="${method.icon}"></i>
                    ${method.name}
                `;
                btn.onclick = () => selectPaymentMethod(method);
                container.appendChild(btn);
            });
        }
    } catch (error) {
        console.error('載入付款方式失敗:', error);
    }
}

// 選擇付款方式
function selectPaymentMethod(method) {
    selectedPaymentMethod = method;

    // 更新按鈕狀態
    document.querySelectorAll('.payment-method-btn').forEach(btn => {
        btn.classList.remove('btn-primary');
        btn.classList.add('btn-outline-secondary');
    });
    event.target.classList.remove('btn-outline-secondary');
    event.target.classList.add('btn-primary');

    console.log('💳 選擇付款方式:', method.name);
}

// 重置選擇狀態
function resetSelections(sections) {
    sections.forEach(section => {
        const element = document.getElementById(`${section}-section`);
        if (element) element.style.display = 'none';
    });

    if (sections.includes('staff')) selectedStaff = null;
    if (sections.includes('datetime')) {
        selectedDate = null;
        selectedTimeSlot = null;
    }
    if (sections.includes('rooms')) selectedRoom = null;
    if (sections.includes('services')) selectedService = null;
    if (sections.includes('confirm')) {
        document.getElementById('confirm-section').style.display = 'none';
    }
}

// 修改預約到後台資料庫
async function modifyAppointmentInDatabase(appointmentId) {
    const modifyData = {
        start_at: `${selectedDate}T${selectedTimeSlot.start_time}:00+08:00`,
        end_at: `${selectedDate}T${selectedTimeSlot.end_time}:00+08:00`,
        staff_id: selectedStaff.id,
        service_id: selectedService.id
    };

    console.log('📋 修改預約資料到資料庫:', modifyData);

    // 獲取並驗證 CSRF Token
    const csrfToken = getCsrfToken();
    if (!csrfToken) {
        console.error('❌ CSRF Token 為空，無法修改預約');
        return {
            success: false,
            error: 'CSRF Token 獲取失敗，請重新整理頁面'
        };
    }

    try {
        const response = await fetch(`/api/appointments/${appointmentId}/modify/`, {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
                'X-CSRFToken': csrfToken
            },
            body: JSON.stringify(modifyData)
        });

        console.log('📡 修改預約響應:', {
            status: response.status,
            statusText: response.statusText
        });

        const result = await response.json();

        if (response.ok && result.success) {
            console.log('✅ 預約修改成功:', result);
            return {
                success: true,
                data: result,
                message: result.message
            };
        } else {
            console.error('❌ 預約修改失敗:', result);
            return {
                success: false,
                error: result.error || '修改預約失敗'
            };
        }
    } catch (error) {
        console.error('❌ 修改預約請求失敗:', error);
        return {
            success: false,
            error: '網路錯誤，請重試'
        };
    }
}

// 提交預約到後台資料庫
async function submitBookingToDatabase() {
    // 檢查是否為修改預約模式
    const urlParams = new URLSearchParams(window.location.search);
    const modifyAppointmentId = urlParams.get('modify');

    if (modifyAppointmentId || window.modifyingAppointmentId) {
        // 修改預約模式
        const appointmentId = modifyAppointmentId || window.modifyingAppointmentId;
        return await modifyAppointmentInDatabase(appointmentId);
    }

    // 新增預約模式
    const bookingData = {
        branch_id: selectedBranch.id,
        staff_id: selectedStaff.id,
        service_id: selectedService.id,
        booking_date: selectedDate,
        start_time: selectedTimeSlot.start_time,
        end_time: selectedTimeSlot.end_time,
        duration_minutes: selectedTimeSlot.duration_minutes,
        room_name: selectedRoom.name,
        // 加入 LINE 用戶資訊
        line_user_id: getLineUserId(),
        customer_name: getCustomerName(),
        customer_phone: getCustomerPhone(),
        customer_email: getCustomerEmail(),
        // 加入付款方式
        payment_method: selectedPaymentMethod ? selectedPaymentMethod.payment_type : null
    };

    console.log('📋 提交預約資料到資料庫:', bookingData);
    console.log('🔍 客戶資訊詳情:');
    console.log('  - line_user_id:', getLineUserId());
    console.log('  - customer_name:', getCustomerName());
    console.log('  - customer_phone:', getCustomerPhone());
    console.log('  - customer_email:', getCustomerEmail());

    // 獲取並驗證 CSRF Token
    const csrfToken = getCsrfToken();
    if (!csrfToken) {
        console.error('❌ CSRF Token 為空，無法提交預約');
        return {
            success: false,
            error: 'CSRF Token 獲取失敗，請重新整理頁面'
        };
    }

    try {
        const response = await fetch('/api/booking/submit/', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
                'X-CSRFToken': csrfToken
            },
            body: JSON.stringify(bookingData)
        });

        console.log('📡 預約提交響應:', {
            status: response.status,
            statusText: response.statusText,
            headers: Object.fromEntries(response.headers.entries())
        });

        const result = await response.json();
        console.log('🔍 後端返回的完整數據:', result);
        console.log('🔍 後端返回的 message:', result.message);

        if (response.ok && result.success) {
            console.log('✅ 預約成功:', result);
            return {
                success: true,
                data: result.appointment_details,
                message: result.message
            };
        } else {
            console.error('❌ 預約失敗:', {
                status: response.status,
                statusText: response.statusText,
                error: result.error,
                result: result
            });

            // 特殊處理不同的錯誤狀態
            let errorMessage = result.error || '預約失敗';
            if (response.status === 409) {
                errorMessage = '該時段已有預約，請重新選擇時間';
            } else if (response.status === 403) {
                errorMessage = 'CSRF 驗證失敗，請重新整理頁面';
            } else if (response.status === 400) {
                errorMessage = '預約資料有誤：' + (result.error || '請檢查輸入資料');
            }

            return {
                success: false,
                error: errorMessage
            };
        }

    } catch (error) {
        console.error('❌ 網路錯誤:', error);
        return {
            success: false,
            error: '網路連接失敗，請檢查網路連接'
        };
    }
}

// 獲取 CSRF Token
function getCsrfToken() {
    console.log('🔐 開始獲取 CSRF Token');

    // 優先從 meta 標籤獲取
    const metaToken = document.querySelector('meta[name="csrf-token"]');
    if (metaToken) {
        const token = metaToken.getAttribute('content');
        console.log('✅ 從 meta 標籤獲取 CSRF Token:', token.substring(0, 10) + '...');
        return token;
    }

    // 從表單中的隱藏欄位獲取
    const hiddenToken = document.querySelector('[name=csrfmiddlewaretoken]');
    if (hiddenToken) {
        const token = hiddenToken.value;
        console.log('✅ 從隱藏欄位獲取 CSRF Token:', token.substring(0, 10) + '...');
        return token;
    }

    // 從 cookie 獲取
    const cookies = document.cookie.split(';');
    for (let cookie of cookies) {
        const [name, value] = cookie.trim().split('=');
        if (name === 'csrftoken') {
            console.log('✅ 從 Cookie 獲取 CSRF Token:', value.substring(0, 10) + '...');
            return value;
        }
    }

    console.error('❌ 找不到 CSRF Token');
    console.log('🔍 當前頁面的 meta 標籤:', document.querySelectorAll('meta'));
    console.log('🔍 當前頁面的 cookies:', document.cookie);
    return '';
}

// 獲取 LINE 用戶 ID
function getLineUserId() {
    console.log('🔍 開始獲取 LINE 用戶 ID...');

    // 嘗試從 localStorage 獲取
    const localStorageUserId = localStorage.getItem('line_user_id');
    console.log('🔍 localStorage 檢查:', {
        'line_user_id': localStorageUserId
    });

    if (localStorageUserId) {
        console.log('✅ 從 localStorage 獲取 LINE 用戶 ID:', localStorageUserId);
        return localStorageUserId;
    }

    // 嘗試從 sessionStorage 獲取
    const sessionStorageUserId = sessionStorage.getItem('line_user_id');
    console.log('🔍 sessionStorage 檢查:', {
        'line_user_id': sessionStorageUserId
    });

    if (sessionStorageUserId) {
        console.log('✅ 從 sessionStorage 獲取 LINE 用戶 ID:', sessionStorageUserId);
        return sessionStorageUserId;
    }

    // 嘗試從 URL 參數獲取
    const urlParams = new URLSearchParams(window.location.search);
    const lineUserId = urlParams.get('line_user_id');
    console.log('🔍 URL 參數檢查:', {
        '完整 URL': window.location.href,
        '查詢參數': window.location.search,
        'line_user_id': lineUserId
    });

    if (lineUserId) {
        console.log('✅ 從 URL 參數獲取 LINE 用戶 ID:', lineUserId);
        return lineUserId;
    }

    console.warn('⚠️ 無法獲取 LINE 用戶 ID');
    return null;
}

// 獲取客戶姓名
function getCustomerName() {
    // 嘗試從 localStorage 獲取
    const localStorageName = localStorage.getItem('line_display_name');
    if (localStorageName) {
        console.log('✅ 從 localStorage 獲取客戶姓名:', localStorageName);
        return localStorageName;
    }

    // 嘗試從 sessionStorage 獲取
    const sessionStorageName = sessionStorage.getItem('line_display_name');
    if (sessionStorageName) {
        console.log('✅ 從 sessionStorage 獲取客戶姓名:', sessionStorageName);
        return sessionStorageName;
    }

    // 嘗試從 URL 參數獲取
    const urlParams = new URLSearchParams(window.location.search);
    const customerName = urlParams.get('customer_name');
    if (customerName) {
        console.log('✅ 從 URL 參數獲取客戶姓名:', customerName);
        return customerName;
    }

    // 預設值
    console.log('ℹ️ 使用預設客戶姓名');
    return 'LINE預約客戶';
}

// 獲取客戶電話
function getCustomerPhone() {
    // 嘗試從 URL 參數獲取
    const urlParams = new URLSearchParams(window.location.search);
    const customerPhone = urlParams.get('customer_phone');
    if (customerPhone) {
        console.log('✅ 從 URL 參數獲取客戶電話:', customerPhone);
        return customerPhone;
    }

    // 預設值
    console.log('ℹ️ 使用預設客戶電話');
    return '0000000000';
}

// 獲取客戶信箱
function getCustomerEmail() {
    // 嘗試從 URL 參數獲取
    const urlParams = new URLSearchParams(window.location.search);
    const customerEmail = urlParams.get('customer_email');
    if (customerEmail) {
        console.log('✅ 從 URL 參數獲取客戶信箱:', customerEmail);
        return customerEmail;
    }

    // 預設值
    console.log('ℹ️ 使用預設客戶信箱');
    return 'line@booking.com';
}

// 提交預約
document.addEventListener('DOMContentLoaded', function () {
    const submitButton = document.getElementById('submit-booking');
    if (submitButton) {
        submitButton.addEventListener('click', async function () {
            console.log('🔄 開始提交預約');

            const originalText = this.innerHTML;
            this.innerHTML = '<div class="spinner-border spinner-border-sm"></div> 處理中...';
            this.disabled = true;

            try {
                const result = await submitBookingToDatabase();

                if (result.success) {
                    console.log('🔍 檢查後端返回的訊息:', result.message);

                    if (result.message && (result.message.includes('點數餘額不足') || result.message.includes('點數不足'))) {
                        console.log('⚠️ 檢測到點數不足警告');
                        showPointsWarning();
                    }

                    showBookingSuccess(result.data);

                    const canSyncNode = document.getElementById('can-sync-google-calendar');
                    const canSync = canSyncNode ? canSyncNode.value === 'true' : false;

                    if (canSync) {
                        setTimeout(() => {
                            const isIOS = /iPad|iPhone|iPod/.test(navigator.userAgent) && !window.MSStream;
                            const promptText = isIOS ? '預約成功！是否要將此預約同步到您的手機日曆？' : '預約成功！是否要將此預約同步到您的 Google 日曆？';
                            const userConfirmed = confirm(promptText);

                            if (userConfirmed) {
                                try {
                                    const appointmentData = result.data;
                                    const eventText = encodeURIComponent(`${appointmentData.service} - ${appointmentData.branch}`);
                                    const eventDetails = encodeURIComponent(`服務人員: ${appointmentData.staff}\n預約編號: #${appointmentData.id}\n房間: ${appointmentData.room}`);
                                    const eventLocation = encodeURIComponent(appointmentData.branch);
                                    const startTime = formatCalendarDate(appointmentData.date, appointmentData.start_time);
                                    const endTime = formatCalendarDate(appointmentData.date, appointmentData.end_time);
                                    const googleUrl = `https://calendar.google.com/calendar/render?action=TEMPLATE&text=${eventText}&dates=${startTime}/${endTime}&details=${eventDetails}&location=${eventLocation}`;

                                    const companyCode = getCompanyCode();
                                    const backendIcsUrl = `/liff/${companyCode}/appointments/${appointmentData.id}/ics/`;

                                    if (isIOS) {
                                        if (typeof liff !== 'undefined' && liff.isInClient()) {
                                            liff.openWindow({ url: window.location.origin + backendIcsUrl, external: true });
                                        } else {
                                            window.location.href = backendIcsUrl;
                                        }
                                    } else {
                                        if (typeof liff !== 'undefined' && liff.isInClient()) {
                                            liff.openWindow({ url: googleUrl, external: true });
                                        } else {
                                            window.open(googleUrl, '_blank');
                                        }
                                    }
                                } catch (err) {
                                    console.error('❌ 生成日曆連結失敗:', err);
                                }
                            }
                        }, 800);
                    }
                } else {
                    alert(`預約失敗：${result.error}`);
                }
            } catch (error) {
                console.error('❌ 預約提交過程發生錯誤:', error);
                alert('預約提交失敗，請檢查網路連線後再試一次。');
            } finally {
                this.innerHTML = originalText;
                this.disabled = false;
            }
        });
    }
});

// 顯示點數不足警告
function showPointsWarning() {
    const warningHtml = `
        <div id="points-warning-modal" class="modal fade show" style="display: block; background-color: rgba(0,0,0,0.5);" tabindex="-1">
            <div class="modal-dialog modal-dialog-centered">
                <div class="modal-content">
                    <div class="modal-header bg-warning text-dark">
                        <h5 class="modal-title">
                            <i class="fas fa-exclamation-triangle"></i> 點數不足警告
                        </h5>
                    </div>
                    <div class="modal-body">
                        <p class="mb-3">您的點數餘額不足，但預約仍可繼續進行。</p>
                        <p class="text-muted small">請盡快補充點數以確保服務正常進行。</p>
                    </div>
                    <div class="modal-footer">
                        <button type="button" class="btn btn-warning" onclick="closePointsWarning()">
                            <i class="fas fa-check"></i> 我知道了
                        </button>
                    </div>
                </div>
            </div>
        </div>
    `;
    document.body.insertAdjacentHTML('beforeend', warningHtml);
    setTimeout(() => {
        closePointsWarning();
    }, 3000);
}

// 關閉點數警告
function closePointsWarning() {
    const modal = document.getElementById('points-warning-modal');
    if (modal) modal.remove();
}

// 格式化日期格式 (YYYYMMDDTHHMMSSZ)
function formatCalendarDate(dateStr, timeStr) {
    const dateParts = dateStr.split('-');
    const timeParts = timeStr.split(':');
    const date = new Date(dateParts[0], dateParts[1] - 1, dateParts[2], timeParts[0], timeParts[1]);
    return date.toISOString().replace(/[-:]/g, '').split('.')[0] + 'Z';
}

// 產生 ICS 檔案內容 (支援 iOS/System Calendar)
function generateIcsDataUri(appointmentData) {
    const start = formatCalendarDate(appointmentData.date, appointmentData.start_time);
    const end = formatCalendarDate(appointmentData.date, appointmentData.end_time);
    const summary = `${appointmentData.service} - ${appointmentData.branch}`;
    const description = `服務人員: ${appointmentData.staff}\\n預約編號: #${appointmentData.id}\\n房間: ${appointmentData.room}`;
    const location = appointmentData.branch;

    const icsContent = [
        'BEGIN:VCALENDAR',
        'VERSION:2.0',
        'BEGIN:VEVENT',
        `DTSTART:${start}`,
        `DTEND:${end}`,
        `SUMMARY:${summary}`,
        `DESCRIPTION:${description}`,
        `LOCATION:${location}`,
        'BEGIN:VALARM',
        'TRIGGER:-P1D',
        'ACTION:DISPLAY',
        'DESCRIPTION:預約提醒 (1天前)',
        'END:VALARM',
        'BEGIN:VALARM',
        'TRIGGER:-PT2H',
        'ACTION:DISPLAY',
        'DESCRIPTION:預約提醒 (2小時前)',
        'END:VALARM',
        'END:VEVENT',
        'END:VCALENDAR'
    ].join('\r\n');

    return `data:text/calendar;charset=utf8,${encodeURIComponent(icsContent)}`;
}

// 顯示預約成功訊息
function showBookingSuccess(appointmentData, message = null) {
    const hasPointsWarning = message && (message.includes('點數餘額不足') || message.includes('點數不足'));
    const canSyncNode = document.getElementById('can-sync-google-calendar');
    const canSync = canSyncNode ? canSyncNode.value === 'true' : false;

    let calendarBtns = '';
    if (canSync) {
        const eventText = encodeURIComponent(`${appointmentData.service} - ${appointmentData.branch}`);
        const eventDetails = encodeURIComponent(`服務人員: ${appointmentData.staff}\n預約編號: #${appointmentData.id}\n房間: ${appointmentData.room}`);
        const eventLocation = encodeURIComponent(appointmentData.branch);
        const startTime = formatCalendarDate(appointmentData.date, appointmentData.start_time);
        const endTime = formatCalendarDate(appointmentData.date, appointmentData.end_time);
        const googleUrl = `https://calendar.google.com/calendar/render?action=TEMPLATE&text=${eventText}&dates=${startTime}/${endTime}&details=${eventDetails}&location=${eventLocation}`;

        const companyCode = getCompanyCode();
        const backendIcsUrl = `/liff/${companyCode}/appointments/${appointmentData.id}/ics/`;

        calendarBtns = `
            <div class="row mt-3 g-2">
                <div class="col-6">
                    <button onclick="openCalendar('${googleUrl}')" class="btn btn-outline-primary btn-sm w-100">
                        <i class="fab fa-google"></i> Google 日曆
                    </button>
                </div>
                <div class="col-6">
                    <button onclick="openCalendar('${backendIcsUrl}')" class="btn btn-outline-dark btn-sm w-100">
                        <i class="fas fa-calendar-alt"></i> iOS/系統日曆
                    </button>
                </div>
            </div>
        `;
    }

    const successHtml = `
        <div class="alert alert-success alert-dismissible fade show" role="alert">
            <h5><i class="fas fa-check-circle"></i> 預約成功！</h5>
            <p class="mb-1">您的預約已確認，預約編號：<strong>#${appointmentData.id}</strong></p>
            <ul class="mb-2">
                <li><strong>分店：</strong>${appointmentData.branch}</li>
                <li><strong>服務人員：</strong>${appointmentData.staff}</li>
                <li><strong>時間：</strong>${appointmentData.date} ${appointmentData.start_time} - ${appointmentData.end_time}</li>
                <li><strong>服務：</strong>${appointmentData.service}</li>
                <li><strong>房間：</strong>${appointmentData.room}</li>
                <li><strong>費用：</strong>$${appointmentData.price}</li>
                <li><strong>狀態：</strong><span class="badge bg-warning">${appointmentData.status}</span></li>
            </ul>
            ${hasPointsWarning ? `
            <div class="alert alert-warning mb-2">
                <small><i class="fas fa-exclamation-triangle"></i> <strong>注意：</strong>${message}</small>
            </div>
            ` : ''}
            <div class="alert alert-info mb-2">
                <small><i class="fas fa-info-circle"></i> 您的預約已成功儲存到系統中，可在後台管理系統查看詳細資訊。</small>
            </div>
            ${calendarBtns}
            <small class="text-muted d-block mt-2"><i class="fas fa-bell"></i> 系統將在預約前 1 天及 2 小時發送提醒訊息</small>
            <button type="button" class="btn-close" data-bs-dismiss="alert"></button>
        </div>
    `;

    document.querySelector('.col-12').insertAdjacentHTML('afterbegin', successHtml);
    resetAllSelections();
}

// 統一開啟日曆的邏輯
function openCalendar(url) {
    if (typeof liff !== 'undefined' && liff.isInClient()) {
        // 如果是相對路徑，補上完整的 origin
        const fullUrl = url.startsWith('http') ? url : window.location.origin + url;

        liff.openWindow({
            url: fullUrl,
            external: true
        });
    } else {
        window.open(url, '_blank');
    }
}

// 重置所有選擇
function resetAllSelections() {
    selectedStaff = null;
    selectedDate = null;
    selectedTimeSlot = null;
    selectedRoom = null;
    selectedService = null;

    // 隱藏所有後續區塊
    document.getElementById('staff-section').style.display = 'none';
    document.getElementById('datetime-section').style.display = 'none';
    document.getElementById('rooms-section').style.display = 'none';
    document.getElementById('services-section').style.display = 'none';
    document.getElementById('confirm-section').style.display = 'none';

    // 重置選擇狀態
    const staffSelect = document.getElementById('staff-select');
    if (staffSelect) staffSelect.value = '';

    const dateSelect = document.getElementById('date-select');
    if (dateSelect) dateSelect.value = '';

    const timeSelect = document.getElementById('time-select');
    if (timeSelect) timeSelect.value = '';

    document.getElementById('selected-staff-info').style.display = 'none';

    document.querySelectorAll('.service-card').forEach(c => {
        c.classList.remove('border-primary', 'bg-light');
    });

    document.querySelectorAll('.room-card').forEach(c => {
        c.classList.remove('border-primary', 'bg-light');
    });
}
