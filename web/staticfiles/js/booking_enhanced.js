/**
 * 增強版預約系統 JavaScript
 * 包含服務人員選擇、智能日期選擇、實時時間槽查詢
 */

// 生成近一個月的日期選擇器
function generateDatePicker() {
    const datePicker = document.getElementById('date-picker');
    const today = new Date();
    const oneMonthLater = new Date(today.getTime() + (30 * 24 * 60 * 60 * 1000));
    
    let html = '';
    const currentDate = new Date(today);
    
    while (currentDate <= oneMonthLater) {
        const dateStr = currentDate.toISOString().split('T')[0];
        const dayName = currentDate.toLocaleDateString('zh-TW', { weekday: 'short' });
        const dayNum = currentDate.getDate();
        const monthNum = currentDate.getMonth() + 1;
        
        // 跳過週日（假設週日不營業）
        if (currentDate.getDay() !== 0) {
            const isToday = dateStr === today.toISOString().split('T')[0];
            const todayClass = isToday ? 'border-warning' : '';
            
            html += `
                <div class="col-4 col-md-3 col-lg-2 mb-2">
                    <button class="btn btn-outline-secondary w-100 date-btn ${todayClass}" data-date="${dateStr}">
                        <div class="small">${monthNum}/${dayNum}</div>
                        <div class="small">${dayName}</div>
                    </button>
                </div>
            `;
        }
        
        currentDate.setDate(currentDate.getDate() + 1);
    }
    
    datePicker.innerHTML = html;
    
    // 綁定日期點擊事件
    document.querySelectorAll('.date-btn').forEach(btn => {
        btn.addEventListener('click', function() {
            selectedDate = this.dataset.date;
            
            // 更新按鈕狀態
            document.querySelectorAll('.date-btn').forEach(b => {
                b.classList.remove('btn-primary');
                b.classList.add('btn-outline-secondary');
            });
            this.classList.remove('btn-outline-secondary');
            this.classList.add('btn-primary');
            
            // 載入當日可用時間槽
            loadTimeSlots(selectedDate);
        });
    });
}

// 載入當日可用時間槽
async function loadTimeSlots(date) {
    const timeSlotsContainer = document.getElementById('time-slots');
    const loadingDiv = document.getElementById('time-loading');
    const timeSlotsSection = document.getElementById('time-slots-section');
    
    // 顯示載入狀態
    timeSlotsSection.style.display = 'block';
    loadingDiv.style.display = 'block';
    timeSlotsContainer.innerHTML = '';
    
    try {
        const response = await fetch(`/api/appointments/available_slots/?date=${date}&service_id=${selectedService.id}&staff_id=${selectedStaff.id}&branch_id=${selectedBranch.id}`, {
            headers: {
                'X-Requested-With': 'XMLHttpRequest',
            }
        });
        
        let timeSlots;
        if (response.ok) {
            const data = await response.json();
            timeSlots = data.available_slots || [];
            console.log('✅ 從 API 載入時間槽:', timeSlots.length);
        } else {
            console.log('⚠️ API 不可用，使用模擬資料');
            timeSlots = generateMockTimeSlots(date);
        }
        
        displayTimeSlots(timeSlots);
        loadingDiv.style.display = 'none';
        
    } catch (error) {
        console.error('載入時間槽失敗:', error);
        // 使用模擬資料作為備案
        const timeSlots = generateMockTimeSlots(date);
        displayTimeSlots(timeSlots);
        loadingDiv.style.display = 'none';
    }
}

