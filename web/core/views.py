from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from django.contrib.auth.models import User
from django.contrib.auth import authenticate, login, logout, update_session_auth_hash
from django.contrib.auth.forms import PasswordChangeForm
from django.http import JsonResponse, HttpResponse, Http404
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_http_methods
from django.contrib.auth.decorators import login_required
from django.db.models import Q, F
import json
from datetime import timedelta
from .models import (
    Company, Branch, Staff, Customer, Service, Room, InventoryItem, 
    InventoryTransaction, InventoryTransfer,
    Appointment, PointRecord, PaymentMethod, TopUpPlan, MemberAccessLog
)
from .forms import (
    CustomerForm, ServiceForm, RoomForm, InventoryItemForm, InventoryTransactionForm,
    InventoryTransferForm,
    AppointmentForm, PaymentMethodForm, TopUpForm, UserForm, StaffForm, BranchForm
)

from django.conf import settings
import os
from django.core.paginator import Paginator
from django.utils import timezone

def debug_info_view(request):
    """診斷系統狀態"""
    return JsonResponse({
        'PROJECT': 'beautybook',
        'DEBUG': settings.DEBUG,
        'STATIC_URL': settings.STATIC_URL,
        'STATIC_ROOT': str(settings.STATIC_ROOT),
        'STATICFILES_DIRS': [str(p) for p in settings.STATICFILES_DIRS],
        'BASE_DIR': str(settings.BASE_DIR),
        'cwd': os.getcwd(),
        'static_exists': os.path.exists(os.path.join(settings.BASE_DIR, 'static')),
    })

# ==========================================
# 工具函數 (Helpers)
# ==========================================

def get_company_context(request, company_code):
    """獲取公司與員工上下文資訊"""
    company = None
    branch = None
    staff = None
    
    if company_code:
        company = Company.objects.filter(code=company_code).first()
    
    if request.user.is_authenticated:
        try:
            # 優先從 Staff 記錄獲取 (包含 Branch 和 Company)
            staff = Staff.objects.select_related('branch__company', 'company').get(user=request.user)
            if staff.branch:
                branch = staff.branch
                if not company:
                    company = branch.company
            # 如果員工沒有分店但有直屬公司 (如集團管理員)，則使用直屬公司
            if not company and staff.company:
                company = staff.company
        except Staff.DoesNotExist:
            pass
        
        # 如果透過 Staff 記錄找不到公司，嘗試以 username 作為 company code 查找
        # (適用於由 Company.create_admin_user() 自動建立的帳號，如 cdtest)
        if not company:
            company = Company.objects.filter(code=request.user.username).first()
            
    # 如果還是沒找到公司，超級管理員可以使用預設邏輯 (優先從當前選定的 company_code 或第一個公司)
    if not company and request.user.is_superuser:
        if company_code:
            company = Company.objects.filter(code=company_code).first()
        if not company:
            company = Company.objects.first()
            
    return company, branch, staff, (company.code if company else company_code)

def log_member_access(request, staff, customer, action):
    """記錄會員資料查詢日誌"""
    if not staff or not customer:
        return
    
    # 獲取 IP Address
    x_forwarded_for = request.META.get('HTTP_X_FORWARDED_FOR')
    if x_forwarded_for:
        ip = x_forwarded_for.split(',')[0]
    else:
        ip = request.META.get('REMOTE_ADDR')
        
    MemberAccessLog.objects.create(
        staff=staff,
        customer=customer,
        action=action,
        ip_address=ip,
        user_agent=request.META.get('HTTP_USER_AGENT', '')
    )

# ==========================================
# 管理端視圖 (Admin Views)
# ==========================================

@login_required
def admin_dashboard(request, company_code=None):
    """管理首頁 - 預約日曆 (依角色與分店過濾)"""
    company, branch, staff, current_company_code = get_company_context(request, company_code)
    
    # 取得篩選參數
    selected_branch_id = request.GET.get('branch_id', '')
    
    queryset = Appointment.objects.select_related('customer', 'service', 'staff', 'branch')
    
    # 1. 權限基礎過濾
    if not request.user.is_superuser:
        if staff:
            if staff.role == Staff.ROLE_STAFF:
                queryset = queryset.filter(staff=staff)
            elif staff.role == Staff.ROLE_BRANCH_ADMIN:
                queryset = queryset.filter(branch=staff.branch)
            else: # Company Admin
                queryset = queryset.filter(branch__company=company)
        elif company:
            queryset = queryset.filter(branch__company=company)
        else:
            queryset = queryset.none()
    elif company:
        queryset = queryset.filter(branch__company=company)

    # 2. 進階分店篩選 (如果有選擇分店)
    if selected_branch_id:
        queryset = queryset.filter(branch_id=selected_branch_id)
        
    # 3. 準備分店下拉選單資料
    available_branches = []
    if request.user.is_superuser or (staff and staff.role in [Staff.ROLE_COMPANY_OWNER, Staff.ROLE_COMPANY_ADMIN]):
        if company:
            available_branches = Branch.objects.filter(company=company).order_by('name')
    elif staff and staff.branch:
        available_branches = [staff.branch]
    
    branch_options = '<option value="">-- 全部分店 --</option>' if len(available_branches) > 1 or not selected_branch_id else ""
    for b in available_branches:
        is_selected = 'selected' if str(b.id) == selected_branch_id else ''
        branch_options += f'<option value="{b.id}" {is_selected}>{b.name}</option>'
    
    branch_filter_html = ""
    if available_branches:
        branch_filter_html = f"""
        <div class="mb-4">
            <form id="branchFilterForm" method="GET" class="d-flex align-items-center">
                <label class="me-2 fw-bold text-muted"><i class="fas fa-filter"></i> 篩選分店：</label>
                <select name="branch_id" class="form-select w-auto shadow-sm border-primary" onchange="document.getElementById('branchFilterForm').submit()">
                    {branch_options}
                </select>
            </form>
        </div>
        """

    appointments = queryset.order_by('start_at')
    
    # 轉為 JSON 格式給 FullCalendar 使用
    appointments_data = []
    for appointment in appointments:
        status_colors = {
            'confirmed': '#28a745', 'pending': '#ffc107', 'canceled': '#dc3545', 'no_show': '#dc3545', 'done': '#17a2b8',
        }
        color = status_colors.get(appointment.status, '#6c757d')
        service_display = appointment.service_name or (appointment.service.name if appointment.service else "已刪除的服務")
        appointments_data.append({
            'id': appointment.id,
            'title': f"{appointment.customer.name} - {service_display}",
            'start': appointment.start_at.isoformat() if appointment.start_at else None,
            'end': appointment.end_at.isoformat() if appointment.end_at else None,
            'status': appointment.status,
            'customer': appointment.customer.name,
            'service': service_display,
            'staff': f"{appointment.staff.user.first_name}{appointment.staff.user.last_name}" if appointment.staff else '',
            'branch': appointment.branch.name if appointment.branch else '',
            'backgroundColor': color, 'borderColor': color, 'textColor': '#ffffff',
        })
    
    appointments_json = json.dumps(appointments_data, ensure_ascii=False)
    url_prefix = f"/{company_code}" if company_code else ""
    
    content = f"""
    <link href="https://cdn.jsdelivr.net/npm/fullcalendar@5.11.3/main.min.css" rel="stylesheet">
    <script src="https://cdn.jsdelivr.net/npm/fullcalendar@5.11.3/main.min.js"></script>
    <script src="https://cdn.jsdelivr.net/npm/fullcalendar@5.11.3/locales/zh-tw.js"></script>
    <div class="container-fluid py-3">
        <div class="d-flex justify-content-between align-items-center mb-4">
            <h1 class="h3 mb-0 text-gray-800"><i class="fas fa-calendar-alt text-primary me-2"></i> 預約日曆</h1>
            {branch_filter_html}
        </div>
        <div class="card shadow-sm border-0"><div class="card-body p-4"><div id="calendar"></div></div></div>
    </div>
    <script>
    document.addEventListener('DOMContentLoaded', function() {{
        var calendarEl = document.getElementById('calendar');
        var isMobile = window.innerWidth < 768;
        
        var calendar = new FullCalendar.Calendar(calendarEl, {{
            initialView: isMobile ? 'listWeek' : 'dayGridMonth',
            locale: 'zh-tw',
            headerToolbar: {{ 
                left: 'prev,next today', 
                center: 'title', 
                right: isMobile ? 'listWeek,timeGridDay' : 'dayGridMonth,timeGridWeek,timeGridDay' 
            }},
            events: {appointments_json},
            eventDisplay: 'block',
            eventClick: function(info) {{ window.location.href = '{url_prefix}/admin/appointments/edit/' + info.event.id + '/'; }},
            height: 'auto',
            contentHeight: isMobile ? 'auto' : '650px',
            expandRows: true,
            stickyHeaderToolbar: true,
            handleWindowResize: true,
            windowResize: function(view) {{
                if (window.innerWidth < 768) {{
                    calendar.changeView('listWeek');
                }} else {{
                    calendar.changeView('dayGridMonth');
                }}
            }}
        }});
        calendar.render();
    }});
    </script>
    """
    return render(request, 'base.html', {'page_title': '預約日曆', 'content': content, 'company_code': company_code})

@login_required  
def admin_appointments(request, company_code=None):
    """預約管理列表已停用，直接返回 404"""
    raise Http404("此頁面已停用，請使用首頁或會員管理。")

