from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from django.contrib.auth.models import User
from django.contrib.auth import authenticate, login, logout
from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_http_methods
from django.contrib.auth.decorators import login_required
from .models import Company, Branch, Staff, Customer, Service, Room, InventoryItem, Appointment, TopUpRecord
from .forms import CustomerForm, ServiceForm, RoomForm, InventoryItemForm, AppointmentForm

# ==================== 工具函數 ====================

def get_company_context(request, company_code):
    """獲取公司上下文資訊"""
    if company_code:
        try:
            company = Company.objects.get(code=company_code)
            # 權限檢查
            if hasattr(request.user, 'staff') and request.user.staff.branch:
                if not request.user.is_superuser and request.user.staff.branch.company != company:
                    return None, None
            return company, company.code
        except Company.DoesNotExist:
            return None, None
    else:
        if hasattr(request.user, 'staff') and request.user.staff.branch:
            company = request.user.staff.branch.company
            return company, company.code
    return None, 'spa'

# ==================== 管理後台視圖 ====================

@login_required
def admin_dashboard(request, company_code=None):
    """管理儀表板 - 預約檢視"""
    company, company_code = get_company_context(request, company_code)
    if not company and company_code != 'spa':
        messages.error(request, '您沒有權限訪問此公司')
        return redirect('unified_login')

    url_prefix = f"/{company_code}" if company_code else ""
    
    # 獲取預約數據
    if request.user.is_superuser:
        appointments = Appointment.objects.all()
    elif hasattr(request.user, 'staff') and request.user.staff.branch:
        if request.user.staff.role == Staff.ROLE_COMPANY_ADMIN:
            appointments = Appointment.objects.filter(branch__company=request.user.staff.branch.company)
        else:
            appointments = Appointment.objects.filter(branch=request.user.staff.branch)
    else:
        appointments = Appointment.objects.none()

    appointments = appointments.select_related('customer', 'service', 'staff', 'branch').order_by('start_at')
    
    # 轉換為 JSON 供日曆使用 (略，此處為重建範例)
    import json
    appointments_data = []
    for appt in appointments:
        appointments_data.append({
            'id': appt.id,
            'title': f"{appt.customer.name} - {appt.service.name}",
            'start': appt.start_at.isoformat() if appt.start_at else None,
            'end': appt.end_at.isoformat() if appt.end_at else None,
            'color': '#28a745' if appt.status == 'confirmed' else '#6c757d'
        })
    
    context = {
        'page_title': '預約看板',
        'company_code': company_code,
        'url_prefix': url_prefix,
        'appointments_json': json.dumps(appointments_data, ensure_ascii=False)
    }
    return render(request, 'core/admin_dashboard.html', context)

@login_required
def unified_login(request):
    """統一登入頁面"""
    if request.method == 'POST':
        company_code = request.POST.get('company_code')
        password = request.POST.get('password')
        
        # 使用公司代碼作為用戶名進行驗證
        user = authenticate(request, username=company_code, password=password)
        if user is not None:
            login(request, user)
            messages.success(request, '登入成功')
            return redirect('company_admin_dashboard', company_code=company_code)
        else:
            messages.error(request, '公司代碼或密碼錯誤')
            
    return render(request, 'core/unified_login.html')

# (其餘函數將在此基礎上重建)
