import os
import sys

log_path = r"d:\Python\system_project\beautybook\web\fix_log.txt"
file_path = r"d:\Python\system_project\beautybook\web\templates\base.html"

def log(msg):
    with open(log_path, "a", encoding="utf-8") as f:
        f.write(msg + "\n")
    print(msg)

try:
    log("Starting script")
    # Read the file with 'replace' to handle current corruption if any
    with open(file_path, "rb") as f:
        raw_content = f.read()

    log(f"File size: {len(raw_content)}")

    # Try to detect if it's UTF-16
    try:
        content = raw_content.decode("utf-16")
        log("Decoded as UTF-16")
    except Exception as e:
        log(f"UTF-16 failed: {e}")
        content = raw_content.decode("utf-8", errors="replace")
        log("Decoded as UTF-8 (with replace)")

    # We want to replace the navigation part.
    nav_start_marker = '<nav class="nav flex-column">'
    nav_end_marker = '</nav>'

    start_idx = content.find(nav_start_marker)
    end_idx = content.find(nav_end_marker, start_idx)

    if start_idx == -1 or end_idx == -1:
        log(f"Error: Could not find nav markers. start={start_idx}, end={end_idx}")
        # Search for part of the marker
        log(f"Marker Part Find: {content.find('<nav class=')}")
    else:
        new_nav = """<nav class="nav flex-column">
                        {% if user.is_authenticated %}
                        {% if user.is_staff %}
                        <!-- 工作人員選單 -->
                        {% if user.username|slice:":8" == "company_" %}
                        <!-- 公司直接登入 -->
                        {% with company_code=user.username|slice:"8:" %}
                        <a class="nav-link mb-2" href="/{{ company_code }}/admin-dashboard/">
                            <i class="fas fa-tachometer-alt"></i> 首頁
                        </a>
                        <a class="nav-link mb-2" href="/{{ company_code }}/admin-appointments/">
                            <i class="fas fa-calendar-check"></i> 預約
                        </a>
                        <a class="nav-link mb-2" href="/{{ company_code }}/admin-customers/">
                            <i class="fas fa-users"></i> 會員
                        </a>
                        <a class="nav-link mb-2" href="/{{ company_code }}/admin-inventory/">
                            <i class="fas fa-boxes"></i> 庫存
                        </a>
                        <a class="nav-link mb-2" href="/{{ company_code }}/admin-services/">
                            <i class="fas fa-concierge-bell"></i> 服務
                        </a>
                        <a class="nav-link mb-2" href="/{{ company_code }}/admin-rooms/">
                            <i class="fas fa-door-open"></i> 房間
                        </a>
                        {% if user.is_superuser or user.staff.role == 'company_owner' %}
                        <a class="nav-link mb-2" href="/{{ company_code }}/admin/branches/">
                            <i class="fas fa-store"></i> 分店管理
                        </a>
                        {% endif %}
                        <a class="nav-link mb-2" href="/{{ company_code }}/admin/line-bot/">
                            <i class="fas fa-robot"></i> LINE Bot管理
                        </a>
                        <a class="nav-link mb-2" href="/{{ company_code }}/admin/payment-methods/">
                            <i class="fas fa-credit-card"></i> 付款方式
                        </a>
                        <a class="nav-link mb-2" href="/{{ company_code }}/admin/member-points/">
                            <i class="fas fa-coins"></i> 會員點數
                        </a>
                        <a class="nav-link mb-2" href="/{{ company_code }}/admin/staffs/">
                            <i class="fas fa-id-card"></i> 員工
                        </a>
                        <a class="nav-link mb-2" href="/{{ company_code }}/admin/access-logs/">
                            <i class="fas fa-file-alt"></i> 查詢記錄
                        </a>
                        {% endwith %}
                        {% else %}
                        <!-- 從員工記錄獲取公司代碼 -->
                        {% if user.staff and user.staff.branch and user.staff.branch.company %}
                        {% with company_code=user.staff.branch.company.code %}
                        <a class="nav-link mb-2" href="/{{ company_code }}/admin-dashboard/">
                            <i class="fas fa-tachometer-alt"></i> 首頁
                        </a>
                        <a class="nav-link mb-2" href="/{{ company_code }}/admin-appointments/">
                            <i class="fas fa-calendar-check"></i> 預約
                        </a>
                        <a class="nav-link mb-2" href="/{{ company_code }}/admin-customers/">
                            <i class="fas fa-users"></i> 會員
                        </a>
                        {% if user.staff.role != 'staff' %}
                        <a class="nav-link mb-2" href="/{{ company_code }}/admin-inventory/">
                            <i class="fas fa-boxes"></i> 庫存
                        </a>
                        <a class="nav-link mb-2" href="/{{ company_code }}/admin-services/">
                            <i class="fas fa-concierge-bell"></i> 服務
                        </a>
                        <a class="nav-link mb-2" href="/{{ company_code }}/admin-rooms/">
                            <i class="fas fa-door-open"></i> 房間
                        </a>
                        {% if user.is_superuser or user.staff.role == 'company_owner' %}
                        <a class="nav-link mb-2" href="/{{ company_code }}/admin/branches/">
                            <i class="fas fa-store"></i> 分店管理
                        </a>
                        {% endif %}
                        {% if user.is_superuser or user.staff.role == 'company_admin' or user.staff.role == 'company_owner' %}
                        <a class="nav-link mb-2" href="/{{ company_code }}/admin/line-bot/">
                            <i class="fas fa-robot"></i> LINE Bot管理
                        </a>
                        {% endif %}
                        <a class="nav-link mb-2" href="/{{ company_code }}/admin/payment-methods/">
                            <i class="fas fa-credit-card"></i> 付款方式
                        </a>
                        {% endif %}
                        <a class="nav-link mb-2" href="/{{ company_code }}/admin/member-points/">
                            <i class="fas fa-coins"></i> 會員點數
                        </a>
                        <a class="nav-link mb-2" href="/{{ company_code }}/admin/staffs/">
                            <i class="fas fa-id-card"></i> 員工
                        </a>
                        <a class="nav-link mb-2" href="/{{ company_code }}/admin/access-logs/">
                            <i class="fas fa-file-alt"></i> 查詢記錄
                        </a>
                        {% endwith %}
                        {% elif company_code %}
                        <!-- 支援超級管理員 -->
                        <a class="nav-link mb-2" href="/{{ company_code }}/admin-dashboard/">
                            <i class="fas fa-tachometer-alt"></i> 首頁
                        </a>
                        <a class="nav-link mb-2" href="/{{ company_code }}/admin-appointments/">
                            <i class="fas fa-calendar-check"></i> 預約
                        </a>
                        <a class="nav-link mb-2" href="/{{ company_code }}/admin-customers/">
                            <i class="fas fa-users"></i> 會員
                        </a>
                        <a class="nav-link mb-2" href="/{{ company_code }}/admin-inventory/">
                            <i class="fas fa-boxes"></i> 庫存
                        </a>
                        <a class="nav-link mb-2" href="/{{ company_code }}/admin-services/">
                            <i class="fas fa-concierge-bell"></i> 服務
                        </a>
                        <a class="nav-link mb-2" href="/{{ company_code }}/admin-rooms/">
                            <i class="fas fa-door-open"></i> 房間
                        </a>
                        {% if user.is_superuser or user.staff.role == 'company_owner' %}
                        <a class="nav-link mb-2" href="/{{ company_code }}/admin/branches/">
                            <i class="fas fa-store"></i> 分店管理
                        </a>
                        {% endif %}
                        {% if user.is_superuser or user.staff.role == 'company_admin' or user.staff.role == 'company_owner' %}
                        <a class="nav-link mb-2" href="/{{ company_code }}/admin/line-bot/">
                            <i class="fas fa-robot"></i> LINE Bot管理
                        </a>
                        {% endif %}
                        <a class="nav-link mb-2" href="/{{ company_code }}/admin/payment-methods/">
                            <i class="fas fa-credit-card"></i> 付款方式
                        </a>
                        <a class="nav-link mb-2" href="/{{ company_code }}/admin/member-points/">
                            <i class="fas fa-coins"></i> 會員點數
                        </a>
                        <a class="nav-link mb-2" href="/{{ company_code }}/admin/staffs/">
                            <i class="fas fa-id-card"></i> 員工
                        </a>
                        <a class="nav-link mb-2" href="/{{ company_code }}/admin/access-logs/">
                            <i class="fas fa-file-alt"></i> 查詢記錄
                        </a>
                        {% endif %}
                        {% endif %}
                        {% else %}
                        <!-- 一般會員選單 -->
                        <a class="nav-link mb-2" href="#">
                            <i class="fas fa-home"></i> 我的首頁
                        </a>
                        {% endif %}
                        <hr class="text-white">
                        <a class="nav-link mb-2" href="{% url 'change_password' %}">
                            <i class="fas fa-key"></i> 修改密碼
                        </a>
                        <a class="nav-link mb-2" href="{% url 'company_logout' %}">
                            <i class="fas fa-sign-out-alt"></i> 登出
                        </a>
                        {% else %}
                        <a class="nav-link mb-2" href="{% url 'unified_login' %}">
                            <i class="fas fa-sign-in-alt"></i> 登入
                        </a>
                        {% endif %}"""
        
        final_content = content[:start_idx] + new_nav + content[end_idx + len(nav_end_marker):]
        
        with open(file_path, "w", encoding="utf-8") as f:
            f.write(final_content)
        log("Successfully updated base.html")

except Exception as e:
    log(f"Unhandled exception: {e}")
    sys.exit(1)