@login_required
def admin_customers(request, company_code=None):
    """會員管理列表 (合併點數充值與分頁功能)"""
    company, branch, staff, current_company_code = get_company_context(request, company_code)
    
    queryset = Customer.objects.all()
    search_query = request.GET.get('q', '')
    
    if not request.user.is_superuser:
        if company:
            queryset = queryset.filter(company=company)
        else:
            queryset = queryset.none()
    elif company:
        queryset = queryset.filter(company=company)

    if search_query:
        queryset = queryset.filter(
            Q(name__icontains=search_query) | 
            Q(phone__icontains=search_query)
        )
        # 如果有進行關鍵字查詢，記錄日誌
        if queryset.exists() and staff:
            for c in queryset[:5]:
                log_member_access(request, staff, c, f"搜尋關鍵字: {search_query}")
        
    # 會員清單分頁 (10筆一頁)
    paginator = Paginator(queryset.order_by('-id'), 10)
    page_number = request.GET.get('page', 1)
    page_obj = paginator.get_page(page_number)
    
    # 獲取點數異動紀錄 QuerySet 並實作搜尋
    record_qs = PointRecord.objects.select_related('customer')
    if not request.user.is_superuser:
        if company: record_qs = record_qs.filter(customer__company=company)
        else: record_qs = record_qs.none()
    elif company:
        record_qs = record_qs.filter(customer__company=company)
    
    if search_query:
        record_qs = record_qs.filter(
            Q(customer__name__icontains=search_query) | 
            Q(customer__phone__icontains=search_query) |
            Q(notes__icontains=search_query)
        )

    # 儲值紀錄分頁 (10筆一頁)
    r_paginator = Paginator(record_qs.order_by('-created_at'), 10)
    r_page_number = request.GET.get('rpage', 1)
    r_page_obj = r_paginator.get_page(r_page_number)
    
    url_prefix = f"/{current_company_code}" if current_company_code else ""
    
    search_form_html = f"""
    <form class="d-flex mb-3" method="GET">
        <input class="form-control me-2" type="search" name="q" placeholder="搜尋姓名、電話或備註..." value="{search_query}">
        <button class="btn btn-outline-success" type="submit">搜尋</button>
    </form>
    """
    
    customers_html = ""
    for c in page_obj:
        customers_html += f"""
        <tr>
            <td>{c.id}</td><td>{c.name}</td><td>{c.phone}</td><td class="fw-bold text-primary">{float(c.balance):.2f} 點</td>
            <td>
                <div class="btn-group">
                    <a href="{url_prefix}/admin/customers/edit/{c.id}/" class="btn btn-sm btn-outline-primary">編輯</a>
                    <button class="btn btn-sm btn-outline-danger" onclick="deleteCustomer({c.id})">刪除</button>
                    <a href='{url_prefix}/admin/member-points/add/{c.id}/' class='btn btn-sm btn-success'><i class="fas fa-coins"></i> 充值</a>
                </div>
            </td>
        </tr>
        """

    # 會員分頁連結 (需保留 rpage)
    def get_p_url(p): return f"?q={search_query}&page={p}&rpage={r_page_number}"
    
    pagination_html = ""
    if paginator.num_pages > 1:
        pagination_html = '<nav><ul class="pagination pagination-sm justify-content-center">'
        if page_obj.has_previous():
            pagination_html += f'<li class="page-item"><a class="page-link" href="{get_p_url(1)}">« </a></li>'
            pagination_html += f'<li class="page-item"><a class="page-link" href="{get_p_url(page_obj.previous_page_number())}">‹ </a></li>'
        pagination_html += f'<li class="page-item disabled"><span class="page-link text-dark">第 {page_obj.number} / {paginator.num_pages} 頁</span></li>'
        if page_obj.has_next():
            pagination_html += f'<li class="page-item"><a class="page-link" href="{get_p_url(page_obj.next_page_number())}"> ›</a></li>'
            pagination_html += f'<li class="page-item"><a class="page-link" href="{get_p_url(paginator.num_pages)}"> »</a></li>'
        pagination_html += '</ul></nav>'

    # 儲值紀錄分頁連結 (需保留 page)
    def get_r_url(p): return f"?q={search_query}&page={page_number}&rpage={p}"

    r_pagination_html = ""
    if r_paginator.num_pages > 1:
        r_pagination_html = '<nav><ul class="pagination pagination-sm justify-content-center mt-3">'
        if r_page_obj.has_previous():
            r_pagination_html += f'<li class="page-item"><a class="page-link" href="{get_r_url(1)}">« </a></li>'
            r_pagination_html += f'<li class="page-item"><a class="page-link" href="{get_r_url(r_page_obj.previous_page_number())}">‹ </a></li>'
        r_pagination_html += f'<li class="page-item disabled"><span class="page-link text-dark">第 {r_page_obj.number} / {r_paginator.num_pages} 頁</span></li>'
        if r_page_obj.has_next():
            r_pagination_html += f'<li class="page-item"><a class="page-link" href="{get_r_url(r_page_obj.next_page_number())}"> ›</a></li>'
            r_pagination_html += f'<li class="page-item"><a class="page-link" href="{get_r_url(r_paginator.num_pages)}"> »</a></li>'
        r_pagination_html += '</ul></nav>'
    
    r_html = ""
    for r in r_page_obj:
        local_time = timezone.localtime(r.created_at)
        time_str = local_time.strftime('%Y-%m-%d %H:%M')
        amount_style = "text-success" if r.amount >= 0 else "text-danger"
        points_style = "text-primary" if r.points_received >= 0 else "text-warning"
        type_str = r.get_record_type_display()
        
        r_html += f"""
        <tr>
            <td>{time_str}</td>
            <td>{r.customer.name}</td>
            <td><span class="badge bg-info text-white">{type_str}</span></td>
            <td class="{amount_style}">{float(r.amount):.1f} 元</td>
            <td class="{points_style}">{r.points_received} 點</td>
            <td><span class="badge bg-light text-dark border">{r.get_payment_method_display()}</span></td>
        </tr>
        """
        
    topup_section = f"""
    <div class="card mt-4 shadow-sm border-0">
        <div class="card-header bg-white py-3">
            <h5 class="mb-0 text-dark"><i class="fas fa-history text-secondary me-2"></i> 點數異動記錄</h5>
        </div>
        <div class="card-body">
            <div class="table-responsive">
                <table class="table table-sm table-hover align-middle">
                    <thead class="table-light">
                        <tr><th>時間</th><th>客戶</th><th>類型</th><th>金額</th><th>變動點數</th><th>支付方式</th></tr>
                    </thead>
                    <tbody>
                        {r_html if r_html else '<tr><td colspan="6" class="text-center text-muted py-3">目前搜尋條件下尚無記錄</td></tr>'}
                    </tbody>
                </table>
            </div>
            {r_pagination_html}
        </div>
    </div>
    """

    content = f"""
    <div class="container-fluid py-2">
        <div class="d-flex justify-content-between align-items-center mb-4">
            <h1 class="h3 mb-0 text-gray-800"><i class="fas fa-users-cog text-primary me-2"></i> 會員管理</h1>
            <button class="btn btn-primary" onclick="location.href='{url_prefix}/admin/customers/add/'">
                <i class="fas fa-plus"></i> 新增會員
            </button>
        </div>
        
        <div class="card shadow-sm border-0 mb-4">
            <div class="card-body">
                {search_form_html}
                <div class="table-responsive">
                    <table class="table table-hover align-middle">
                        <thead class="bg-light">
                            <tr><th>ID</th><th>姓名</th><th>電話</th><th>餘額</th><th style="width: 220px;">操作</th></tr>
                        </thead>
                        <tbody>
                            {customers_html if customers_html else '<tr><td colspan="5" class="text-center py-4">查無資料</td></tr>'}
                        </tbody>
                    </table>
                </div>
                {pagination_html}
            </div>
        </div>
        
        {topup_section}
    </div>
    
    <script>
    function deleteCustomer(id) {{
        if(confirm('確定要刪除此會員嗎？相關聯的預約與點數資料可能也會受到影響。')) {{
            location.href = '{url_prefix}/admin/customers/delete/' + id + '/';
        }}
    }}
    </script>
    """
    return render(request, 'base.html', {'page_title': '會員管理', 'content': content, 'company_code': current_company_code})

@login_required
def admin_inventory(request, company_code=None):
    """庫存管理列表"""
    company, branch, staff, current_company_code = get_company_context(request, company_code)
    
    # 權限檢查：使用通用的老闆授權繼承邏輯
    if not staff.can_use_inventory:
        messages.error(request, "您的公司尚未開通「庫存管理」模組，或您的角色權限不足。")
        dashboard_url = f"/{current_company_code}/admin-dashboard/" if current_company_code else "/admin-dashboard/"
        return redirect(dashboard_url)
    
    queryset = InventoryItem.objects.select_related('company', 'branch').all()
    from django.db.models import Q
    
    if company:
        queryset = queryset.filter(
            Q(branch__company=company) | (Q(branch__isnull=True) & Q(company=company))
        )

        
    search_query = request.GET.get('q', '')
    if search_query:
        queryset = queryset.filter(
            Q(name__icontains=search_query) | 
            Q(sku__icontains=search_query)
        )
    
    # 篩選啟用/停用
    status_filter = request.GET.get('status', 'active')
    if status_filter == 'active':
        queryset = queryset.filter(is_active=True)
    elif status_filter == 'inactive':
        queryset = queryset.filter(is_active=False)
        
    items = queryset.order_by('name')
    url_prefix = f"/{company_code}" if company_code else ""
    
    # 取得該公司所有分店
    branches = Branch.objects.filter(company=company).order_by('name') if company else []
    
    search_form_html = f"""
    <form class="d-flex mb-3 gap-2" method="GET">
        <input class="form-control" type="search" name="q" placeholder="搜尋名稱或編號..." value="{search_query}" style="max-width:300px;">
        <select class="form-select" name="status" style="max-width:150px;">
            <option value="all" {'selected' if status_filter == 'all' else ''}>全部</option>
            <option value="active" {'selected' if status_filter == 'active' else ''}>啟用中</option>
            <option value="inactive" {'selected' if status_filter == 'inactive' else ''}>已停用</option>
        </select>
        <button class="btn btn-outline-success" type="submit">搜尋</button>
    </form>
    """
    
    # 動態欄位：各分店 + 總倉庫
    branch_headers = '<th>總倉庫</th>'
    for b in branches:
        branch_headers += f'<th>{b.name}</th>'
    branch_headers += '<th>合計</th>'
    
    items_html = ""
    for item in items:
        hq_qty, branch_stocks = item.get_all_stock()
        total_qty = hq_qty
        
        # 分店庫存 dict
        stock_dict = {bs['branch__id']: bs['total'] for bs in branch_stocks}
        
        # 總倉庫
        hq_class = ' class="text-danger fw-bold"' if 0 < hq_qty <= item.threshold else ''
        branch_cells = f'<td{hq_class}>{hq_qty}</td>'
        
        for b in branches:
            qty = stock_dict.get(b.id, 0)
            total_qty += qty
            cell_class = ' class="text-danger fw-bold"' if 0 < qty <= item.threshold else ''
            branch_cells += f'<td{cell_class}>{qty}</td>'
        
        total_class = ' class="text-danger fw-bold"' if 0 < total_qty <= item.threshold else ''
        branch_cells += f'<td{total_class}><strong>{total_qty}</strong></td>'
        
        # 狀態
        if item.is_active:
            status_badge = '<span class="badge bg-success">啟用</span>'
            toggle_btn = f'<a href="{url_prefix}/admin/inventory/toggle/{item.id}/" class="btn btn-sm btn-outline-warning" onclick="return confirm(\'確定要停用品項「{item.name}」嗎？\')">停用</a>'
        else:
            status_badge = '<span class="badge bg-secondary">已停用</span>'
            toggle_btn = f'<a href="{url_prefix}/admin/inventory/toggle/{item.id}/" class="btn btn-sm btn-outline-success">啟用</a>'
        
        row_class = ' class="table-secondary"' if not item.is_active else ''
        
        items_html += f"""
        <tr{row_class}>
            <td><a href="{url_prefix}/admin/inventory/{item.id}/detail/" class="text-decoration-none fw-bold">{item.name}</a></td>
            <td>{item.sku}</td>
            <td>{item.unit}</td>
            <td class="text-muted">{item.initial_stock}</td>
            {branch_cells}
            <td>{item.threshold}</td>
            <td>{status_badge}</td>
            <td>
                <div class="btn-group">
                    <a href="{url_prefix}/admin/inventory/{item.id}/transaction/" class="btn btn-sm btn-info text-white" title="進貨/出貨/調整"><i class="fas fa-exchange-alt"></i> 異動</a>
                    <a href="{url_prefix}/admin/inventory/edit/{item.id}/" class="btn btn-sm btn-outline-primary">編輯</a>
                    {toggle_btn}
                </div>
            </td>
        </tr>
        """
    
    col_count = 8 + len(list(branches)) + 1 + 1  # 名稱+編號+計量單位+初始庫存+總倉+各分店+合計+警戒線+狀態+操作
    
    content = f"""
    <div class="container-fluid">
        <h1 class="mb-4"><i class="fas fa-boxes"></i> 庫存管理</h1>
        {search_form_html}
        <div class="mb-3 d-flex gap-2">
            <a href="{url_prefix}/admin/inventory/add/" class="btn btn-primary"><i class="fas fa-plus"></i> 新增品項</a>
            <a href="{url_prefix}/admin-inventory-transfers/" class="btn btn-outline-info"><i class="fas fa-truck"></i> 調撥管理</a>
        </div>
        <div class="card">
            <div class="card-body">
                <div class="table-responsive">
                    <table class="table table-hover table-sm">
                        <thead class="table-dark">
                            <tr>
                                <th>品項名稱</th>
                                <th>編號</th>
                                <th>計量單位</th>
                                <th>初始庫存</th>
                                {branch_headers}
                                <th>警戒線</th>
                                <th>狀態</th>
                                <th>操作</th>
                            </tr>
                        </thead>
                        <tbody>
                            {items_html if items_html else f'<tr><td colspan="{col_count}" class="text-center">查無資料</td></tr>'}
                        </tbody>
                    </table>
                </div>
            </div>
        </div>
    </div>
    """
    return render(request, 'base.html', {'page_title': '庫存', 'content': content, 'company_code': company_code})

@login_required
def admin_services(request, company_code=None):
    """服務管理列表 (公司級 + 分店級)"""
    company, branch, staff, current_company_code = get_company_context(request, company_code)
    
    # 權限檢查：僅限管理者
    if not request.user.is_superuser:
        if not staff or staff.role == Staff.ROLE_STAFF:
            messages.error(request, "權限不足，無法管理服務")
            dashboard_url = f"/{current_company_code}/admin-dashboard/" if current_company_code else "/admin-dashboard/"
            return redirect(dashboard_url)
            
    queryset = Service.objects.select_related('company', 'branch')
    
    
    if company:
        # 嚴格過濾：
        # 1. 如果有分店，分店的公司必須是當前公司
        # 2. 如果無分店，服務的公司必須是當前公司
        queryset = queryset.filter(
            Q(branch__company=company) | (Q(branch__isnull=True) & Q(company=company))
        )
        
        if not request.user.is_superuser:
            if staff.role == Staff.ROLE_BRANCH_ADMIN:
                # 分店管理員：公司級服務(branch=None) + 自己分店的服務
                queryset = queryset.filter(
                    Q(branch__isnull=True) | Q(branch=staff.branch)
                )
            elif staff.role in [Staff.ROLE_COMPANY_OWNER, Staff.ROLE_COMPANY_ADMIN]:
                # 公司負責人/管理員：可看見該公司下所有服務 (已由基礎過濾處理)
                pass
            else:
                queryset = queryset.none()
    else:
        if not request.user.is_superuser:
            queryset = queryset.none()
        
    search_query = request.GET.get('q', '')
    if search_query:
        queryset = queryset.filter(name__icontains=search_query)
        
    services = queryset.order_by('name')
    url_prefix = f"/{company_code}" if company_code else ""
    
    search_form_html = f"""
    <form class="d-flex mb-3" method="GET">
        <input class="form-control me-2" type="search" name="q" placeholder="搜尋服務名稱..." value="{search_query}">
        <button class="btn btn-outline-success" type="submit">搜尋</button>
    </form>
    """
    
    services_html = ""
    for s in services:
        belong = s.branch.name if s.branch else '<span class="badge bg-primary">總公司</span>'
        services_html += (
            f"<tr><td>{s.id}</td><td>{s.name}</td><td>{belong}</td><td>${s.price}</td><td>{s.duration_min}分</td>"
            f"<td>"
            f"<a href='{url_prefix}/admin/services/edit/{s.id}/' class='btn btn-sm btn-outline-primary me-2'>編輯</a>"
            f"<a href='{url_prefix}/admin/services/delete/{s.id}/' class='btn btn-sm btn-outline-danger' onclick=\"return confirm('確定要刪除服務「{s.name}」嗎？')\">刪除</a>"
            f"</td></tr>"
        )

    content = f"""
    <div class="container-fluid">
        <h1 class="mb-4">服務</h1>
        {search_form_html}
        <div class="mb-3">
            <a href="{url_prefix}/admin/services/add/" class="btn btn-primary"><i class="fas fa-plus"></i> 新增服務</a>
        </div>
        <div class="card"><div class="card-body"><div class="table-responsive"><table class="table table-hover">
            <thead><tr><th>ID</th><th>名稱</th><th>歸屬</th><th>價格</th><th>時長</th><th>操作</th></tr></thead>
            <tbody>{services_html if services_html else '<tr><td colspan="6" class="text-center">查無資料</td></tr>'}</tbody>
        </table></div></div></div></div>
    </div>
    """
    return render(request, 'base.html', {'page_title': '服務', 'content': content, 'company_code': company_code})