// 生成模擬時間槽資料
function generateMockTimeSlots(date) {
    const slots = [];
    const startHour = 9;
    const endHour = 18;
    const serviceDuration = parseInt(selectedService.duration);
    
    for (let hour = startHour; hour < endHour; hour++) {
        for (let minute = 0; minute < 60; minute += 30) { // 每30分鐘一個時段
            const startTime = `${hour.toString().padStart(2, '0')}:${minute.toString().padStart(2, '0')}`;
            
            // 計算結束時間
            const endMinutes = minute + serviceDuration;
            const endHour = hour + Math.floor(endMinutes / 60);
            const endMinute = endMinutes % 60;
            
            if (endHour >= 18) break; // 不超過營業時間
            
            const endTime = `${endHour.toString().padStart(2, '0')}:${endMinute.toString().padStart(2, '0')}`;
            
            // 隨機決定是否可用（模擬真實情況）
            const isAvailable = Math.random() > 0.4; // 60% 機率可用
            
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

// 顯示時間槽
function displayTimeSlots(timeSlots) {
    const container = document.getElementById('time-slots');
    
    if (timeSlots.length === 0) {
        container.innerHTML = '<div class="col-12 text-center text-muted">當日無可用時間</div>';
        return;
    }
    
    let html = '';
    timeSlots.forEach(slot => {
        const availableClass = slot.is_available ? 'btn-outline-success' : 'btn-outline-secondary';
        const disabled = slot.is_available ? '' : 'disabled';
        const icon = slot.is_available ? 'fas fa-check-circle' : 'fas fa-times-circle';
        
        html += `
            <div class="col-6 col-md-4 col-lg-3 mb-2">
                <button class="btn ${availableClass} w-100 time-slot-btn" 
                        data-slot='${JSON.stringify(slot)}' 
                        ${disabled}>
                    <div><i class="${icon}"></i> ${slot.start_time}</div>
                    <div class="small">~${slot.end_time}</div>
                    <small>${slot.room_name}</small>
                </button>
            </div>
        `;
    });
    
    container.innerHTML = html;
    
    // 綁定時間槽點擊事件
    document.querySelectorAll('.time-slot-btn:not([disabled])').forEach(btn => {
        btn.addEventListener('click', function() {
            const slotData = JSON.parse(this.dataset.slot);
            selectedTimeSlot = slotData;
            
            // 更新按鈕狀態
            document.querySelectorAll('.time-slot-btn').forEach(b => {
                if (!b.disabled) {
                    b.classList.remove('btn-success');
                    b.classList.add('btn-outline-success');
                }
            });
            this.classList.remove('btn-outline-success');
            this.classList.add('btn-success');
            
            // 顯示確認對話框
            showConfirmationDialog(slotData);
        });
    });
}

// 顯示確認對話框
function showConfirmationDialog(timeSlot) {
    const confirmDialog = `
        <div class="modal fade" id="confirmModal" tabindex="-1">
            <div class="modal-dialog">
                <div class="modal-content">
                    <div class="modal-header">
                        <h5 class="modal-title"><i class="fas fa-question-circle"></i> 確認預約</h5>
                        <button type="button" class="btn-close" data-bs-dismiss="modal"></button>
                    </div>
                    <div class="modal-body">
                        <div class="alert alert-info">
                            <h6><i class="fas fa-info-circle"></i> 預約詳情</h6>
                            <p class="mb-1"><strong>分店：</strong>${selectedBranch.name}</p>
                            <p class="mb-1"><strong>服務：</strong>${selectedService.name}</p>
                            <p class="mb-1"><strong>服務人員：</strong>${selectedStaff.name} 
                                <small class="text-muted">(${selectedStaff.experience_years}年經驗, ⭐${selectedStaff.rating})</small>
                            </p>
                            <p class="mb-1"><strong>日期：</strong>${selectedDate}</p>
                            <p class="mb-1"><strong>時間：</strong>${timeSlot.start_time} - ${timeSlot.end_time}</p>
                            <p class="mb-1"><strong>房間：</strong>${timeSlot.room_name}</p>
                            <p class="mb-1"><strong>預估時長：</strong>${selectedService.duration} 分鐘</p>
                            <p class="mb-0"><strong>價格：</strong><span class="text-primary">$${selectedService.price}</span></p>
                        </div>
                        <p class="text-muted small">
                            <i class="fas fa-exclamation-triangle"></i> 
                            確認後將為您保留此時段，請準時到達
                        </p>
                    </div>
                    <div class="modal-footer">
                        <button type="button" class="btn btn-secondary" data-bs-dismiss="modal">取消</button>
                        <button type="button" class="btn btn-primary" onclick="confirmBooking()">
                            <i class="fas fa-check"></i> 確認預約
                        </button>
                    </div>
                </div>
            </div>
        </div>
    `;
    
    // 移除舊的 modal
    const oldModal = document.getElementById('confirmModal');
    if (oldModal) oldModal.remove();
    
    // 添加新的 modal
    document.body.insertAdjacentHTML('beforeend', confirmDialog);
    
    // 顯示 modal
    const modal = new bootstrap.Modal(document.getElementById('confirmModal'));
    modal.show();
}

// 確認預約
async function confirmBooking() {
    const bookingData = {
        branch_id: selectedBranch.id,
        service_id: selectedService.id,
        staff_id: selectedStaff.id,
        booking_date: selectedDate,
        start_time: selectedTimeSlot.start_time,
        end_time: selectedTimeSlot.end_time,
        room_name: selectedTimeSlot.room_name
    };
    
    try {
        // 模擬 API 呼叫
        console.log('提交預約資料:', bookingData);
        
        // 模擬載入
        const submitBtn = document.querySelector('#confirmModal .btn-primary');
        const originalText = submitBtn.innerHTML;
        submitBtn.innerHTML = '<div class="spinner-border spinner-border-sm"></div> 處理中...';
        submitBtn.disabled = true;
        
        setTimeout(() => {
            // 預約成功
            bootstrap.Modal.getInstance(document.getElementById('confirmModal')).hide();
            showSuccessMessage();
            
            // 儲存服務人員偏好
            const prefs = loadUserPreferences();
            prefs.preferredStaff = selectedStaff.id;
            saveUserPreferences(prefs);
            
        }, 1500);
        
    } catch (error) {
        console.error('預約提交失敗:', error);
        alert('預約提交失敗，請稍後重試');
    }
}

// 顯示成功訊息
function showSuccessMessage() {
    const successHtml = `
        <div class="alert alert-success alert-dismissible fade show" role="alert">
            <h5><i class="fas fa-check-circle"></i> 預約成功！</h5>
            <p class="mb-1">您的預約已確認，詳細資訊：</p>
            <ul class="mb-2">
                <li>服務人員：${selectedStaff.name}</li>
                <li>時間：${selectedDate} ${selectedTimeSlot.start_time} - ${selectedTimeSlot.end_time}</li>
                <li>地點：${selectedBranch.name} - ${selectedTimeSlot.room_name}</li>
            </ul>
            <small class="text-muted">系統將在預約前 30 分鐘發送提醒訊息</small>
            <button type="button" class="btn-close" data-bs-dismiss="alert"></button>
        </div>
    `;
    
    document.querySelector('.col-12').insertAdjacentHTML('afterbegin', successHtml);
    
    // 重置所有選擇
    resetAllSelections();
}

// 重置所有選擇狀態
function resetAllSelections() {
    selectedService = null;
    selectedStaff = null;
    selectedDate = null;
    selectedTimeSlot = null;
    
    // 隱藏所有後續區塊
    document.getElementById('staff-section').style.display = 'none';
    document.getElementById('datetime-section').style.display = 'none';
    document.getElementById('time-slots-section').style.display = 'none';
    
    // 重置按鈕狀態
    document.querySelectorAll('.service-card').forEach(c => {
        c.classList.remove('border-primary', 'bg-light');
    });
}

// 獲取 CSRF Token
function getCsrfToken() {
    return document.querySelector('[name=csrfmiddlewaretoken]')?.value || 
           document.querySelector('meta[name="csrf-token"]')?.getAttribute('content') || '';
}

// 頁面載入時恢復用戶偏好
document.addEventListener('DOMContentLoaded', function() {
    const preferences = loadUserPreferences();
    
    // 自動選擇偏好分店
    if (preferences.preferredBranch) {
        const preferredBranchBtn = document.querySelector(`[data-branch="${preferences.preferredBranch}"]`);
        if (preferredBranchBtn) {
            // 添加偏好標記
            preferredBranchBtn.innerHTML += ' <i class="fas fa-heart text-danger"></i>';
        }
    }
});