@login_required
def admin_rooms(request, company_code=None):
    """房間管理列表 (分店級共享)"""
    company, branch, staff, current_company_code = get_company_context(request, company_code)
    
    # 權限檢查：僅限「分店管理員」與「系統管理員」
    if not request.user.is_superuser:
        if not staff or staff.role != Staff.ROLE_BRANCH_ADMIN:
            messages.error(request, "權限不足，房間管理功能僅限分店管理員執行")
            return redirect('company_admin_dashboard', company_code=current_company_code) if current_company_code else redirect('admin_dashboard')
            
    if company:
        queryset = Room.objects.filter(branch__company=company)
        
        if not request.user.is_superuser:
            if staff.role == Staff.ROLE_BRANCH_ADMIN:
                queryset = queryset.filter(branch=staff.branch)
            elif staff.role in [Staff.ROLE_COMPANY_OWNER, Staff.ROLE_COMPANY_ADMIN]:
                # 已由基礎過濾器處理
                pass
            else:
                queryset = queryset.none()
    else:
        if not request.user.is_superuser:
            queryset = queryset.none()
        else:
            queryset = Room.objects.all()
        
    search_query = request.GET.get('q', '')
    if search_query:
        queryset = queryset.filter(name__icontains=search_query)
        
    rooms = queryset.order_by('name')
    url_prefix = f"/{company_code}" if company_code else ""
    
    search_form_html = f"""
    <form class="d-flex mb-3" method="GET">
        <input class="form-control me-2" type="search" name="q" placeholder="搜尋房間名稱..." value="{search_query}">
        <button class="btn btn-outline-success" type="submit">搜尋</button>
    </form>
    """
    
    rooms_html = "".join([
        f"<tr><td>{r.id}</td><td>{r.name}</td><td>{'雙人' if r.allow_double else '單人'}</td>"
        f"<td>"
        f"<a href='{url_prefix}/admin/rooms/edit/{r.id}/' class='btn btn-sm btn-outline-primary me-2'>編輯</a>"
        f"<a href='{url_prefix}/admin/rooms/delete/{r.id}/' class='btn btn-sm btn-outline-danger' onclick=\"return confirm('確定要刪除房間「{r.name}」嗎？')\">刪除</a>"
        f"</td></tr>" 
        for r in rooms
    ])
    content = f"""
    <div class="container-fluid">
        <h1 class="mb-4">房間</h1>
        {search_form_html}
        <div class="mb-3"><button class="btn btn-primary" onclick="addRoom()">新增房間</button></div>
        <div class="card"><div class="card-body"><div class="table-responsive"><table class="table table-hover">
            <thead><tr><th>ID</th><th>名稱</th><th>類型</th><th>操作</th></tr></thead>
            <tbody>{rooms_html if rooms_html else '<tr><td colspan="4" class="text-center">查無資料</td></tr>'}</tbody>
        </table></div></div></div></div>
    </div>
    """
    return render(request, 'base.html', {'page_title': '房間', 'content': content, 'company_code': company_code})

@login_required
def member_dashboard(request): return render(request, 'base.html', {'page_title': '會員首頁'})
@login_required
def member_appointments(request): return render(request, 'base.html', {'page_title': '我的預約'})
@login_required
def member_profile(request): return render(request, 'base.html', {'page_title': '個人資料'})
@login_required
def member_points(request): return render(request, 'base.html', {'page_title': '我的點數'})

# ==========================================
# 新增功能視圖 (Add Views)
# ==========================================

@login_required
def add_customer(request, company_code=None):
    if request.method == 'POST':
        form = CustomerForm(request.POST)
        if form.is_valid():
            c = form.save(commit=False)
            company, branch, staff, _ = get_company_context(request, company_code)
            if company:
                c.company = company
            else:
                c.company = Company.objects.first()
            c.save()
            # 記錄新增行為
            log_member_access(request, staff, c, "新增會員")
            messages.success(request, '新增成功')
            return redirect('company_admin_customers', company_code=company_code) if company_code else redirect('admin_customers')
    else: form = CustomerForm()
    cancel_url = f"/{company_code}/admin-customers/" if company_code else "/admin-customers/"
    return render(request, 'core/add_form.html', {'form': form, 'page_title': '新增會員', 'submit_text': '新增會員', 'cancel_url': cancel_url})

@login_required
def add_service(request, company_code=None):
    company, branch, staff, current_company_code = get_company_context(request, company_code)
    
    # 權限檢查
    if not request.user.is_superuser:
        if not staff or staff.role == Staff.ROLE_STAFF:
            messages.error(request, "權限不足")
            return redirect('company_admin_dashboard', company_code=current_company_code) if current_company_code else redirect('admin_dashboard')

    target_branch = staff.branch if staff and staff.role == Staff.ROLE_BRANCH_ADMIN else None
    
    if request.method == 'POST':
        form = ServiceForm(request.POST, company=company, branch=target_branch)
        if form.is_valid():
            try:
                s = form.save(commit=False)
                # 設定公司與分店
                s.company = company
                s.branch = target_branch
                s.save()
                messages.success(request, '新增成功')
                if current_company_code:
                    return redirect('company_admin_services', company_code=current_company_code)
                return redirect('admin_services')
            except Exception as e:
                messages.error(request, f'儲存失敗：{str(e)}')
    else:
        form = ServiceForm(company=company, branch=target_branch)
    cancel_url = f"/{current_company_code}/admin-services/" if current_company_code else "/admin-services/"
    return render(request, 'core/add_form.html', {
        'form': form,
        'page_title': '新增服務',
        'submit_text': '新增服務',
        'cancel_url': cancel_url,
        'company_code': current_company_code,
    })

@login_required
def add_room(request, company_code=None):
    company, branch, staff, current_company_code = get_company_context(request, company_code)
    
    # 權限檢查
    if not request.user.is_superuser:
        if not staff or staff.role != Staff.ROLE_BRANCH_ADMIN:
            messages.error(request, "權限不足")
            return redirect('company_admin_dashboard', company_code=current_company_code) if current_company_code else redirect('admin_dashboard')

    if request.method == 'POST':
        form = RoomForm(request.POST)
        if form.is_valid():
            r = form.save(commit=False)
            if staff and staff.role == Staff.ROLE_BRANCH_ADMIN:
                r.branch = staff.branch
            elif branch:
                r.branch = branch
            else:
                messages.error(request, "無法確定分店資訊")
                return redirect('admin_rooms', company_code=current_company_code)
            r.save(); messages.success(request, '新增成功')
            return redirect('company_admin_rooms', company_code=current_company_code)
    else: form = RoomForm()
    cancel_url = f"/{current_company_code}/admin-rooms/" if current_company_code else "/admin-rooms/"
    return render(request, 'core/add_form.html', {'form': form, 'page_title': '新增房間', 'submit_text': '新增房間', 'cancel_url': cancel_url})

@login_required
def add_inventory(request, company_code=None):
    company, branch, staff, current_company_code = get_company_context(request, company_code)
    
    # 權限檢查：開放給所有管理角色
    if not request.user.is_superuser:
        if not staff or staff.role == Staff.ROLE_STAFF:
            messages.error(request, "權限不足")
            return redirect('company_admin_dashboard', company_code=current_company_code) if current_company_code else redirect('admin_dashboard')

    if request.method == 'POST':
        form = InventoryItemForm(request.POST, company=company, staff=staff)
        if form.is_valid():
            item = form.save(commit=False)
            item.company = company
            item.created_by = request.user
            item.updated_by = request.user
            # 分店管理員自動綁定分店
            if staff and staff.role == Staff.ROLE_BRANCH_ADMIN and staff.branch:
                item.branch = staff.branch
            item.save()
            
            # 建立初始庫存異動記錄
            if item.initial_stock > 0:
                InventoryTransaction.objects.create(
                    item=item,
                    branch=item.branch,
                    type=InventoryTransaction.TYPE_IN,
                    qty=item.initial_stock,
                    operator=request.user,
                    note='初始庫存入庫'
                )
                
            messages.success(request, '新增品項成功，已自動建立初始庫存記錄')
            if current_company_code:
                return redirect('company_admin_inventory', company_code=current_company_code)
            return redirect('admin_inventory')
    else:
        form = InventoryItemForm(company=company, staff=staff)
    cancel_url = f"/{current_company_code}/admin-inventory/" if current_company_code else "/admin-inventory/"
    return render(request, 'core/add_form.html', {
        'form': form,
        'page_title': '新增庫存品項',
        'submit_text': '新增品項',
        'cancel_url': cancel_url,
        'company_code': current_company_code,
    })

@login_required
def add_appointment(request, company_code=None):
    company, current_company_code = get_company_context(request, company_code)
    if request.method == 'POST':
        form = AppointmentForm(request.POST)
        if form.is_valid():
            a = form.save(commit=False)
            # 確保分店屬於該公司
            if not a.branch or a.branch.company != company:
                from .models import Branch
                a.branch = Branch.objects.filter(company=company).first()
            if not a.end_at and a.service: a.end_at = a.start_at + timedelta(minutes=a.service.duration_min)
            if a.points_used > 0:
                a.customer.balance -= a.points_used
                a.customer.save()
            a.save(); messages.success(request, '預約新增成功')
            return redirect('company_admin_customers', company_code=current_company_code) if current_company_code else redirect('admin_customers')
    else:
        form = AppointmentForm()
        # 限制表單選項（略，通常透過 Form __init__ 處理，但先確保存檔正確）
    cancel_url = f"/{current_company_code}/admin-customers/" if current_company_code else "/admin-customers/"
    return render(request, 'core/add_form.html', {'form': form, 'page_title': '新增預約', 'submit_text': '新增預約', 'cancel_url': cancel_url})

# ==========================================
# 編輯與刪除 (Edit & Delete)
# ==========================================

@login_required
def edit_customer(request, customer_id, company_code=None):
    company, branch, staff, current_company_code = get_company_context(request, company_code)
    c = get_object_or_404(Customer, id=customer_id)
    
    # 權限檢查：只能編輯同公司的會員
    if not request.user.is_superuser and c.company != company:
        messages.error(request, "權限不足，無法存取此會員資源")
        return redirect('company_admin_customers', company_code=current_company_code)

    if request.method == 'POST':
        form = CustomerForm(request.POST, instance=c)
        if form.is_valid(): 
            form.save()
            log_member_access(request, staff, c, "編輯會員資料")
            messages.success(request, '更新成功')
            return redirect('company_admin_customers', company_code=current_company_code) if current_company_code else redirect('admin_customers')
    else: 
        form = CustomerForm(instance=c)
        # 記錄查詢行為 (Viewing detail)
        log_member_access(request, staff, c, "查看會員詳情")
        
    cancel_url = f"/{current_company_code}/admin-customers/" if current_company_code else "/admin-customers/"
    return render(request, 'core/add_form.html', {'form': form, 'page_title': '編輯會員', 'submit_text': '儲存變更', 'cancel_url': cancel_url})

@login_required
def delete_customer(request, customer_id, company_code=None):
    get_object_or_404(Customer, id=customer_id).delete()
    messages.success(request, '刪除成功')
    return redirect('company_admin_customers', company_code=company_code) if company_code else redirect('admin_customers')

@login_required
def edit_service(request, service_id, company_code=None):
    company, branch, staff, current_company_code = get_company_context(request, company_code)
    queryset = Service.objects.all()
    if company:
        # 如果有公司代碼，先進行範圍鎖定
        queryset = queryset.filter(Q(company=company) | Q(branch__company=company))
    
    s = get_object_or_404(queryset, id=service_id)
    
    # 隔離檢查
    if not request.user.is_superuser:
        if not staff or staff.role == Staff.ROLE_STAFF:
            messages.error(request, "權限不足")
            return redirect('company_admin_dashboard', company_code=current_company_code) if current_company_code else redirect('admin_dashboard')
        if staff.role == Staff.ROLE_BRANCH_ADMIN and s.branch != staff.branch:
            messages.error(request, "權限不足：無法編輯他人分店資料")
            return redirect('company_admin_services', company_code=current_company_code) if current_company_code else redirect('admin_services')
        if staff.role in [Staff.ROLE_COMPANY_OWNER, Staff.ROLE_COMPANY_ADMIN] and (s.company != company and (not s.branch or s.branch.company != company)):
            messages.error(request, "權限不足：無法編輯他社資料")
            return redirect('company_admin_services', company_code=current_company_code) if current_company_code else redirect('admin_services')

    if request.method == 'POST':
        form = ServiceForm(request.POST, instance=s, company=company, branch=s.branch)
        if form.is_valid(): form.save(); messages.success(request, '更新成功'); return redirect('company_admin_services', company_code=current_company_code)
    else: 
        form = ServiceForm(instance=s, company=company, branch=s.branch)
    cancel_url = f"/{current_company_code}/admin-services/" if current_company_code else "/admin-services/"
    return render(request, 'core/add_form.html', {'form': form, 'page_title': '編輯服務', 'submit_text': '儲存變更', 'cancel_url': cancel_url})

@login_required
def delete_service(request, service_id, company_code=None):
    company, branch, staff, current_company_code = get_company_context(request, company_code)
    queryset = Service.objects.all()
    if company:
        queryset = queryset.filter(Q(company=company) | Q(branch__company=company))
    s = get_object_or_404(queryset, id=service_id)
    
    # 隔離檢查
    if not request.user.is_superuser:
        if not staff or staff.role == Staff.ROLE_STAFF:
            return redirect('company_admin_dashboard', company_code=current_company_code) if current_company_code else redirect('admin_dashboard')
        if staff.role == Staff.ROLE_BRANCH_ADMIN and s.branch != staff.branch:
            return redirect('company_admin_services', company_code=current_company_code) if current_company_code else redirect('admin_services')
    
    # 檢查是否還有「待確認」或「已確認」的服務
    has_active_appointments = Appointment.objects.filter(
        service=s,
        status__in=[Appointment.PENDING, Appointment.CONFIRMED]
    ).exists()

    if has_active_appointments:
        s.is_active = False
        s.save()
        messages.warning(request, f'服務「{s.name}」尚有「待確認」或「已確認」的預約，無法刪除。已自動將其設為「停用」狀態以防止新預約。')
    else:
        try:
            s.delete()
            messages.success(request, '服務已成功刪除，歷史預約記錄已保留。')
        except Exception:
            s.is_active = False
            s.save()
            messages.warning(request, f'此服務目前無法刪除，已將其設為「停用」狀態。')
    
    return redirect('company_admin_services', company_code=current_company_code)

@login_required
def edit_room(request, room_id, company_code=None):
    company, branch, staff, current_company_code = get_company_context(request, company_code)
    r = get_object_or_404(Room, id=room_id)
    
    # 隔離檢查
    if not request.user.is_superuser:
        if not staff or staff.role == Staff.ROLE_STAFF:
            messages.error(request, "權限不足")
            return redirect('company_admin_dashboard', company_code=current_company_code) if current_company_code else redirect('admin_dashboard')
        if staff.role == Staff.ROLE_BRANCH_ADMIN and r.branch != staff.branch:
            messages.error(request, "權限不足：無法編輯他人分店房間")
            return redirect('company_admin_rooms', company_code=current_company_code) if current_company_code else redirect('admin_rooms')

    if request.method == 'POST':
        form = RoomForm(request.POST, instance=r)
        if form.is_valid(): form.save(); messages.success(request, '更新成功'); return redirect('company_admin_rooms', company_code=current_company_code)
    else: form = RoomForm(instance=r)
    cancel_url = f"/{current_company_code}/admin-rooms/" if current_company_code else "/admin-rooms/"
    return render(request, 'core/add_form.html', {'form': form, 'page_title': '編輯房間', 'submit_text': '儲存變更', 'cancel_url': cancel_url})

@login_required
def delete_room(request, room_id, company_code=None):
    company, branch, staff, current_company_code = get_company_context(request, company_code)
    r = get_object_or_404(Room, id=room_id)
    
    # 隔離檢查
    if not request.user.is_superuser:
        if not staff or staff.role == Staff.ROLE_STAFF:
            return redirect('company_admin_dashboard', company_code=current_company_code) if current_company_code else redirect('admin_dashboard')
        if staff.role == Staff.ROLE_BRANCH_ADMIN and r.branch != staff.branch:
            return redirect('company_admin_rooms', company_code=current_company_code) if current_company_code else redirect('admin_rooms')
            
    r.delete(); messages.success(request, '刪除成功')
    return redirect('company_admin_rooms', company_code=current_company_code)

@login_required
def edit_inventory(request, inventory_item_id, company_code=None):
    company, branch, staff, current_company_code = get_company_context(request, company_code)
    item = get_object_or_404(InventoryItem, id=inventory_item_id)
    
    # 權限檢查
    if not request.user.is_superuser:
        if not staff or staff.role == Staff.ROLE_STAFF:
            messages.error(request, "權限不足")
            return redirect('company_admin_dashboard', company_code=current_company_code) if current_company_code else redirect('admin_dashboard')
        if staff.role == Staff.ROLE_BRANCH_ADMIN and item.branch != staff.branch:
            messages.error(request, "權限不足：無法編輯他人分店庫存")
            return redirect('company_admin_inventory', company_code=current_company_code) if current_company_code else redirect('admin_inventory')

    if request.method == 'POST':
        form = InventoryItemForm(request.POST, instance=item, company=company, staff=staff)
        if form.is_valid():
            obj = form.save(commit=False)
            obj.updated_by = request.user
            obj.save()
            messages.success(request, '更新成功')
            if current_company_code:
                return redirect('company_admin_inventory', company_code=current_company_code)
            return redirect('admin_inventory')
    else:
        form = InventoryItemForm(instance=item, company=company, staff=staff)
        form.fields['initial_stock'].widget.attrs['readonly'] = True
        form.fields['initial_stock'].help_text = "初始庫存已入帳，如需調整請使用「異動功能」進行入庫或盤點。"
    cancel_url = f"/{current_company_code}/admin-inventory/" if current_company_code else "/admin-inventory/"
    return render(request, 'core/add_form.html', {
        'form': form,
        'page_title': '編輯庫存品項',
        'submit_text': '更新品項',
        'cancel_url': cancel_url,
        'company_code': current_company_code,
    })

@login_required
def toggle_inventory(request, inventory_item_id, company_code=None):
    """停用/啟用庫存品項（取代刪除）"""
    company, branch, staff, current_company_code = get_company_context(request, company_code)
    item = get_object_or_404(InventoryItem, id=inventory_item_id)
    
    # 權限檢查
    if not request.user.is_superuser:
        if not staff or staff.role == Staff.ROLE_STAFF:
            return redirect('company_admin_dashboard', company_code=current_company_code) if current_company_code else redirect('admin_dashboard')
        if staff.role == Staff.ROLE_BRANCH_ADMIN and item.branch != staff.branch:
            return redirect('company_admin_inventory', company_code=current_company_code) if current_company_code else redirect('admin_inventory')
    
    item.is_active = not item.is_active
    item.updated_by = request.user
    item.save()
    action = '啟用' if item.is_active else '停用'
    messages.success(request, f'品項「{item.name}」已{action}')
    if current_company_code:
        return redirect('company_admin_inventory', company_code=current_company_code)
    return redirect('admin_inventory')

@login_required
def inventory_detail(request, inventory_item_id, company_code=None):
    """庫存品項詳細頁：顯示各分店庫存 + 異動記錄"""
    company, branch, staff, current_company_code = get_company_context(request, company_code)
    item = get_object_or_404(InventoryItem, id=inventory_item_id)
    url_prefix = f"/{company_code}" if company_code else ""
    
    # 權限檢查
    if not request.user.is_superuser:
        if not staff or staff.role == Staff.ROLE_STAFF:
            return redirect('company_admin_dashboard', company_code=current_company_code) if current_company_code else redirect('admin_dashboard')
    
    # 各分店庫存
    hq_qty, branch_stocks = item.get_all_stock()
    branches = Branch.objects.filter(company=company).order_by('name') if company else []
    stock_dict = {bs['branch__id']: bs['total'] for bs in branch_stocks}
    
    stock_cards = f"""
    <div class="col-auto">
        <div class="card {'border-danger' if 0 < hq_qty <= item.threshold else 'border-primary'}" style="min-width:120px;">
            <div class="card-body text-center p-2">
                <div class="text-muted small">總倉庫</div>
                <div class="fs-3 fw-bold {'text-danger' if 0 < hq_qty <= item.threshold else ''}">{hq_qty}</div>
                <div class="text-muted small">{item.unit}</div>
            </div>
        </div>
    </div>
    """
    total_qty = hq_qty
    for b in branches:
        qty = stock_dict.get(b.id, 0)
        total_qty += qty
        stock_cards += f"""
        <div class="col-auto">
            <div class="card {'border-danger' if 0 < qty <= item.threshold else ''}" style="min-width:120px;">
                <div class="card-body text-center p-2">
                    <div class="text-muted small">{b.name}</div>
                    <div class="fs-3 fw-bold {'text-danger' if 0 < qty <= item.threshold else ''}">{qty}</div>
                    <div class="text-muted small">{item.unit}</div>
                </div>
            </div>
        </div>
        """
    
    # 異動記錄
    transactions = InventoryTransaction.objects.filter(item=item).select_related(
        'branch', 'operator', 'used_by', 'used_by__user'
    ).order_by('-created_at')[:50]
    
    txn_html = ""
    for txn in transactions:
        from django.utils import timezone
        branch_name = txn.branch.name if txn.branch else '總倉庫'
        operator_name = txn.operator.get_full_name() or txn.operator.username if txn.operator else '系統'
        used_by_name = ''
        if txn.used_by:
            used_by_name = txn.used_by.user.get_full_name() or txn.used_by.user.username if txn.used_by.user else str(txn.used_by)
        qty_display = f'<span class="text-success">+{txn.qty}</span>' if txn.qty > 0 else f'<span class="text-danger">{txn.qty}</span>'
        # 修正時區顯示問題：轉換為在地時間
        local_time = timezone.localtime(txn.created_at) if txn.created_at else None
        time_str = local_time.strftime('%Y-%m-%d %H:%M') if local_time else ''
        
        # 異動類型 badge
        type_badges = {
            'in': 'bg-success', 'out': 'bg-warning', 'use': 'bg-info',
            'tf_out': 'bg-secondary', 'tf_in': 'bg-primary',
            'service': 'bg-dark', 'adjust': 'bg-light text-dark',
        }
        badge_class = type_badges.get(txn.type, 'bg-secondary')
        
        txn_html += f"""
        <tr>
            <td>{time_str}</td>
            <td><span class="badge {badge_class}">{txn.get_type_display()}</span></td>
            <td>{qty_display}</td>
            <td>{txn.lot_no or '-'}</td>
            <td>{branch_name}</td>
            <td>{operator_name}</td>
            <td>{used_by_name}</td>
            <td>{txn.note}</td>
        </tr>
        """
    
    content = f"""
    <div class="container-fluid">
        <div class="d-flex justify-content-between align-items-center mb-4">
            <h1><i class="fas fa-box"></i> {item.name} <small class="text-muted fs-6">({item.sku})</small></h1>
            <a href="{url_prefix}/admin-inventory/" class="btn btn-outline-secondary">← 返回庫存列表</a>
        </div>
        
        <div class="card mb-4">
            <div class="card-header"><h5 class="mb-0">庫存概況 <small class="text-muted">（合計：{total_qty} {item.unit} ｜ 警戒線：{item.threshold}）</small></h5></div>
            <div class="card-body">
                <div class="row g-3">{stock_cards}</div>
            </div>
        </div>
        
        <div class="mb-3">
            <a href="{url_prefix}/admin/inventory/{item.id}/transaction/" class="btn btn-primary"><i class="fas fa-exchange-alt"></i> 入庫/出庫/使用</a>
            <a href="{url_prefix}/admin/inventory/edit/{item.id}/" class="btn btn-outline-primary ms-2"><i class="fas fa-edit"></i> 編輯品項</a>
        </div>
        
        <div class="card">
            <div class="card-header"><h5 class="mb-0">異動記錄</h5></div>
            <div class="card-body">
                <div class="table-responsive">
                    <table class="table table-sm table-hover">
                        <thead class="table-dark">
                            <tr><th>時間</th><th>類型</th><th>數量</th><th>批次號</th><th>分店</th><th>操作者</th><th>使用者</th><th>備註</th></tr>
                        </thead>
                        <tbody>
                            {txn_html if txn_html else '<tr><td colspan="8" class="text-center text-muted">尚無異動記錄</td></tr>'}
                        </tbody>
                    </table>
                </div>
            </div>
        </div>
    </div>
    """
    return render(request, 'base.html', {'page_title': f'{item.name} 庫存詳細', 'content': content, 'company_code': company_code})

@login_required
def inventory_transaction(request, inventory_item_id, company_code=None):
    """庫存異動操作（入庫/出庫/使用/盤點調整）"""
    company, branch, staff, current_company_code = get_company_context(request, company_code)
    item = get_object_or_404(InventoryItem, id=inventory_item_id)
    url_prefix = f"/{company_code}" if company_code else ""
    
    # 權限檢查
    if not request.user.is_superuser:
        if not staff or staff.role == Staff.ROLE_STAFF:
            messages.error(request, "權限不足")
            return redirect('company_admin_dashboard', company_code=current_company_code) if current_company_code else redirect('admin_dashboard')
    
    if request.method == 'POST':
        form = InventoryTransactionForm(request.POST, company=company, staff=staff)
        if form.is_valid():
            txn_type = form.cleaned_data['transaction_type']
            qty = form.cleaned_data['qty']
            txn_branch = form.cleaned_data.get('branch')
            
            # 分店管理員強制使用自己的分店
            if staff and staff.role == Staff.ROLE_BRANCH_ADMIN and staff.branch:
                txn_branch = staff.branch
            
            # 處理數量正負號
            if txn_type in [InventoryTransaction.TYPE_OUT, InventoryTransaction.TYPE_USE]:
                qty = -abs(qty)
            elif txn_type == InventoryTransaction.TYPE_ADJUST:
                direction = form.cleaned_data.get('adjust_direction', 'add')
                if direction == 'subtract':
                    qty = -abs(qty)
                else:
                    qty = abs(qty)
            else: # TYPE_IN
                qty = abs(qty)
            
            lot_no = form.cleaned_data.get('lot_no', '')
            # 如果入庫時未輸入批次號，自動帶入當前時間 (YYYYMMDDHHmm)
            if txn_type == InventoryTransaction.TYPE_IN and not lot_no:
                from django.utils import timezone
                lot_no = timezone.localtime(timezone.now()).strftime('%Y%m%d%H%M')

            InventoryTransaction.objects.create(
                item=item,
                branch=txn_branch,
                type=txn_type,
                qty=qty,
                lot_no=lot_no,
                operator=request.user,
                used_by=form.cleaned_data.get('used_by'),
                note=form.cleaned_data.get('note', ''),
            )
            
            type_display = dict(InventoryTransactionForm.TYPE_CHOICES).get(txn_type, txn_type)
            messages.success(request, f'{item.name} {type_display} {abs(qty)} {item.unit} 成功')
            if current_company_code:
                return redirect('company_inventory_detail', inventory_item_id=item.id, company_code=current_company_code)
            return redirect('inventory_detail', inventory_item_id=item.id)
    else:
        form = InventoryTransactionForm(company=company, staff=staff)
    
    # 動態欄位顯示控制 JavaScript
    extra_js = """
    <script>
    function toggleFields() {
        var type = document.getElementById('id_transaction_type').value;
        var adjustDirDiv = document.getElementById('id_adjust_direction').closest('.mb-3');
        var usedByDiv = document.getElementById('id_used_by').closest('.mb-3');
        var lotNoDiv = document.getElementById('id_lot_no').closest('.mb-3');
        
        // 只有調整時顯示方向
        adjustDirDiv.style.display = (type === 'adjust') ? 'block' : 'none';
        // 只有使用時顯示使用者
        usedByDiv.style.display = (type === 'use') ? 'block' : 'none';
        // 入庫時顯示批次號
        lotNoDiv.style.display = (type === 'in') ? 'block' : 'none';
    }
    document.addEventListener('DOMContentLoaded', toggleFields);
    </script>
    """
    
    cancel_url = f"{url_prefix}/admin/inventory/{item.id}/detail/"
    return render(request, 'core/add_form.html', {
        'form': form,
        'page_title': f'{item.name} - 庫存異動',
        'submit_text': '確認異動',
        'cancel_url': cancel_url,
        'company_code': current_company_code,
        'extra_content': extra_js,
    })

@login_required
def edit_appointment(request, appointment_id, company_code=None):
    a = get_object_or_404(Appointment, id=appointment_id)
    is_locked = a.status in [Appointment.DONE, Appointment.NO_SHOW, Appointment.CANCELED]
    
    if request.method == 'POST':
        if is_locked:
            messages.error(request, '此預約已結案（已完成或未到場），無法再進行修改。')
            return redirect('edit_appointment', appointment_id=appointment_id, company_code=company_code)
            
        old_status = a.status
        form = AppointmentForm(request.POST, instance=a)
        if form.is_valid():
            new_status = form.cleaned_data.get('status')
            if old_status not in ['canceled', 'no_show'] and new_status in ['canceled', 'no_show']:
                print(f'[DEBUG] 偵測到預約 {a.id} 狀態轉變: {old_status} -> {new_status}，準備執行退點邏輯')
                # 重要：因為 form.is_valid() 已經將 a.status 更新為新值，
                # 這會導致 a.cancel() 內部的狀態檢查直接返回。
                # 我們需要暫時恢復 status 以執行退款邏輯。
                a.status = old_status
                a.cancel()
                # a.cancel() 執行後會將 status 變為 'canceled' 並存檔
                print(f'[DEBUG] 預約 {a.id} 退點邏輯執行完成')
            
            # 儲存表單（包含最終的新狀態）
            a = form.save()
            messages.success(request, '更新成功')
            return redirect('company_admin_customers', company_code=company_code) if company_code else redirect('admin_customers')
    else: 
        form = AppointmentForm(instance=a)
        if is_locked:
            # 將所有欄位設為禁用
            for field in form.fields.values():
                field.disabled = True
    
    cancel_url = f"/{company_code}/admin-customers/" if company_code else "/admin-customers/"
    return render(request, 'core/add_form.html', {
        'form': form, 
        'page_title': '查看/編輯預約', 
        'submit_text': '儲存預約' if not is_locked else None, # 如果鎖定則不顯示按鈕文字
        'cancel_url': cancel_url,
        'extra_content': '<div class="alert alert-warning"><i class="fas fa-lock"></i> 此預約已結案，僅供查看，無法修改。</div>' if is_locked else ''
    })

@login_required
def delete_appointment(request, appointment_id, company_code=None):
    if not request.user.is_superuser: messages.error(request, '權限不足'); return redirect('admin_customers')
    get_object_or_404(Appointment, id=appointment_id).delete(); messages.success(request, '刪除成功')
    return redirect('company_admin_customers', company_code=company_code) if company_code else redirect('admin_customers')

# ==========================================
# 權限與登入 (Auth & Permissions)
# ==========================================

def unified_login(request):
    if request.user.is_authenticated:
        staff = Staff.objects.filter(user=request.user).select_related('branch__company', 'company').first()
        if staff:
            if staff.branch and staff.branch.company:
                return redirect('company_admin_dashboard', company_code=staff.branch.company.code)
            elif staff.company:
                return redirect('company_admin_dashboard', company_code=staff.company.code)
        
        # 嘗試以 username 作為 company code 查找 (如 cdtest 帳號)
        from core.models import Company as CompanyModel
        company_by_username = CompanyModel.objects.filter(code=request.user.username).first()
        if company_by_username:
            return redirect('company_admin_dashboard', company_code=company_by_username.code)
        
        if request.user.username.startswith('company_'):
            return redirect('company_admin_dashboard', company_code=request.user.username[8:])
        return redirect('admin_dashboard')

    if request.method == 'POST':
        c_code = request.POST.get('company_code')
        pwd = request.POST.get('password')
        user = authenticate(request, username=c_code, password=pwd)
        if user:
            login(request, user)
            staff = Staff.objects.filter(user=user).select_related('branch__company', 'company').first()
            
            target_code = c_code # Default fallback
            
            if staff:
                if staff.branch and staff.branch.company:
                    target_code = staff.branch.company.code
                elif staff.company:
                    target_code = staff.company.code
            
            # 如果 Staff 存在但 company/branch 都是 None，嘗試以 username 查找
            if target_code == c_code and staff:
                from core.models import Company as CompanyModel
                company_by_username = CompanyModel.objects.filter(code=user.username).first()
                if company_by_username:
                    target_code = company_by_username.code
            
            if not staff and user.username.startswith('company_'):
                target_code = user.username[8:]
                
            return redirect('company_admin_dashboard', company_code=target_code)
        messages.error(request, '帳號或密碼錯誤')
    return render(request, 'core/unified_login.html')

def company_login(request, company_code):
    comp = get_object_or_404(Company, code=company_code)
    if request.method == 'POST':
        user = authenticate(request, username=request.POST.get('username'), password=request.POST.get('password'))
        if user: login(request, user); return redirect('company_dashboard', company_code=company_code)
        messages.error(request, '錯誤')
    return render(request, 'core/company_login.html', {'company': comp})

def company_logout(request): logout(request); messages.success(request, '已登出'); return redirect('unified_login')

@login_required
def company_dashboard(request, company_code): return redirect('company_admin_dashboard', company_code=company_code)

@login_required
def change_password(request):
    if request.method == 'POST':
        form = PasswordChangeForm(request.user, request.POST)
        if form.is_valid(): u = form.save(); update_session_auth_hash(request, u); messages.success(request, '成功'); return redirect('admin_dashboard')
    else: form = PasswordChangeForm(request.user)
    return render(request, 'core/add_form.html', {'form': form, 'page_title': '修改密碼', 'submit_text': '修改密碼', 'cancel_url': '/admin-dashboard/'})

@login_required
def admin_staffs(request, company_code=None):
    """員工管理列表"""
    company, branch, current_staff, current_company_code = get_company_context(request, company_code)
    
    # 權限檢查：只有管理員級別可進入
    if not request.user.is_superuser and not request.user.username.startswith('company_'):
        if not current_staff or current_staff.role not in [Staff.ROLE_COMPANY_OWNER, Staff.ROLE_COMPANY_ADMIN, Staff.ROLE_BRANCH_ADMIN]:
            messages.error(request, "權限不足，無法存取員工管理功能")
            return redirect('company_admin_dashboard', company_code=current_company_code) if current_company_code else redirect('admin_dashboard')

    queryset = Staff.objects.select_related('user', 'branch__company', 'company')
    
    
    if company:
        # 嚴格過濾：確保員工僅屬於當前公司之分店，或直屬於該公司
        queryset = queryset.filter(
            Q(branch__company=company) | (Q(branch__isnull=True) & Q(company=company))
        ).distinct()
        
        if not request.user.is_superuser and not request.user.username.startswith('company_'):
            # 針對一般非系統管理員/非公司主帳號的進階權限過濾
            if current_staff:
                if current_staff.role == Staff.ROLE_BRANCH_ADMIN:
                    # 分店管理員：只能看自己分店的
                    queryset = queryset.filter(branch=current_staff.branch)
                elif current_staff.role in [Staff.ROLE_COMPANY_OWNER, Staff.ROLE_COMPANY_ADMIN]:
                    # 公司級管理員：已由基礎過濾器鎖定於全公司範圍
                    pass
                else:
                    queryset = queryset.none()
            else:
                queryset = queryset.none()
    else:
        if not request.user.is_superuser:
            queryset = queryset.none()
    
    # 角色階層過濾：只能看到比自己低的角色 + 自己
    ROLE_HIERARCHY = {
        Staff.ROLE_SUPER_ADMIN: 5,
        Staff.ROLE_COMPANY_OWNER: 4,
        Staff.ROLE_COMPANY_ADMIN: 3,
        Staff.ROLE_BRANCH_ADMIN: 2,
        Staff.ROLE_STAFF: 1,
    }
    
    current_role_level = 0
    if request.user.is_superuser:
        current_role_level = 5
    elif current_staff:
        current_role_level = ROLE_HIERARCHY.get(current_staff.role, 0)
    else:
        user_company = Company.objects.filter(code=request.user.username).first()
        if user_company:
            current_role_level = ROLE_HIERARCHY[Staff.ROLE_COMPANY_OWNER]
    
    visible_roles = [role for role, level in ROLE_HIERARCHY.items() if level < current_role_level]
    if current_staff:
        queryset = queryset.filter(Q(role__in=visible_roles) | Q(id=current_staff.id))
    else:
        queryset = queryset.filter(role__in=visible_roles)
        
    search_query = request.GET.get('q', '')
    if search_query:
        queryset = queryset.filter(
            Q(user__username__icontains=search_query) | 
            Q(user__first_name__icontains=search_query) |
            Q(user__last_name__icontains=search_query) |
            Q(branch__name__icontains=search_query)
        )
        
    staffs = queryset.all()
    url_prefix = f"/{current_company_code}" if current_company_code else ""
    
    search_form_html = f"""
    <form class="d-flex mb-3" method="GET">
        <input class="form-control me-2" type="search" name="q" placeholder="搜尋帳號、姓名或分店..." value="{search_query}">
        <button class="btn btn-outline-success" type="submit">搜尋</button>
    </form>
    """
    
    staffs_html = ""
    for s in staffs:
        status_badge = '<span class="badge bg-success">正常</span>' if s.user.is_active else '<span class="badge bg-danger">停用</span>'
        is_self = (current_staff and s.id == current_staff.id)
        edit_btn = f'<a href="{url_prefix}/admin/staffs/edit/{s.id}/" class="btn btn-sm btn-outline-primary">編輯</a>'
        if is_self:
            delete_btn = '<span class="btn btn-sm btn-outline-secondary disabled" title="無法刪除自己的帳號">刪除</span>'
        else:
            delete_btn = f'<a href="{url_prefix}/admin/staffs/delete/{s.id}/" class="btn btn-sm btn-outline-danger" onclick="return confirm(\'確定刪除該員工帳號嗎？此動作無法復原。\')">刪除</a>'
        row_class = ' class="table-info"' if is_self else ''
        self_badge = ' <span class="badge bg-info">本人</span>' if is_self else ''
        staffs_html += f"""
        <tr{row_class}>
            <td>{s.user.username}{self_badge}</td>
            <td>{s.user.last_name}{s.user.first_name}</td>
            <td>{s.get_role_display()}</td>
            <td>{s.branch.name if s.branch else '未分配'}</td>
            <td>{status_badge}</td>
            <td>
                {edit_btn}
                {delete_btn}
            </td>
        </tr>
        """
    
    content = f"""
    <div class="container-fluid">
        <h1 class="mb-4"><i class="fas fa-id-card"></i> 員工</h1>
        {search_form_html}
        <div class="mb-3">
            <a href="{url_prefix}/admin/staffs/add/" class="btn btn-primary"><i class="fas fa-plus"></i> 新增員工</a>
        </div>
        <div class="card">
            <div class="card-body">
                <div class="table-responsive">
                    <table class="table table-hover">
                        <thead>
                            <tr>
                                <th>帳號</th>
                                <th>姓名</th>
                                <th>角色</th>
                                <th>所屬分店</th>
                                <th>狀態</th>
                                <th>操作</th>
                            </tr>
                        </thead>
                        <tbody>
                            {staffs_html if staffs_html else '<tr><td colspan="6" class="text-center">暫無員工資料</td></tr>'}
                        </tbody>
                    </table>
                </div>
            </div>
        </div>
    </div>
    """
    return render(request, 'base.html', {'page_title': '員工', 'content': content, 'company_code': current_company_code})
@login_required
def add_staff(request, company_code=None):
    """新增員工 (結合 User 和 Staff)"""
    company, branch, staff, current_company_code = get_company_context(request, company_code)
    
    # 權限檢查
    if not request.user.is_superuser and not request.user.username.startswith('company_'):
        if not staff or staff.role not in [Staff.ROLE_COMPANY_OWNER, Staff.ROLE_COMPANY_ADMIN, Staff.ROLE_BRANCH_ADMIN]:
            messages.error(request, "權限不足")
            return redirect('company_admin_dashboard', company_code=current_company_code) if current_company_code else redirect('admin_dashboard')

    # 額度檢查
    if company:
        # 1. 檢查集團總額度 (staff_total)
        total_limit = company.get_limit('staff_total')
        total_count = Staff.objects.filter(company=company).count()
        if total_count >= total_limit:
            messages.error(request, f"您的「集團員工總配額」已達上限（{total_limit} 名），若需擴充請聯繫系統管理員。")
            return redirect('company_admin_staffs', company_code=current_company_code) if current_company_code else redirect('admin_staffs')

        # 2. 檢查特定分店額度 (如果是分配給特定分店)
        # 這裡從 POST 取得 branch_id 來預判
        target_branch_id = request.POST.get('branch')
        if target_branch_id:
            try:
                target_branch = Branch.objects.get(id=target_branch_id, company=company)
                branch_limit = company.get_branch_limit(target_branch, 'staff')
                branch_staff_count = Staff.objects.filter(branch=target_branch).count()
                if branch_staff_count >= branch_limit:
                    messages.error(request, f"「{target_branch.name}」的員工配額已達上限（{branch_limit} 名），若需更動請聯繫系統管理員。")
                    return redirect('company_admin_staffs', company_code=current_company_code) if current_company_code else redirect('admin_staffs')
            except Branch.DoesNotExist:
                pass

    if request.method == 'POST':
        u_form = UserForm(request.POST)
        s_form = StaffForm(request.POST, company=company, request_staff=staff, is_superuser=request.user.is_superuser, request_user=request.user)
        
        if u_form.is_valid() and s_form.is_valid():
            # 先建立 User
            user = u_form.save(commit=False)
            password = u_form.cleaned_data.get('password')
            if not password:
                messages.error(request, "新增用戶時必須輸入密碼")
            else:
                user.set_password(password)
                user.is_staff = True # 允許登入管理後台
                user.save()
                
                # 建立 Staff
                staff_profile = s_form.save(commit=False)
                staff_profile.user = user
                staff_profile.save()
                s_form.save_m2m() # 儲存 skills
                
                messages.success(request, f'成功新增員工：{user.username}')
                if current_company_code:
                    return redirect('company_admin_staffs', company_code=current_company_code)
                return redirect('admin_staffs')
                
    else:
        u_form = UserForm()
        s_form = StaffForm(company=company, request_staff=staff, is_superuser=request.user.is_superuser, request_user=request.user)
        
    cancel_url = f"/{current_company_code}/admin/staffs/" if current_company_code else "/admin/staffs/"
    
    context = {
        'forms': [u_form, s_form],
        'page_title': '新增員工',
        'submit_text': '確認新增',
        'cancel_url': cancel_url,
        'is_multi_form': True
    }
    return render(request, 'core/add_form.html', context)

@login_required
def edit_staff(request, staff_id, company_code=None):
    """編輯員工資料"""
    s_obj = get_object_or_404(Staff, id=staff_id)
    u_obj = s_obj.user
    company, branch, staff, current_company_code = get_company_context(request, company_code)
    
    # 強制修正公司上下文：如果是編輯特定員工，且上下文公司不匹配或缺失，應以該員工分店所屬公司為主
    if not company and s_obj.branch:
        company = s_obj.branch.company
    elif company and s_obj.branch and s_obj.branch.company != company:
        # 如果 URL 帶的公司跟員工本身分店的公司不一致，這通常是越權行為或路由錯誤
        if not request.user.is_superuser:
            messages.error(request, "權限不足：公司資訊不匹配")
            return redirect('company_admin_staffs', company_code=current_company_code) if current_company_code else redirect('admin_staffs')
    
    # 權限檢查：只有管理員可編輯，且公司需匹配
    if not request.user.is_superuser and not request.user.username.startswith('company_'):
        if not staff or staff.role not in [Staff.ROLE_COMPANY_OWNER, Staff.ROLE_COMPANY_ADMIN, Staff.ROLE_BRANCH_ADMIN]:
            messages.error(request, "權限不足")
            return redirect('company_admin_dashboard', company_code=current_company_code) if current_company_code else redirect('admin_dashboard')
            
        if s_obj.branch and s_obj.branch.company != company:
            messages.error(request, "權限不足，無法編輯他社員工")
            return redirect('company_admin_staffs', company_code=current_company_code) if current_company_code else redirect('admin_staffs')

    if request.method == 'POST':
        u_form = UserForm(request.POST, instance=u_obj)
        s_form = StaffForm(request.POST, instance=s_obj, company=company, request_staff=staff, is_superuser=request.user.is_superuser, request_user=request.user)
        
        if u_form.is_valid() and s_form.is_valid():
            user = u_form.save(commit=False)
            password = u_form.cleaned_data.get('password')
            if password:
                user.set_password(password)
            user.save()
            
            s_form.save()
            messages.success(request, '員工資料已更新')
            if current_company_code:
                return redirect('company_admin_staffs', company_code=current_company_code)
            return redirect('admin_staffs')
    else:
        u_form = UserForm(instance=u_obj)
        s_form = StaffForm(instance=s_obj, company=company, request_staff=staff, is_superuser=request.user.is_superuser)
        
    cancel_url = f"/{current_company_code}/admin/staffs/" if current_company_code else "/admin/staffs/"
    
    context = {
        'forms': [u_form, s_form],
        'page_title': f'編輯員工：{u_obj.username}',
        'submit_text': '儲存變更',
        'cancel_url': cancel_url,
        'is_multi_form': True
    }
    return render(request, 'core/add_form.html', context)

@login_required
def delete_staff(request, staff_id, company_code=None):
    """刪除員工與帳號"""
    company, branch, current_staff, current_company_code = get_company_context(request, company_code)
    s_obj = get_object_or_404(Staff, id=staff_id)
    
    # 禁止刪除自己
    if current_staff and s_obj.id == current_staff.id:
        messages.error(request, "無法刪除自己的帳號")
        if current_company_code:
            return redirect('company_admin_staffs', company_code=current_company_code)
        return redirect('admin_staffs')
    
    # 角色階層保護：不能刪除比自己高或同級的角色
    ROLE_HIERARCHY = {
        Staff.ROLE_SUPER_ADMIN: 5,
        Staff.ROLE_COMPANY_OWNER: 4,
        Staff.ROLE_COMPANY_ADMIN: 3,
        Staff.ROLE_BRANCH_ADMIN: 2,
        Staff.ROLE_STAFF: 1,
    }
    current_role_level = 0
    if request.user.is_superuser:
        current_role_level = 5
    elif current_staff:
        current_role_level = ROLE_HIERARCHY.get(current_staff.role, 0)
    else:
        user_company = Company.objects.filter(code=request.user.username).first()
        if user_company:
            current_role_level = ROLE_HIERARCHY[Staff.ROLE_COMPANY_OWNER]
    
    target_role_level = ROLE_HIERARCHY.get(s_obj.role, 0)
    if target_role_level >= current_role_level:
        messages.error(request, "權限不足：無法刪除同級或更高權限的員工")
        if current_company_code:
            return redirect('company_admin_staffs', company_code=current_company_code)
        return redirect('admin_staffs')
    
    # 權限檢查
    if not request.user.is_superuser and not request.user.username.startswith('company_'):
        if not current_staff or current_staff.role not in [Staff.ROLE_COMPANY_OWNER, Staff.ROLE_COMPANY_ADMIN, Staff.ROLE_BRANCH_ADMIN]:
            messages.error(request, "權限不足")
            return redirect('company_admin_dashboard', company_code=current_company_code) if current_company_code else redirect('admin_dashboard')
            
        if s_obj.branch and s_obj.branch.company != company:
            messages.error(request, "權限不足")
            if current_company_code:
                return redirect('company_admin_staffs', company_code=current_company_code)
            return redirect('admin_staffs')
            
    username = s_obj.user.username
    # 刪除 User 會連帶刪除 Staff (OneToOneField CASCADE)
    s_obj.user.delete()
    messages.success(request, f'員工帳號 {username} 已刪除')
        
    if current_company_code:
        return redirect('company_admin_staffs', company_code=current_company_code)
    return redirect('admin_staffs')

@login_required
def permission_management(request, company_code=None):
    """相容性跳轉"""
    return redirect('company_admin_staffs', company_code=company_code) if company_code else redirect('admin_staffs')

@login_required
def admin_access_logs(request, company_code=None):
    """會員查詢記錄 (公司管理員以上可查看)"""
    company, branch, staff, current_company_code = get_company_context(request, company_code)
    
    # 權限檢查：使用通用的老闆授權繼承邏輯
    if not staff.can_use_access_logs:
        messages.error(request, "您的公司尚未開通「查詢記錄」模組，或您的角色權限不足。")
        return redirect('company_admin_dashboard', company_code=current_company_code) if current_company_code else redirect('admin_dashboard')

    # 檢查公司是否啟用此功能 (保留原本的公司層級開關)
    if not request.user.is_superuser and company and not company.enable_access_log:
        messages.error(request, "此功能尚未為您的公司開放，請聯繫系統管理員")
        dashboard_url = f"/{current_company_code}/admin-dashboard/" if current_company_code else "/admin-dashboard/"
        return redirect(dashboard_url)
    
    queryset = MemberAccessLog.objects.select_related('staff__user', 'staff__branch', 'customer')
    
    if not request.user.is_superuser:
        if (staff and staff.role in [Staff.ROLE_COMPANY_OWNER, Staff.ROLE_COMPANY_ADMIN]) or request.user.username.startswith('company_'):
            # 公司負責人/管理員：看該公司所有分店的記錄
            queryset = queryset.filter(staff__branch__company=company)
        elif staff and staff.role == Staff.ROLE_BRANCH_ADMIN:
            # 分店管理員：只看自己分店的記錄
            queryset = queryset.filter(staff__branch=staff.branch)
        else:
            queryset = queryset.none()
    elif company:
        queryset = queryset.filter(staff__branch__company=company)
    
    # 搜尋功能
    search_query = request.GET.get('q', '')
    if search_query:
        from django.db.models.functions import Concat
        from django.db.models import Value, Q
        queryset = queryset.annotate(
            full_name_1=Concat('staff__user__last_name', 'staff__user__first_name'),
            full_name_2=Concat('staff__user__first_name', 'staff__user__last_name')
        ).filter(
            Q(staff__user__username__icontains=search_query) |
            Q(full_name_1__icontains=search_query) |
            Q(full_name_2__icontains=search_query) |
            Q(staff__branch__name__icontains=search_query) |
            Q(customer__name__icontains=search_query) |
            Q(action__icontains=search_query)
        )
    
    logs = queryset.order_by('-created_at')[:100]
    url_prefix = f"/{current_company_code}" if current_company_code else ""
    
    search_form_html = f"""
    <form class="d-flex mb-3" method="GET">
        <input class="form-control me-2" type="search" name="q" placeholder="搜尋員工、會員或動作..." value="{search_query}">
        <button class="btn btn-outline-success" type="submit">搜尋</button>
    </form>
    """
    
    logs_html = ""
    for log in logs:
        staff_name = f"{log.staff.user.last_name}{log.staff.user.first_name}"
        if not staff_name.strip():
            staff_name = log.staff.user.username
        branch_name = log.staff.branch.name if log.staff.branch else "未知"
        logs_html += f"""
        <tr>
            <td>{log.created_at.strftime('%Y-%m-%d %H:%M')}</td>
            <td>{staff_name}</td>
            <td>{branch_name}</td>
            <td>{log.customer.name}</td>
            <td>{log.action}</td>
            <td><small class="text-muted">{log.ip_address or '-'}</small></td>
        </tr>
        """
    
    content = f"""
    <div class="container-fluid">
        <h1 class="mb-4"><i class="fas fa-file-alt"></i> 查詢記錄</h1>
        {search_form_html}
        <div class="card">
            <div class="card-body">
                <div class="table-responsive">
                    <table class="table table-hover">
                        <thead>
                            <tr>
                                <th>時間</th>
                                <th>操作員工</th>
                                <th>所屬分店</th>
                                <th>被查詢會員</th>
                                <th>動作</th>
                                <th>IP</th>
                            </tr>
                        </thead>
                        <tbody>
                            {logs_html if logs_html else '<tr><td colspan="6" class="text-center">暫無查詢記錄</td></tr>'}
                        </tbody>
                    </table>
                </div>
            </div>
        </div>
    </div>
    """
    return render(request, 'base.html', {'page_title': '查詢記錄', 'content': content, 'company_code': current_company_code})

# ==========================================
# 點數與付款 (Points & Payment)
# ==========================================

@login_required
def payment_methods_management(request, company_code=None):
    company, branch, staff, current_company_code = get_company_context(request, company_code)
    
    # 獲取所有付款方式，並標記哪些對當前公司可用
    methods = PaymentMethod.objects.all()
    url_prefix = f"/{current_company_code}" if current_company_code else ""
    methods_html = ""
    for m in methods:
        # 付款方式通常是全域定義，但可以限制給特定公司使用
        if not m.is_available_for_company(company) and not request.user.is_superuser:
            continue
            
        status_badge = '<span class="badge bg-success">啟用</span>' if m.is_active else '<span class="badge bg-secondary">停用</span>'
        methods_html += f"<tr><td>{m.id}</td><td>{m.name}</td><td>{m.get_payment_type_display()}</td><td>{status_badge}</td><td><a href='{url_prefix}/admin/payment-methods/edit/{m.id}/' class='btn btn-sm btn-outline-primary'>編輯</a></td></tr>"
    content = f"<div class='card'><div class='card-header d-flex justify-content-between align-items-center'><h5 class='mb-0'>付款方式</h5><a href='{url_prefix}/admin/payment-methods/add/' class='btn btn-primary'>新增</a></div><div class='card-body'><table class='table'><thead><tr><th>ID</th><th>名稱</th><th>類型</th><th>狀態</th><th>操作</th></tr></thead><tbody>{methods_html}</tbody></table></div></div>"
    return render(request, 'base.html', {'content': content, 'company_code': current_company_code})

@login_required
def add_payment_method(request, company_code=None):
    if request.method == 'POST':
        form = PaymentMethodForm(request.POST)
        if form.is_valid(): form.save(); messages.success(request, '成功'); return redirect('payment_methods_management')
    else: form = PaymentMethodForm()
    cancel_url = f"/{company_code}/admin/payment-methods/" if company_code else "/admin/payment-methods/"
    return render(request, 'core/add_form.html', {'form': form, 'page_title': '新增付款方式', 'submit_text': '新增', 'cancel_url': cancel_url})

@login_required
def edit_payment_method(request, payment_method_id, company_code=None):
    m = get_object_or_404(PaymentMethod, id=payment_method_id)
    if request.method == 'POST':
        form = PaymentMethodForm(request.POST, instance=m)
        if form.is_valid(): form.save(); messages.success(request, '成功'); return redirect('payment_methods_management')
    else: form = PaymentMethodForm(instance=m)
    cancel_url = f"/{company_code}/admin/payment-methods/" if company_code else "/admin/payment-methods/"
    return render(request, 'core/add_form.html', {'form': form, 'page_title': '編輯付款方式', 'submit_text': '儲存', 'cancel_url': cancel_url})

@login_required
def delete_payment_method(request, payment_method_id, company_code=None): get_object_or_404(PaymentMethod, id=payment_method_id).delete(); return redirect('payment_methods_management')


@login_required
def add_member_points(request, customer_id, company_code=None):
    company, branch, staff, current_company_code = get_company_context(request, company_code)
    customer = get_object_or_404(Customer, id=customer_id)
    
    # 權限檢查
    if not request.user.is_superuser and customer.company != company:
        messages.error(request, "權限不足")
        return redirect('company_admin_customers', company_code=current_company_code) if current_company_code else redirect('admin_customers')

    if request.method == 'POST':
        form = TopUpForm(request.POST)
        if form.is_valid():
            record = form.save(commit=False)
            record.customer = customer
            record.record_type = PointRecord.ADJUST if record.amount == 0 else PointRecord.TOPUP
            record.status = 'completed'
            record.save()
            
            # 更新客戶點數
            customer.balance += record.points_received
            customer.save()
            
            log_member_access(request, staff, customer, f"儲值點數: {record.points_received}")
            messages.success(request, f'成功為 {customer.name} 儲值 {record.amount} 元並加入 {record.points_received} 點')
            return redirect('company_admin_customers', company_code=current_company_code) if current_company_code else redirect('admin_customers')
    else:
        log_member_access(request, staff, customer, "進入儲值介面 (查詢餘額)")
        # 預設獲得點數等於儲值金額，但允許店家修改
        form = TopUpForm(initial={'amount': 1000, 'points_received': 1000})
    
    cancel_url = f"/{company_code}/admin-customers/" if company_code else "/admin-customers/"
    
    # 增加額外資訊給模板
    extra_info = f"<div class='alert alert-info'>目前的會員：<strong>{customer.name}</strong><br>目前餘額：<strong>{customer.balance} 點</strong></div>"
    
    # 我們包裝 add_form.html 需要的 context
    context = {
        'form': form,
        'page_title': f'為 {customer.name} 加點',
        'form_title': '手動加點',
        'submit_text': '確認加點',
        'cancel_url': cancel_url,
        'extra_content': extra_info
    }
    return render(request, 'core/add_form.html', context)

# API
@csrf_exempt
def get_service_points(request, service_id):
    s = get_object_or_404(Service, id=service_id); return JsonResponse({'success':True, 'points_required': s.points_required})
@csrf_exempt
def add_customer_points(request):
    data = json.loads(request.body); c = Customer.objects.get(id=data['customer_id']); p = int(data['points'])
    PointRecord.objects.create(
        customer=c, 
        record_type=PointRecord.TOPUP, 
        amount=float(data['amount']), 
        points_received=p, 
        status='completed'
    )
    c.balance += p; c.save(); return JsonResponse({'success':True, 'balance': float(c.balance)})
@csrf_exempt
def get_customer_points_history(request, customer_id):
    rs = PointRecord.objects.filter(customer_id=customer_id).order_by('-created_at')[:20]
    return JsonResponse({'success':True, 'records': [{'created_at': r.created_at.strftime('%Y-%m-%d %H:%M'), 'type': r.get_record_type_display(), 'points_received': r.points_received, 'notes': r.notes} for r in rs]})
@csrf_exempt
def update_customer_profile(request):
    data = json.loads(request.body); from line.models import LineUser; lu = LineUser.objects.get(line_user_id=data['line_user_id'])
    if lu.customer:
        if data.get('name'): lu.customer.name = data['name']
        if data.get('phone'): lu.customer.phone = data['phone']
        lu.customer.save(); return JsonResponse({'success':True})
    return JsonResponse({'error': 'Not found'}, status=404)
def forgot_password(request): return render(request, 'core/forgot_password.html')
@csrf_exempt
def reset_password_api(request): return JsonResponse({'success':True, 'message': 'API Reset'})

# 分店管理視圖 (僅 Superuser 與 Company Owner 可用)
@login_required
def admin_branches(request, company_code=None):
    """分店管理列表"""
    company, branch, staff, current_company_code = get_company_context(request, company_code)
    
    # 權限檢查：僅 Superuser, Company Owner 或 Company Admin
    if not request.user.is_superuser and not request.user.username.startswith('company_'):
        if not staff or staff.role not in [Staff.ROLE_COMPANY_OWNER, Staff.ROLE_COMPANY_ADMIN]:
            messages.error(request, "權限不足，僅公司負責人或管理員可管理分店")
            return redirect('company_admin_dashboard', company_code=current_company_code)
    
    # 獲取分店列表
    if company:
        branches = Branch.objects.filter(company=company).order_by('code')
    elif request.user.is_superuser:
        # 如果是 Superuser 且在 global admin，顯示所有分店
        branches = Branch.objects.all().order_by('company', 'code')
    else:
        branches = Branch.objects.none()
        
    url_prefix = f"/{company_code}" if company_code else ""
    
    branches_html = ""
    for b in branches:
        action_btns = f"""
            <a href="{url_prefix}/admin/branches/edit/{b.id}/" class="btn btn-sm btn-outline-primary">編輯</a>
            <a href="{url_prefix}/admin/branches/delete/{b.id}/" class="btn btn-sm btn-outline-danger" onclick="return confirm('確定刪除？刪除分店將連帶刪除其下所有資料！')">刪除</a>
        """
        company_name = f"{b.company.name}" if not company else "" # 如果是在公司視圖下，不需顯示公司名
        company_col = f"<td>{company_name}</td>" if not company else ""
        
        branches_html += f"""
        <tr>
            <td>{b.code}</td>
            <td>{b.name}</td>
            {company_col}
            <td>{b.address or ''}</td>
            <td>{b.phone or ''}</td>
            <td>{action_btns}</td>
        </tr>
        """
        
    company_th = "<th>所屬公司</th>" if not company else ""
    
    content = f"""
    <div class="container-fluid">
        <h1 class="mb-4"><i class="fas fa-store"></i> 分店管理</h1>
        <div class="mb-3">
            <a href="{url_prefix}/admin/branches/add/" class="btn btn-primary"><i class="fas fa-plus"></i> 新增分店</a>
        </div>
        <div class="card">
            <div class="card-body">
                <div class="table-responsive">
                    <table class="table table-hover">
                        <thead>
                            <tr>
                                <th>代碼</th>
                                <th>分店名稱</th>
                                {company_th}
                                <th>地址</th>
                                <th>電話</th>
                                <th>操作</th>
                            </tr>
                        </thead>
                        <tbody>
                            {branches_html if branches_html else f'<tr><td colspan="{7 if not company else 6}" class="text-center">暫無分店資料</td></tr>'}
                        </tbody>
                    </table>
                </div>
            </div>
        </div>
    </div>
    """
    return render(request, 'base.html', {'page_title': '分店管理', 'content': content, 'company_code': company_code})

@login_required
def add_branch(request, company_code=None):
    """新增分店"""
    company, branch, staff, current_company_code = get_company_context(request, company_code)
    
    # 權限檢查
    if not request.user.is_superuser and not request.user.username.startswith('company_'):
        if not staff or staff.role not in [Staff.ROLE_COMPANY_OWNER, Staff.ROLE_COMPANY_ADMIN]:
            messages.error(request, "權限不足")
            return redirect('company_admin_dashboard', company_code=current_company_code)

    # 額度檢查
    if company:
        limit = company.get_limit('branches')
        current_count = Branch.objects.filter(company=company).count()
        if current_count >= limit:
            messages.error(request, f"您的分店配額已達上限（{limit} 間），若需擴充請聯繫系統管理員。")
            return redirect('company_admin_branches', company_code=current_company_code)

    if request.method == 'POST':
        form = BranchForm(request.POST)
        if form.is_valid():
            new_branch = form.save(commit=False)
            if company:
                new_branch.company = company
            new_branch.save()
            messages.success(request, f"成功新增分店：{new_branch.name}")
            return redirect('company_admin_branches', company_code=current_company_code)
    else:
        form = BranchForm()
        # 如果是在公司視圖下，預設隱藏公司選擇欄位
        
    cancel_url = f"/{company_code}/admin/branches/" if company_code else "/admin/branches/"
    
    context = {
        'form': form,
        'page_title': '新增分店',
        'form_title': '新增分店資料',
        'submit_text': '確認新增',
        'cancel_url': cancel_url,
    }
    return render(request, 'core/add_form.html', context)

@login_required
def edit_branch(request, branch_id, company_code=None):
    """編輯分店"""
    company, branch, staff, current_company_code = get_company_context(request, company_code)
    target_branch = get_object_or_404(Branch, id=branch_id)
    
    # 權限與範圍檢查
    if not request.user.is_superuser and not request.user.username.startswith('company_'):
        if not staff or staff.role not in [Staff.ROLE_COMPANY_OWNER, Staff.ROLE_COMPANY_ADMIN]:
            messages.error(request, "權限不足")
            return redirect('company_admin_dashboard', company_code=current_company_code)
        if target_branch.company != company:
            messages.error(request, "無法存取該分店")
            return redirect('company_admin_branches', company_code=current_company_code)

    if request.method == 'POST':
        form = BranchForm(request.POST, instance=target_branch)
        if form.is_valid():
            form.save()
            messages.success(request, f"分店 {target_branch.name} 更新成功")
            return redirect('company_admin_branches', company_code=current_company_code)
    else:
        form = BranchForm(instance=target_branch)
        
    cancel_url = f"/{company_code}/admin/branches/" if company_code else "/admin/branches/"
    
    context = {
        'form': form,
        'page_title': '編輯分店',
        'form_title': f'編輯分店：{target_branch.name}',
        'submit_text': '儲存更新',
        'cancel_url': cancel_url,
    }
    return render(request, 'core/add_form.html', context)

@login_required
def delete_branch(request, branch_id, company_code=None):
    """刪除分店"""
    company, branch, staff, current_company_code = get_company_context(request, company_code)
    target_branch = get_object_or_404(Branch, id=branch_id)
    
    if not request.user.is_superuser and not request.user.username.startswith('company_'):
        if not staff or staff.role not in [Staff.ROLE_COMPANY_OWNER, Staff.ROLE_COMPANY_ADMIN]:
            messages.error(request, "權限不足")
            return redirect('company_admin_dashboard', company_code=current_company_code)
        if target_branch.company != company:
            messages.error(request, "無法存取該分店")
            return redirect('company_admin_branches', company_code=current_company_code)
            
    try:
        # 分店下可能有很多關聯資料，通常設為 PROTECT，這裡簡單嘗試刪除
        target_branch.delete()
        messages.success(request, "分店已刪除")
    except Exception as e:
        messages.error(request, f"刪除失敗 (可能有關聯資料未清空): {e}")
        
    return redirect('company_admin_branches', company_code=current_company_code)


@login_required
def admin_inventory_transfers(request, company_code=None):
    """庫存調撥單列表"""
    company, branch, staff, current_company_code = get_company_context(request, company_code)
    
    if not request.user.is_superuser:
        if not staff or staff.role == Staff.ROLE_STAFF:
            return redirect('company_admin_dashboard', company_code=current_company_code) if current_company_code else redirect('admin_dashboard')
    
    queryset = InventoryTransfer.objects.select_related('item', 'from_branch', 'to_branch', 'requested_by', 'approved_by').filter(item__company=company)
    
    # 分店管理員只能看到自己分店相關的調撥 (轉入或轉出)
    if not request.user.is_superuser and staff.role == Staff.ROLE_BRANCH_ADMIN:
        from django.db.models import Q
        queryset = queryset.filter(Q(from_branch=staff.branch) | Q(to_branch=staff.branch))
        
    transfers = queryset.order_by('-created_at')
    url_prefix = f"/{company_code}" if company_code else ""
    
    rows_html = ""
    for tf in transfers:
        from_name = tf.from_branch.name if tf.from_branch else '總倉庫'
        to_name = tf.to_branch.name if tf.to_branch else '總倉庫'
        status_badges = {
            'pending': 'bg-warning', 
            'approved': 'bg-info', 
            'confirmed': 'bg-primary',
            'shipped': 'bg-primary',
            'received': 'bg-success', 
            'rejected': 'bg-danger', 
            'canceled': 'bg-secondary'
        }
        badge_class = status_badges.get(tf.status, 'bg-secondary')
        
        # 狀態機按鈕邏輯
        actions = []
        is_hq_admin = request.user.is_superuser or (staff and staff.role in [Staff.ROLE_COMPANY_ADMIN, Staff.ROLE_COMPANY_OWNER])
        
        if tf.status == 'pending':
            # 第一關：總部審核
            if is_hq_admin:
                actions.append(f'<a href="{url_prefix}/admin/inventory/transfer/{tf.id}/approve/" class="btn btn-sm btn-success">同意</a>')
                actions.append(f'<a href="{url_prefix}/admin/inventory/transfer/{tf.id}/reject/" class="btn btn-sm btn-danger" onclick="return confirm(\'確定要拒絕嗎？\')">拒絕</a>')
            elif tf.requested_by == request.user:
                actions.append(f'<a href="{url_prefix}/admin/inventory/transfer/{tf.id}/cancel/" class="btn btn-sm btn-outline-secondary">取消</a>')
            else:
                actions.append('<small class="text-muted">等待總部審核</small>')
                
        elif tf.status == 'approved':
            # 第二關：出貨方確認 (接單)
            is_from_branch_admin = (staff and staff.role == Staff.ROLE_BRANCH_ADMIN and tf.from_branch == staff.branch) or (is_hq_admin and tf.from_branch is None)
            if is_from_branch_admin:
                actions.append(f'<a href="{url_prefix}/admin/inventory/transfer/{tf.id}/confirm_order/" class="btn btn-sm btn-info text-white">確認接單</a>')
                actions.append(f'<a href="{url_prefix}/admin/inventory/transfer/{tf.id}/reject_order/" class="btn btn-sm btn-outline-danger">拒絕支援</a>')
            else:
                from_name_display = tf.from_branch.name if tf.from_branch else "總倉庫"
                actions.append(f'<small class="text-muted">等待 {from_name_display} 確認</small>')
                
        elif tf.status == 'confirmed':
            # 第三關：出貨方執行 (出貨)
            # 出貨方權限判斷：(分店管理員 且 是該分店) OR (總部管理員 且 出貨方是總倉)
            can_ship = (staff and staff.role == Staff.ROLE_BRANCH_ADMIN and tf.from_branch == staff.branch) or \
                       (is_hq_admin and tf.from_branch is None)
            
            if can_ship:
                actions.append(f'<a href="{url_prefix}/admin/inventory/transfer/{tf.id}/ship/" class="btn btn-sm btn-primary">確認出貨</a>')
            else:
                actions.append('<small class="text-muted">等待發貨</small>')
                
        elif tf.status == 'shipped':
            # 第四關：收貨方確認 (完成)
            is_to_branch_admin = (staff and staff.role == Staff.ROLE_BRANCH_ADMIN and tf.to_branch == staff.branch) or (is_hq_admin and tf.to_branch is None) or (is_hq_admin and tf.to_branch)
            if is_to_branch_admin:
                actions.append(f'<a href="{url_prefix}/admin/inventory/transfer/{tf.id}/receive/" class="btn btn-sm btn-success">確認收貨</a>')
            else:
                actions.append('<small class="text-muted">待收貨</small>')
        
        actions_html = " ".join(actions)
        
        rows_html += f"""
        <tr>
            <td>{tf.created_at.strftime('%Y-%m-%d %H:%M')}</td>
            <td>{tf.item.name}</td>
            <td>{tf.qty} {tf.item.unit}</td>
            <td>{from_name} → {to_name}</td>
            <td><span class="badge {badge_class}">{tf.get_status_display()}</span></td>
            <td>{tf.requested_by.get_full_name() or tf.requested_by.username if tf.requested_by else ''}</td>
            <td>{actions_html}</td>
        </tr>
        """
        
    content = f"""
    <div class="container-fluid">
        <h1 class="mb-4"><i class="fas fa-truck"></i> 庫存調撥管理</h1>
        <div class="mb-3">
            <a href="{url_prefix}/admin/inventory/transfer/add/" class="btn btn-primary"><i class="fas fa-plus"></i> 新增調撥申請</a>
        </div>
        <div class="card">
            <div class="card-body">
                <div class="table-responsive">
                    <table class="table table-hover">
                        <thead class="table-dark">
                            <tr><th>時間</th><th>品項</th><th>數量</th><th>路徑</th><th>狀態</th><th>申請人</th><th>操作</th></tr>
                        </thead>
                        <tbody>
                            {rows_html if rows_html else '<tr><td colspan="7" class="text-center">尚無調撥記錄</td></tr>'}
                        </tbody>
                    </table>
                </div>
            </div>
        </div>
    </div>
    """
    return render(request, 'base.html', {'page_title': '庫存調撥', 'content': content, 'company_code': company_code})

@login_required
def add_inventory_transfer(request, company_code=None):
    """申請庫存調撥"""
    company, branch, staff, current_company_code = get_company_context(request, company_code)
    
    if request.method == 'POST':
        form = InventoryTransferForm(request.POST, company=company)
        if form.is_valid():
            tf = form.save(commit=False)
            tf.requested_by = request.user
            
            # 特殊邏輯：如果是總部建立 且 出貨方是總倉 -> 直接進到待出貨 (跳過審核與確認)
            is_hq_admin = request.user.is_superuser or (staff and staff.role in [Staff.ROLE_COMPANY_OWNER, Staff.ROLE_COMPANY_ADMIN])
            if is_hq_admin and tf.from_branch is None:
                tf.status = 'confirmed'
                tf.approved_by = request.user
                
            tf.save()
            messages.success(request, '調撥申請已提交')
            if current_company_code:
                return redirect('company_admin_inventory_transfers', company_code=current_company_code)
            return redirect('admin_inventory_transfers')
    else:
        form = InventoryTransferForm(company=company)
        # 如果是分店管理員，預設收貨分店為自己
        if staff and staff.role == Staff.ROLE_BRANCH_ADMIN:
            form.initial['to_branch'] = staff.branch
            
    cancel_url = f"/{current_company_code}/admin-inventory-transfers/" if current_company_code else "/admin-inventory-transfers/"
    return render(request, 'core/add_form.html', {'form': form, 'page_title': '新增調撥申請', 'submit_text': '提交申請', 'cancel_url': cancel_url, 'company_code': current_company_code})

@login_required
def process_inventory_transfer(request, transfer_id, action, company_code=None):
    """處理調撥單流程：同意、拒絕、出貨、收貨、取消"""
    company, branch, staff, current_company_code = get_company_context(request, company_code)
    tf = get_object_or_404(InventoryTransfer, id=transfer_id)
    
    redirect_url = f"/{current_company_code}/admin-inventory-transfers/" if current_company_code else "/admin-inventory-transfers/"
    
    # 流程控制
    is_hq_admin = request.user.is_superuser or (staff and staff.role in [Staff.ROLE_COMPANY_OWNER, Staff.ROLE_COMPANY_ADMIN])
    
    if action == 'approve':
        if not is_hq_admin:
            messages.error(request, "權限不足，需由總公司核准")
        else:
            tf.status = 'approved'
            tf.approved_by = request.user
            tf.save()
            messages.success(request, '總公司已核准，等待出貨店確認')
            
    elif action == 'reject':
        if not is_hq_admin:
            messages.error(request, "權限不足")
        else:
            tf.status = 'rejected'
            tf.approved_by = request.user
            tf.save()
            messages.success(request, '已拒絕調撥申請')
            
    elif action == 'confirm_order':
        # 出貨分店確認接單
        is_from_branch_admin = (staff and staff.role == Staff.ROLE_BRANCH_ADMIN and tf.from_branch == staff.branch) or (is_hq_admin and tf.from_branch is None)
        if is_from_branch_admin and tf.status == 'approved':
            tf.status = 'confirmed'
            tf.save()
            messages.success(request, '已確認收單，請儘速安排出貨')
        else:
            messages.error(request, '權限不符或狀態錯誤')

    elif action == 'reject_order':
        # 出貨分店拒絕支援
        is_from_branch_admin = (staff and staff.role == Staff.ROLE_BRANCH_ADMIN and tf.from_branch == staff.branch) or (is_hq_admin and tf.from_branch is None)
        if is_from_branch_admin:
            tf.status = 'rejected'
            tf.note += f"\n分店拒絕原因: 庫存不足或無法支援 (由 {request.user.username} 標記)"
            tf.save()
            messages.success(request, '已拒絕此項支援請求')
        else:
            messages.error(request, '權限不符')
            
    elif action == 'cancel':
        if tf.requested_by == request.user and tf.status == 'pending':
            tf.status = 'canceled'
            tf.save()
            messages.success(request, '申請已取消')
        else:
            messages.error(request, '無法取消')
            
    elif action == 'ship':
        # 檢查權限：公司級或出貨分店
        can_ship = (is_hq_admin or (staff and staff.role == Staff.ROLE_BRANCH_ADMIN and tf.from_branch == staff.branch))
        if can_ship and tf.status == 'confirmed':
            # 扣除出貨方庫存
            InventoryTransaction.objects.create(
                item=tf.item,
                branch=tf.from_branch,
                type='tf_out',
                qty=-tf.qty,
                operator=request.user,
                transfer=tf,
                note=f'調撥出庫 (單號: {tf.id})'
            )
            tf.status = 'shipped'
            import django.utils.timezone as timezone
            tf.shipped_at = timezone.now()
            tf.save()
            messages.success(request, '已確認出貨，庫存已扣除')
        else:
            messages.error(request, '尚未確認接單或權限不符')
            
    elif action == 'receive':
        # 檢查權限：公司級或收貨分店
        is_to_branch_admin = (is_hq_admin and tf.to_branch is None) or (staff and staff.role == Staff.ROLE_BRANCH_ADMIN and tf.to_branch == staff.branch) or (is_hq_admin and tf.to_branch)
        if is_to_branch_admin and tf.status == 'shipped':
            # 增加收貨方庫存
            InventoryTransaction.objects.create(
                item=tf.item,
                branch=tf.to_branch,
                type='tf_in',
                qty=tf.qty,
                operator=request.user,
                transfer=tf,
                note=f'調撥入庫 (單號: {tf.id})'
            )
            tf.status = 'received'
            import django.utils.timezone as timezone
            tf.received_at = timezone.now()
            tf.save()
            messages.success(request, '已確認收貨，庫存已入帳')
        else:
            messages.error(request, '無法收貨')
            
    return redirect(redirect_url)
