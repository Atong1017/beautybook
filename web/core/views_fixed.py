from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from django.contrib.auth.models import User
from django.contrib.auth import authenticate, login, logout
from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_http_methods
from django.contrib.auth.decorators import login_required
from .models import Company
# ?ºæœ¬ç®¡ç?è¦–å??½æ•¸
from django.shortcuts import render, redirect
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from .models import Company, Branch, Staff, Customer, Service, Room, InventoryItem, Appointment, TopUpRecord
from .forms import CustomerForm, ServiceForm, RoomForm, InventoryItemForm, AppointmentForm

@login_required
def admin_dashboard(request):
    """ç®¡ç??€è¡¨æ¿ - ?¥æ?æª¢è?"""
    # ?²å??€?‰é?ç´„æ•¸??    appointments = Appointment.objects.select_related('customer', 'service', 'staff', 'branch').order_by('start_at')
    
    # å°‡é?ç´„æ•¸?šè??›ç‚º JSON ?¼å?ä¾›æ—¥?†ä½¿??    appointments_data = []
    for appointment in appointments:
        # ?¹æ??€?‹è¨­å®šé???        status_colors = {
            'confirmed': '#28a745',  # ç¶ è‰²
            'pending': '#ffc107',    # é»ƒè‰²
            'canceled': '#dc3545',   # ç´…è‰²
            'no_show': '#dc3545',   # ç´…è‰²
            'done': '#17a2b8',      # ?è‰²
        }
        color = status_colors.get(appointment.status, '#6c757d')
        
        appointments_data.append({
            'id': appointment.id,
            'title': f"{appointment.customer.name} - {appointment.service.name}",
            'start': appointment.start_at.isoformat() if appointment.start_at else None,
            'end': appointment.end_at.isoformat() if appointment.end_at else None,
            'status': appointment.status,
            'customer': appointment.customer.name,
            'service': appointment.service.name,
            'staff': f"{appointment.staff.user.first_name}{appointment.staff.user.last_name}" if appointment.staff else '',
            'branch': appointment.branch.name if appointment.branch else '',
            'backgroundColor': color,  # ?Œæ™¯é¡è‰²
            'borderColor': color,      # ?Šæ?é¡è‰²
            'textColor': '#ffffff',    # ?‡å?é¡è‰²
        })
    
    import json
    appointments_json = json.dumps(appointments_data, ensure_ascii=False)
    
    # ?µå»º?¥æ? HTML ?§å®¹
    content = f"""
    <div class="container-fluid">
        <h1 class="mb-4"><i class="fas fa-calendar-alt"></i> ?ç??¥æ?</h1>
        
        <div class="row">
            <div class="col-12">
                <div class="card">
                    <div class="card-body">
                        <div id="calendar"></div>
                    </div>
                </div>
            </div>
        </div>
    </div>
    
    <script>
    // ?å??–æ—¥??    document.addEventListener('DOMContentLoaded', function() {{
        var calendarEl = document.getElementById('calendar');
        var calendar = new FullCalendar.Calendar(calendarEl, {{
            initialView: 'dayGridMonth',
            locale: 'zh-tw',
            headerToolbar: {{
                left: 'prev,next today',
                center: 'title',
                right: 'dayGridMonth,timeGridWeek,timeGridDay'
            }},
            events: {appointments_json},
            eventDisplay: 'block',  // æ¢ç?é¡¯ç¤º
            eventClick: function(info) {{
                // é»æ?äº‹ä»¶?‚è·³è½‰åˆ°ç·¨è¼¯?é¢
                window.location.href = '/admin/appointments/edit/' + info.event.id + '/';
            }},
            height: 'auto',
            contentHeight: 'auto',
        }});
        calendar.render();
    }});
    </script>
    """
    
    context = {
        'page_title': '?ç??¥æ?',
        'content': content,
    }
    return render(request, 'base.html', context)

@login_required  
def admin_appointments(request):
    """?ç?ç®¡ç?"""
    appointments = Appointment.objects.select_related('customer', 'service', 'staff').order_by('-start_at')[:20]
    
    # ?µå»º?ç??—è¡¨??HTML ?§å®¹
    appointments_html = ""
    for appointment in appointments:
        # ?¹æ??€?‹è¨­å®šå¾½ç« é???        status_color = 'success' if appointment.status == 'confirmed' else 'warning' if appointment.status == 'pending' else 'danger' if appointment.status in ['canceled', 'no_show'] else 'info'
        
        # ?¹æ?æ¬Šé?æ±ºå??¯å¦é¡¯ç¤º?ªé™¤?‰é?
        delete_button = f'<a href="/admin/appointments/delete/{appointment.id}/" class="btn btn-sm btn-outline-danger" onclick="return confirm(\'ç¢ºå?è¦åˆª?¤é€™å€‹é?ç´„å?ï¼Ÿ\')"><i class="fas fa-trash"></i> ?ªé™¤</a>' if request.user.is_superuser else ''
        
        appointments_html += f"""
        <tr>
            <td>{appointment.id}</td>
            <td>{appointment.customer.name if appointment.customer else 'N/A'}</td>
            <td>{appointment.service.name if appointment.service else 'N/A'}</td>
            <td>{appointment.start_at.strftime('%Y-%m-%d %H:%M') if appointment.start_at else 'N/A'}</td>
            <td><span class="badge bg-{status_color}">{appointment.status}</span></td>
            <td>
                <a href="/admin/appointments/edit/{appointment.id}/" class="btn btn-sm btn-outline-primary">
                    <i class="fas fa-edit"></i> ç·¨è¼¯
                </a>
                {delete_button}
            </td>
        </tr>
        """
    
    content = f"""
    <div class="container-fluid">
        <h1 class="mb-4"><i class="fas fa-calendar"></i> ?ç?ç®¡ç?</h1>
        
        <div class="row mb-3">
            <div class="col-12">
                <button class="btn btn-primary" onclick="addAppointment()">
                    <i class="fas fa-plus"></i> ?°å??ç?
                </button>
            </div>
        </div>
        
        <div class="row">
            <div class="col-12">
                <div class="card">
                    <div class="card-header">
                        <h5><i class="fas fa-list"></i> ?ç??—è¡¨</h5>
                    </div>
                    <div class="card-body">
                        <div class="table-responsive">
                            <table class="table table-hover">
                                <thead>
                                    <tr>
                                        <th>ID</th>
                                        <th>å®¢æˆ¶</th>
                                        <th>?å?</th>
                                        <th>?‚é?</th>
                                        <th>?€??/th>
                                        <th>?ä?</th>
                                    </tr>
                                </thead>
                                <tbody>
                                    {appointments_html if appointments_html else '<tr><td colspan="6" class="text-center">?«ç„¡?ç?è¨˜é?</td></tr>'}
                                </tbody>
                            </table>
                        </div>
                    </div>
                </div>
            </div>
        </div>
    </div>
    """
    
    context = {
        'page_title': '?ç?ç®¡ç?',
        'content': content,
    }
    return render(request, 'base.html', context)

@login_required
def admin_customers(request):
    """å®¢æˆ¶ç®¡ç?"""
    customers = Customer.objects.order_by('-id')[:20]
    
    # ?µå»ºå®¢æˆ¶?—è¡¨??HTML ?§å®¹
    customers_html = ""
    for customer in customers:
        customers_html += f"""
        <tr>
            <td>{customer.id}</td>
            <td>{customer.name}</td>
            <td>{customer.phone}</td>
            <td>{customer.email if customer.email else 'N/A'}</td>
            <td><span class="badge bg-info">{customer.balance} é»?/span></td>
            <td>
                <a href="/admin/customers/edit/{customer.id}/" class="btn btn-sm btn-outline-primary">
                    <i class="fas fa-edit"></i> ç·¨è¼¯
                </a>
                <a href="/admin/customers/delete/{customer.id}/" class="btn btn-sm btn-outline-danger" onclick="return confirm('ç¢ºå?è¦åˆª?¤é€™å€‹å®¢?¶å?ï¼?)">
                    <i class="fas fa-trash"></i> ?ªé™¤
                </a>
            </td>
        </tr>
        """
    
    content = f"""
    <div class="container-fluid">
        <h1 class="mb-4"><i class="fas fa-users"></i> å®¢æˆ¶ç®¡ç?</h1>
        
        <div class="row mb-3">
            <div class="col-12">
                <button class="btn btn-primary" onclick="addCustomer()">
                    <i class="fas fa-plus"></i> ?°å?å®¢æˆ¶
                </button>
            </div>
        </div>
        
        <div class="row">
            <div class="col-12">
                <div class="card">
                    <div class="card-header">
                        <h5><i class="fas fa-list"></i> å®¢æˆ¶?—è¡¨</h5>
                    </div>
                    <div class="card-body">
                        <div class="table-responsive">
                            <table class="table table-hover">
                                <thead>
                                    <tr>
                                        <th>ID</th>
                                        <th>å§“å?</th>
                                        <th>?»è©±</th>
                                        <th>ä¿¡ç®±</th>
                                        <th>é¤˜é?</th>
                                        <th>?ä?</th>
                                    </tr>
                                </thead>
                                <tbody>
                                    {customers_html if customers_html else '<tr><td colspan="6" class="text-center">?«ç„¡å®¢æˆ¶è¨˜é?</td></tr>'}
                                </tbody>
                            </table>
                        </div>
                    </div>
                </div>
            </div>
        </div>
    </div>
    """
    
    context = {
        'page_title': 'å®¢æˆ¶ç®¡ç?',
        'content': content,
    }
    return render(request, 'base.html', context)

@login_required
def admin_inventory(request):
    """åº«å?ç®¡ç?"""
    inventory_items = InventoryItem.objects.select_related('company').order_by('name')[:20]
    
    # ?µå»ºåº«å??—è¡¨??HTML ?§å®¹
    inventory_html = ""
    for item in inventory_items:
        inventory_html += f"""
        <tr>
            <td>{item.id}</td>
            <td>{item.name}</td>
            <td>{item.sku}</td>
            <td>{item.unit}</td>
            <td><span class="badge bg-{'success' if item.is_active else 'secondary'}">{'?Ÿç”¨' if item.is_active else '?œç”¨'}</span></td>
        </tr>
        """
    
    content = f"""
    <div class="container-fluid">
        <h1 class="mb-4"><i class="fas fa-boxes"></i> åº«å?ç®¡ç?</h1>
        
        <div class="row mb-3">
            <div class="col-12">
                <button class="btn btn-primary" onclick="addInventory()">
                    <i class="fas fa-plus"></i> ?°å?åº«å??…ç›®
                </button>
            </div>
        </div>
        
        <div class="row">
            <div class="col-12">
                <div class="card">
                    <div class="card-header">
                        <h5><i class="fas fa-list"></i> åº«å??…ç›®?—è¡¨</h5>
                    </div>
                    <div class="card-body">
                        <div class="table-responsive">
                            <table class="table table-hover">
                                <thead>
                                    <tr>
                                        <th>ID</th>
                                        <th>?†å??ç¨±</th>
                                        <th>?†å?ç·¨è?</th>
                                        <th>?®ä?</th>
                                        <th>?€??/th>
                                    </tr>
                                </thead>
                                <tbody>
                                    {inventory_html if inventory_html else '<tr><td colspan="5" class="text-center">?«ç„¡åº«å??…ç›®</td></tr>'}
                                </tbody>
                            </table>
                        </div>
                    </div>
                </div>
            </div>
        </div>
    </div>
    """
    
    context = {
        'page_title': 'åº«å?ç®¡ç?',
        'content': content,
    }
    return render(request, 'base.html', context)

@login_required
def admin_services(request):
    """?å?ç®¡ç?"""
    services = Service.objects.select_related('company').order_by('name')[:20]
    
    # ?µå»º?å??—è¡¨??HTML ?§å®¹
    services_html = ""
    for service in services:
        services_html += f"""
        <tr>
            <td>{service.id}</td>
            <td>{service.name}</td>
            <td>${service.price}</td>
            <td>{service.duration_min} ?†é?</td>
            <td><span class="badge bg-{'success' if service.is_active else 'secondary'}">{'?Ÿç”¨' if service.is_active else '?œç”¨'}</span></td>
        </tr>
        """
    
    content = f"""
    <div class="container-fluid">
        <h1 class="mb-4"><i class="fas fa-concierge-bell"></i> ?å?ç®¡ç?</h1>
        
        <div class="row mb-3">
            <div class="col-12">
                <button class="btn btn-primary" onclick="addService()">
                    <i class="fas fa-plus"></i> ?°å??å?
                </button>
            </div>
        </div>
        
        <div class="row">
            <div class="col-12">
                <div class="card">
                    <div class="card-header">
                        <h5><i class="fas fa-list"></i> ?å??—è¡¨</h5>
                    </div>
                    <div class="card-body">
                        <div class="table-responsive">
                            <table class="table table-hover">
                                <thead>
                                    <tr>
                                        <th>ID</th>
                                        <th>?å??ç¨±</th>
                                        <th>?¹æ ¼</th>
                                        <th>?‚é•·</th>
                                        <th>?€??/th>
                                    </tr>
                                </thead>
                                <tbody>
                                    {services_html if services_html else '<tr><td colspan="5" class="text-center">?«ç„¡?å??…ç›®</td></tr>'}
                                </tbody>
                            </table>
                        </div>
                    </div>
                </div>
            </div>
        </div>
    </div>
    """
    
    context = {
        'page_title': '?å?ç®¡ç?',
        'content': content,
    }
    return render(request, 'base.html', context)

@login_required
def admin_rooms(request):
    """?¿é?ç®¡ç?"""
    rooms = Room.objects.select_related('branch').order_by('name')[:20]
    
    # ?µå»º?¿é??—è¡¨??HTML ?§å®¹
    rooms_html = ""
    for room in rooms:
        rooms_html += f"""
        <tr>
            <td>{room.id}</td>
            <td>{room.name}</td>
            <td><span class="badge bg-{'info' if room.allow_double else 'primary'}">{'?™äºº?? if room.allow_double else '?®äºº??}</span></td>
            <td>{'2 äº? if room.allow_double else '1 äº?}</td>
            <td><span class="badge bg-success">?¯ç”¨</span></td>
        </tr>
        """
    
    content = f"""
    <div class="container-fluid">
        <h1 class="mb-4"><i class="fas fa-door-open"></i> ?¿é?ç®¡ç?</h1>
        
        <div class="row mb-3">
            <div class="col-12">
                <button class="btn btn-primary" onclick="addRoom()">
                    <i class="fas fa-plus"></i> ?°å??¿é?
                </button>
            </div>
        </div>
        
        <div class="row">
            <div class="col-12">
                <div class="card">
                    <div class="card-header">
                        <h5><i class="fas fa-list"></i> ?¿é??—è¡¨</h5>
                    </div>
                    <div class="card-body">
                        <div class="table-responsive">
                            <table class="table table-hover">
                                <thead>
                                    <tr>
                                        <th>ID</th>
                                        <th>?¿é??ç¨±</th>
                                        <th>é¡å?</th>
                                        <th>å®¹é?</th>
                                        <th>?€??/th>
                                    </tr>
                                </thead>
                                <tbody>
                                    {rooms_html if rooms_html else '<tr><td colspan="5" class="text-center">?«ç„¡?¿é?è¨˜é?</td></tr>'}
                                </tbody>
                            </table>
                        </div>
                    </div>
                </div>
            </div>
        </div>
    </div>
    """
    
    context = {
        'page_title': '?¿é?ç®¡ç?',
        'content': content,
    }
    return render(request, 'base.html', context)

@login_required
def member_dashboard(request):
    """?ƒå“¡?€è¡¨æ¿"""
    return render(request, 'base.html', {'page_title': '?ƒå“¡é¦–é?'})

@login_required
def member_appointments(request):
    """?ƒå“¡?ç?"""
    return render(request, 'base.html', {'page_title': '?‘ç??ç?'})

@login_required
def member_profile(request):
    """?ƒå“¡è³‡æ?"""
    return render(request, 'base.html', {'page_title': '?‹äººè³‡æ?'})

@login_required
def member_points(request):
    """?ƒå“¡ç©å?"""
    return render(request, 'base.html', {'page_title': '?‘ç?ç©å?'})

# ?°å??Ÿèƒ½è¦–å?
@login_required
def add_customer(request):
    """?°å?å®¢æˆ¶"""
    if request.method == 'POST':
        form = CustomerForm(request.POST)
        if form.is_valid():
            customer = form.save(commit=False)
            # è¨­ç½®é»˜è??¬å¸
            customer.company = Company.objects.first()
            customer.save()
            messages.success(request, 'å®¢æˆ¶?°å??å?ï¼?)
            return redirect('admin_customers')
    else:
        form = CustomerForm()
    
    context = {
        'page_title': '?°å?å®¢æˆ¶',
        'form_title': 'å®¢æˆ¶è³‡è?',
        'form': form,
        'submit_text': '?°å?å®¢æˆ¶',
        'cancel_url': '/admin-customers/'
    }
    
    return render(request, 'core/add_form.html', context)

@login_required
def add_service(request):
    """?°å??å?"""
    if request.method == 'POST':
        form = ServiceForm(request.POST)
        if form.is_valid():
            try:
                service = form.save(commit=False)
                # è¨­ç½®?¶å??¨æˆ¶?„å…¬?¸å??†å?
                try:
                    staff = Staff.objects.get(user=request.user)
                    service.company = staff.branch.company
                    service.branch = staff.branch
                except Staff.DoesNotExist:
                    # å¦‚æ?æ²’æ??¡å·¥è¨˜é?ï¼Œä½¿?¨é?èªå€?                    service.company = Company.objects.first()
                    service.branch = Branch.objects.first()
                
                # ä¸è¨­ç½?IDï¼Œè?è³‡æ?åº«è‡ª?•ç???                service.id = None
                service.save()
                messages.success(request, '?å??°å??å?ï¼?)
                return redirect('admin_services')
            except Exception as e:
                messages.error(request, f'?°å??å?å¤±æ?ï¼š{str(e)}')
    else:
        form = ServiceForm()
    
    context = {
        'page_title': '?°å??å?',
        'form_title': '?å?è³‡è?',
        'form': form,
        'submit_text': '?°å??å?',
        'cancel_url': '/admin-services/'
    }
    
    return render(request, 'core/add_form.html', context)

@login_required
def add_room(request):
    """?°å??¿é?"""
    if request.method == 'POST':
        form = RoomForm(request.POST)
        if form.is_valid():
            try:
                room = form.save(commit=False)
                # è¨­ç½®?¶å??¨æˆ¶?„å?åº?                try:
                    staff = Staff.objects.get(user=request.user)
                    room.branch = staff.branch
                except Staff.DoesNotExist:
                    # å¦‚æ?æ²’æ??¡å·¥è¨˜é?ï¼Œä½¿?¨ç¬¬ä¸€?‹å?åº?                    room.branch = Branch.objects.first()
                
                # ä¸è¨­ç½?IDï¼Œè?è³‡æ?åº«è‡ª?•ç???                room.id = None
                room.save()
                messages.success(request, '?¿é??°å??å?ï¼?)
                return redirect('admin_rooms')
            except Exception as e:
                messages.error(request, f'?°å??¿é?å¤±æ?ï¼š{str(e)}')
    else:
        form = RoomForm()
    
    context = {
        'page_title': '?°å??¿é?',
        'form_title': '?¿é?è³‡è?',
        'form': form,
        'submit_text': '?°å??¿é?',
        'cancel_url': '/admin-rooms/'
    }
    
    return render(request, 'core/add_form.html', context)

@login_required
def add_inventory(request):
    """?°å?åº«å??…ç›®"""
    if request.method == 'POST':
        form = InventoryItemForm(request.POST)
        if form.is_valid():
            item = form.save(commit=False)
            # è¨­ç½®?¶å??¨æˆ¶?„å…¬?¸å??†å?
            try:
                staff = Staff.objects.get(user=request.user)
                item.company = staff.branch.company
                item.branch = staff.branch
            except Staff.DoesNotExist:
                # å¦‚æ?æ²’æ??¡å·¥è¨˜é?ï¼Œä½¿?¨é?èªå€?                item.company = Company.objects.first()
                item.branch = Branch.objects.first()
            item.save()
            messages.success(request, 'åº«å??…ç›®?°å??å?ï¼?)
            return redirect('admin_inventory')
    else:
        form = InventoryItemForm()
    
    context = {
        'page_title': '?°å?åº«å??…ç›®',
        'form_title': 'åº«å??…ç›®è³‡è?',
        'form': form,
        'submit_text': '?°å?åº«å??…ç›®',
        'cancel_url': '/admin-inventory/'
    }
    
    return render(request, 'core/add_form.html', context)

@login_required
def add_appointment(request):
    """?°å??ç?"""
    if request.method == 'POST':
        form = AppointmentForm(request.POST)
        if form.is_valid():
            appointment = form.save(commit=False)
            # è¨­ç½®?¶å??¨æˆ¶?„å?åº?            try:
                staff = Staff.objects.get(user=request.user)
                appointment.branch = staff.branch
            except Staff.DoesNotExist:
                # å¦‚æ?æ²’æ??¡å·¥è¨˜é?ï¼Œä½¿?¨ç¬¬ä¸€?‹å?åº?                appointment.branch = Branch.objects.first()
            
            # ?ªå?è¨ˆç?çµæ??‚é?ï¼ˆå??œæ??‰æ?ä¾›ï?
            if not appointment.end_at and appointment.service:
                from datetime import timedelta
                appointment.end_at = appointment.start_at + timedelta(minutes=appointment.service.duration_min)
            
            # ?•ç?é»æ•¸??™¤?è¼¯
            if appointment.points_used > 0:
                # æª¢æŸ¥é»æ•¸?¯å¦è¶³å?ï¼ˆå??ç¤ºï¼Œä??»æ­¢?ç?ï¼?                if appointment.customer.balance < appointment.points_used:
                    shortage = appointment.points_used - appointment.customer.balance
                    messages.warning(request, f'æ³¨æ?ï¼šå®¢?¶é??¸ä?è¶³ï??€è¦?{appointment.points_used} é»ï??®å???{appointment.customer.balance} é»ï?ä¸è¶³ {shortage} é»ã€‚é?ç´„å?ç¹¼ç??²è?ï¼Œè??é?å®¢æˆ¶è£œå?é»æ•¸??)
                
                # ?´æ¥??™¤é»æ•¸ï¼ˆå?è¨±è??¸ï?
                appointment.customer.balance -= appointment.points_used
                appointment.customer.save()
            
            appointment.save()
            success_message = f'?ç??°å??å?ï¼?
            if appointment.points_used > 0:
                if appointment.customer.balance < 0:
                    success_message += f' æ³¨æ?ï¼šå®¢?¶é??¸é?é¡ç‚ºè² æ•¸ï¼ˆ{appointment.customer.balance} é»ï?ï¼Œè??é?å®¢æˆ¶è£œå?é»æ•¸??
                else:
                    success_message += ' é»æ•¸å·²æ‰£?¤ã€?
            messages.success(request, success_message)
            return redirect('admin_appointments')
    else:
        form = AppointmentForm()
    
    context = {
        'page_title': '?°å??ç?',
        'form_title': '?ç?è³‡è?',
        'form': form,
        'submit_text': '?°å??ç?',
        'cancel_url': '/admin-appointments/'
    }
    
    return render(request, 'core/add_form.html', context)

# ç·¨è¼¯?Œåˆª?¤å??½è???@login_required
def edit_customer(request, customer_id):
    """ç·¨è¼¯å®¢æˆ¶"""
    try:
        customer = Customer.objects.get(id=customer_id)
    except Customer.DoesNotExist:
        messages.error(request, 'å®¢æˆ¶ä¸å??¨ï?')
        return redirect('admin_customers')
    
    if request.method == 'POST':
        form = CustomerForm(request.POST, instance=customer)
        if form.is_valid():
            form.save()
            messages.success(request, 'å®¢æˆ¶?´æ–°?å?ï¼?)
            return redirect('admin_customers')
    else:
        form = CustomerForm(instance=customer)
    
    context = {
        'page_title': 'ç·¨è¼¯å®¢æˆ¶',
        'form_title': 'å®¢æˆ¶è³‡è?',
        'form': form,
        'submit_text': '?´æ–°å®¢æˆ¶',
        'cancel_url': '/admin-customers/'
    }
    
    return render(request, 'core/add_form.html', context)

@login_required
def delete_customer(request, customer_id):
    """?ªé™¤å®¢æˆ¶"""
    try:
        customer = Customer.objects.get(id=customer_id)
        customer.delete()
        messages.success(request, 'å®¢æˆ¶?ªé™¤?å?ï¼?)
    except Customer.DoesNotExist:
        messages.error(request, 'å®¢æˆ¶ä¸å??¨ï?')
    
    return redirect('admin_customers')

@login_required
def edit_service(request, service_id):
    """ç·¨è¼¯?å?"""
    try:
        service = Service.objects.get(id=service_id)
    except Service.DoesNotExist:
        messages.error(request, '?å?ä¸å??¨ï?')
        return redirect('admin_services')
    
    if request.method == 'POST':
        form = ServiceForm(request.POST, instance=service)
        if form.is_valid():
            form.save()
            messages.success(request, '?å??´æ–°?å?ï¼?)
            return redirect('admin_services')
    else:
        form = ServiceForm(instance=service)
    
    context = {
        'page_title': 'ç·¨è¼¯?å?',
        'form_title': '?å?è³‡è?',
        'form': form,
        'submit_text': '?´æ–°?å?',
        'cancel_url': '/admin-services/'
    }
    
    return render(request, 'core/add_form.html', context)

@login_required
def delete_service(request, service_id):
    """?ªé™¤?å?"""
    try:
        service = Service.objects.get(id=service_id)
        service.delete()
        messages.success(request, '?å??ªé™¤?å?ï¼?)
    except Service.DoesNotExist:
        messages.error(request, '?å?ä¸å??¨ï?')
    
    return redirect('admin_services')

@login_required
def edit_room(request, room_id):
    """ç·¨è¼¯?¿é?"""
    try:
        room = Room.objects.get(id=room_id)
    except Room.DoesNotExist:
        messages.error(request, '?¿é?ä¸å??¨ï?')
        return redirect('admin_rooms')
    
    if request.method == 'POST':
        form = RoomForm(request.POST, instance=room)
        if form.is_valid():
            form.save()
            messages.success(request, '?¿é??´æ–°?å?ï¼?)
            return redirect('admin_rooms')
    else:
        form = RoomForm(instance=room)
    
    context = {
        'page_title': 'ç·¨è¼¯?¿é?',
        'form_title': '?¿é?è³‡è?',
        'form': form,
        'submit_text': '?´æ–°?¿é?',
        'cancel_url': '/admin-rooms/'
    }
    
    return render(request, 'core/add_form.html', context)

@login_required
def delete_room(request, room_id):
    """?ªé™¤?¿é?"""
    try:
        room = Room.objects.get(id=room_id)
        room.delete()
        messages.success(request, '?¿é??ªé™¤?å?ï¼?)
    except Room.DoesNotExist:
        messages.error(request, '?¿é?ä¸å??¨ï?')
    
    return redirect('admin_rooms')

@login_required
def edit_appointment(request, appointment_id):
    """ç·¨è¼¯?ç?"""
    try:
        appointment = Appointment.objects.get(id=appointment_id)
    except Appointment.DoesNotExist:
        messages.error(request, '?ç?ä¸å??¨ï?')
        return redirect('admin_appointments')
    
    if request.method == 'POST':
        form = AppointmentForm(request.POST, instance=appointment)
        if form.is_valid():
            # ä¿å??Šç??‹ç”¨?¼é??¸ç®¡?†ï?å¾è¡¨?®ç? initial ?¸æ??²å?ï¼?            old_status = form.initial.get('status', appointment.status)
            old_points_used = form.initial.get('points_used', appointment.points_used)
            
            print(f'[DEBUG] è¡¨å–®?å??€?? {form.initial.get("status")}')
            print(f'[DEBUG] è¡¨å–®?å?é»æ•¸: {form.initial.get("points_used")}')
            print(f'[DEBUG] ?¶å??ç??€?? {appointment.status}')
            
            # ä¿å?è¡¨å–®?¸æ?
            appointment = form.save()
            
            # ?•ç?é»æ•¸?è¼¯
            print(f'[DEBUG] ?€?‹è??´æª¢?? {old_status} -> {appointment.status}')
            print(f'[DEBUG] ä½¿ç”¨é»æ•¸: {appointment.points_used}')
            print(f'[DEBUG] å®¢æˆ¶é¤˜é?: {appointment.customer.balance}')
            
            if old_status != appointment.status:
                print(f'[DEBUG] ?€?‹ç¢ºå¯¦è??´ä?')
                
                # ?…æ?1ï¼šå??å?æ¶ˆç??‹è??´ç‚º?–æ??€?‹ï??€?„é???                if (old_status not in [Appointment.CANCELED, Appointment.NO_SHOW] and 
                    appointment.status in [Appointment.CANCELED, Appointment.NO_SHOW] and 
                    appointment.points_used > 0):
                    
                    print(f'[DEBUG] ç¬¦å??€?„æ?ä»¶ï??‹å??€?„é???)
                    # ?€?„é???                    appointment.customer.balance += appointment.points_used
                    appointment.customer.save()
                    
                    print(f'[DEBUG] ?€?„å?é¤˜é?: {appointment.customer.balance}')
                    messages.success(request, f'?ç??´æ–°?å?ï¼é??¸å·²?€??{appointment.points_used} é»?)
                
                # ?…æ?2ï¼šå??–æ??€?‹è??´ç‚º?å?æ¶ˆç??‹ï??æ–°??™¤é»æ•¸
                elif (old_status in [Appointment.CANCELED, Appointment.NO_SHOW] and 
                      appointment.status not in [Appointment.CANCELED, Appointment.NO_SHOW] and 
                      appointment.points_used > 0):
                    
                    print(f'[DEBUG] ç¬¦å??æ–°???æ¢ä»¶ï¼Œé?å§‹æ‰£?¤é???)
                    # æª¢æŸ¥é»æ•¸?¯å¦è¶³å?
                    if appointment.customer.balance >= appointment.points_used:
                        # ??™¤é»æ•¸
                        appointment.customer.balance -= appointment.points_used
                        appointment.customer.save()
                        
                        print(f'[DEBUG] ??™¤å¾Œé?é¡? {appointment.customer.balance}')
                        messages.success(request, f'?ç??´æ–°?å?ï¼é??¸å·²??™¤ {appointment.points_used} é»?)
                    else:
                        print(f'[DEBUG] é»æ•¸ä¸è¶³ï¼Œç„¡æ³•æ‰£??)
                        messages.error(request, f'é»æ•¸ä¸è¶³ï¼Œé?è¦?{appointment.points_used} é»ï??®å???{appointment.customer.balance} é»?)
                        return redirect('admin_appointments')
                
                else:
                    print(f'[DEBUG] ä¸ç¬¦?ˆé??¸æ?ä½œæ?ä»?)
                    messages.success(request, '?ç??´æ–°?å?ï¼?)
            else:
                print(f'[DEBUG] ?€?‹æ??‰è???)
                messages.success(request, '?ç??´æ–°?å?ï¼?)
            
            return redirect('admin_appointments')
    else:
        form = AppointmentForm(instance=appointment)
    
    context = {
        'page_title': 'ç·¨è¼¯?ç?',
        'form_title': '?ç?è³‡è?',
        'form': form,
        'submit_text': '?´æ–°?ç?',
        'cancel_url': '/admin-appointments/'
    }
    
    return render(request, 'core/add_form.html', context)

@login_required
def delete_appointment(request, appointment_id):
    """?ªé™¤?ç? - ?ªæ?è¶…ç?ç®¡ç??¡å¯ä»¥åˆª??""
    # æª¢æŸ¥?¯å¦?ºè?ç´šç®¡?†å“¡
    if not request.user.is_superuser:
        messages.error(request, '?ªæ?è¶…ç?ç®¡ç??¡æ??½åˆª?¤é?ç´„ï?')
        return redirect('admin_appointments')
    
    try:
        appointment = Appointment.objects.get(id=appointment_id)
        
        # ?•ç?é»æ•¸?€?„é?è¼?        if appointment.points_used > 0:
            print(f'[DEBUG] ?ªé™¤?ç? - ?‹å??€?„é??? {appointment.points_used} é»?)
            print(f'[DEBUG] ?€?„å?é¤˜é?: {appointment.customer.balance}')
            
            appointment.customer.balance += appointment.points_used
            appointment.customer.save()
            
            print(f'[DEBUG] ?€?„å?é¤˜é?: {appointment.customer.balance}')
            messages.success(request, f'?ç??ªé™¤?å?ï¼é??¸å·²?€??{appointment.points_used} é»?)
        else:
            messages.success(request, '?ç??ªé™¤?å?ï¼?)
        
        appointment.delete()
    except Appointment.DoesNotExist:
        messages.error(request, '?ç?ä¸å??¨ï?')
    
    return redirect('admin_appointments')

# ä»˜æ¬¾?¹å?ç®¡ç?è¦–å?
@login_required
def payment_methods_management(request):
    """ä»˜æ¬¾?¹å?ç®¡ç?"""
    from core.models import PaymentMethod
    
    # ?²å??€?‰ä?æ¬¾æ–¹å¼?    payment_methods = PaymentMethod.objects.all().order_by('id')
    
    # ?µå»ºä»˜æ¬¾?¹å??—è¡¨??HTML ?§å®¹
    methods_html = ""
    for method in payment_methods:
        status_badge = "success" if method.is_active else "danger"
        status_text = "?Ÿç”¨" if method.is_active else "?œç”¨"
        
        # ?¹æ?æ¬Šé?æ±ºå??¯å¦é¡¯ç¤º?ªé™¤?‰é?ï¼ˆåª?‰è?ç´šç®¡?†å“¡?¯ä»¥?ªé™¤ï¼?        delete_button = f'<a href="/admin/payment-methods/delete/{method.id}/" class="btn btn-sm btn-outline-danger" onclick="return confirm(\'ç¢ºå?è¦åˆª?¤ä?æ¬¾æ–¹å¼ã€Œ{method.name}?å?ï¼Ÿ\')"><i class="fas fa-trash"></i> ?ªé™¤</a>' if request.user.is_superuser else ''
        
        methods_html += f"""
        <tr>
            <td>{method.id}</td>
            <td>{method.name}</td>
            <td>{method.payment_type}</td>
            <td><span class="badge bg-{status_badge}">{status_text}</span></td>
            <td>
                <a href="/admin/payment-methods/edit/{method.id}/" class="btn btn-sm btn-outline-primary">
                    <i class="fas fa-edit"></i> ç·¨è¼¯
                </a>
                {delete_button}
            </td>
        </tr>
        """
    
    # ?µå»º?é¢?§å®¹
    content = f"""
    <div class="row">
        <div class="col-12">
            <div class="card">
                <div class="card-header d-flex justify-content-between align-items-center">
                    <h5 class="mb-0"><i class="fas fa-credit-card"></i> ä»˜æ¬¾?¹å?ç®¡ç?</h5>
                    <a href="/admin/payment-methods/add/" class="btn btn-primary">
                        <i class="fas fa-plus"></i> ?°å?ä»˜æ¬¾?¹å?
                    </a>
                </div>
                <div class="card-body">
                    <div class="table-responsive">
                        <table class="table table-striped">
                            <thead>
                                <tr>
                                    <th>ID</th>
                                    <th>ä»˜æ¬¾?¹å??ç¨±</th>
                                    <th>é¡å?ä»?¢¼</th>
                                    <th>?€??/th>
                                    <th>?ä?</th>
                                </tr>
                            </thead>
                            <tbody>
                                {methods_html}
                            </tbody>
                        </table>
                    </div>
                </div>
            </div>
        </div>
    </div>
    """
    
    context = {
        'content': content
    }
    
    return render(request, 'base.html', context)

# ä»˜æ¬¾?¹å??ªé™¤è¦–å?
@login_required
def delete_payment_method(request, payment_method_id):
    """?ªé™¤ä»˜æ¬¾?¹å? - ?ªæ?è¶…ç?ç®¡ç??¡å¯ä»¥åˆª??""
    # æª¢æŸ¥?¯å¦?ºè?ç´šç®¡?†å“¡
    if not request.user.is_superuser:
        messages.error(request, '?ªæ?è¶…ç?ç®¡ç??¡æ??½åˆª?¤ä?æ¬¾æ–¹å¼ï?')
        return redirect('payment_methods_management')
    
    try:
        from core.models import PaymentMethod
        payment_method = PaymentMethod.objects.get(id=payment_method_id)
        
        # æª¢æŸ¥?¯å¦?‰é?ç´„ä½¿?¨æ­¤ä»˜æ¬¾?¹å?
        from core.models import Appointment
        appointments_using = Appointment.objects.filter(payment_method=payment_method).count()
        
        if appointments_using > 0:
            messages.error(request, f'?¡æ??ªé™¤ä»˜æ¬¾?¹å??Œ{payment_method.name}?ï?? ç‚º??{appointments_using} ?‹é?ç´„æ­£?¨ä½¿?¨æ­¤ä»˜æ¬¾?¹å?ï¼?)
            return redirect('payment_methods_management')
        
        payment_method_name = payment_method.name
        payment_method.delete()
        messages.success(request, f'ä»˜æ¬¾?¹å??Œ{payment_method_name}?å·²?å??ªé™¤ï¼?)
        
    except PaymentMethod.DoesNotExist:
        messages.error(request, 'ä»˜æ¬¾?¹å?ä¸å??¨ï?')
    
    return redirect('payment_methods_management')

# ä»˜æ¬¾?¹å??°å?è¦–å?
@login_required
def add_payment_method(request):
    """?°å?ä»˜æ¬¾?¹å? - ?€?‰ç®¡?†è€…éƒ½?¯ä»¥?°å?"""
    
    if request.method == 'POST':
        from core.models import PaymentMethod
        from core.forms import PaymentMethodForm
        
        form = PaymentMethodForm(request.POST)
        if form.is_valid():
            form.save()
            messages.success(request, 'ä»˜æ¬¾?¹å??°å??å?ï¼?)
            return redirect('payment_methods_management')
    else:
        from core.forms import PaymentMethodForm
        form = PaymentMethodForm()
    
    context = {
        'page_title': '?°å?ä»˜æ¬¾?¹å?',
        'form_title': 'ä»˜æ¬¾?¹å?è³‡è?',
        'form': form,
        'submit_text': '?°å?ä»˜æ¬¾?¹å?',
        'cancel_url': '/admin/payment-methods/'
    }
    
    return render(request, 'core/add_form.html', context)

# ä»˜æ¬¾?¹å?ç·¨è¼¯è¦–å?
@login_required
def edit_payment_method(request, payment_method_id):
    """ç·¨è¼¯ä»˜æ¬¾?¹å? - ?€?‰ç®¡?†è€…éƒ½?¯ä»¥ç·¨è¼¯"""
    
    try:
        from core.models import PaymentMethod
        payment_method = PaymentMethod.objects.get(id=payment_method_id)
    except PaymentMethod.DoesNotExist:
        messages.error(request, 'ä»˜æ¬¾?¹å?ä¸å??¨ï?')
        return redirect('payment_methods_management')
    
    if request.method == 'POST':
        from core.forms import PaymentMethodForm
        
        form = PaymentMethodForm(request.POST, instance=payment_method)
        if form.is_valid():
            form.save()
            messages.success(request, 'ä»˜æ¬¾?¹å??´æ–°?å?ï¼?)
            return redirect('payment_methods_management')
    else:
        from core.forms import PaymentMethodForm
        form = PaymentMethodForm(instance=payment_method)
    
    context = {
        'page_title': 'ç·¨è¼¯ä»˜æ¬¾?¹å?',
        'form_title': 'ä»˜æ¬¾?¹å?è³‡è?',
        'form': form,
        'submit_text': '?´æ–°ä»˜æ¬¾?¹å?',
        'cancel_url': '/admin/payment-methods/'
    }
    
    return render(request, 'core/add_form.html', context)

# ?ƒå“¡é»æ•¸ç®¡ç?è¦–å?
@login_required
def member_points_management(request):
    """?ƒå“¡é»æ•¸ç®¡ç?"""
    # ?²å??€?‰å®¢??    customers = Customer.objects.all().order_by('-id')[:50]
    
    # ?µå»ºå®¢æˆ¶?—è¡¨??HTML ?§å®¹
    customers_html = ""
    for customer in customers:
        # ?²å??€è¿‘ç?é»æ•¸è¨˜é?
        recent_records = TopUpRecord.objects.filter(customer=customer).order_by('-created_at')[:5]
        records_html = ""
        for record in recent_records:
            amount_text = f"+{record.amount}" if record.amount > 0 else str(record.amount)
            records_html += f"""
            <tr>
                <td>{record.created_at.strftime('%Y-%m-%d %H:%M')}</td>
                <td>{amount_text}</td>
                <td>{record.notes or 'ç³»çµ±?ä?'}</td>
            </tr>
            """
        
        customers_html += f"""
        <tr>
            <td>{customer.id}</td>
            <td>{customer.name}</td>
            <td>{customer.phone or 'N/A'}</td>
            <td>{customer.email or 'N/A'}</td>
            <td><span class="badge bg-primary">{customer.balance} é»?/span></td>
            <td>
                <button class="btn btn-sm btn-success" onclick="addPoints({customer.id}, '{customer.name}')">
                    <i class="fas fa-plus"></i> ?¥é?
                </button>
                <button class="btn btn-sm btn-info" onclick="viewHistory({customer.id}, '{customer.name}')">
                    <i class="fas fa-history"></i> è¨˜é?
                </button>
            </td>
        </tr>
        """
    
    # ?µå»º?é¢?§å®¹
    content = f"""
    <div class="row">
        <div class="col-12">
            <div class="card">
                <div class="card-header d-flex justify-content-between align-items-center">
                    <h5 class="mb-0"><i class="fas fa-coins"></i> ?ƒå“¡é»æ•¸ç®¡ç?</h5>
                    <button class="btn btn-primary" onclick="addPoints(0, '?°å®¢??)">
                        <i class="fas fa-plus"></i> ?°å?å®¢æˆ¶é»æ•¸
                    </button>
                </div>
                <div class="card-body">
                    <div class="table-responsive">
                        <table class="table table-striped">
                            <thead>
                                <tr>
                                    <th>ID</th>
                                    <th>å§“å?</th>
                                    <th>?»è©±</th>
                                    <th>Email</th>
                                    <th>é¤˜é?</th>
                                    <th>?ä?</th>
                                </tr>
                            </thead>
                            <tbody>
                                {customers_html}
                            </tbody>
                        </table>
                    </div>
                </div>
            </div>
        </div>
    </div>
    
    <!-- ?¥é?æ¨¡æ?æ¡?-->
    <div class="modal fade" id="addPointsModal" tabindex="-1">
        <div class="modal-dialog">
            <div class="modal-content">
                <div class="modal-header">
                    <h5 class="modal-title">?ºå®¢?¶å…¥??/h5>
                    <button type="button" class="btn-close" data-bs-dismiss="modal"></button>
                </div>
                <div class="modal-body">
                    <form id="addPointsForm">
                        <div class="mb-3">
                            <label class="form-label">å®¢æˆ¶</label>
                            <input type="text" class="form-control" id="customerName" readonly>
                            <input type="hidden" id="customerId">
                        </div>
                        <div class="mb-3">
                            <label class="form-label">?¥é??‘é?</label>
                            <input type="number" class="form-control" id="amount" min="1" required>
                        </div>
                        <div class="mb-3">
                            <label class="form-label">?²å?é»æ•¸</label>
                            <input type="number" class="form-control" id="points" min="1" required>
                        </div>
                        <div class="mb-3">
                            <label class="form-label">ä»˜æ¬¾?¹å?</label>
                            <select class="form-control" id="paymentMethod" required>
                                <option value="cash">?¾é?</option>
                                <option value="line_pay">LINE Pay</option>
                                <option value="credit_card">ä¿¡ç”¨??/option>
                            </select>
                        </div>
                        <div class="mb-3">
                            <label class="form-label">?™è¨»</label>
                            <textarea class="form-control" id="notes" rows="3"></textarea>
                        </div>
                    </form>
                </div>
                <div class="modal-footer">
                    <button type="button" class="btn btn-secondary" data-bs-dismiss="modal">?–æ?</button>
                    <button type="button" class="btn btn-primary" onclick="submitAddPoints()">ç¢ºè??¥é?</button>
                </div>
            </div>
        </div>
    </div>
    
    <!-- è¨˜é??¥ç?æ¨¡æ?æ¡?-->
    <div class="modal fade" id="historyModal" tabindex="-1">
        <div class="modal-dialog modal-lg">
            <div class="modal-content">
                <div class="modal-header">
                    <h5 class="modal-title">é»æ•¸ä½¿ç”¨è¨˜é?</h5>
                    <button type="button" class="btn-close" data-bs-dismiss="modal"></button>
                </div>
                <div class="modal-body">
                    <div id="historyContent">
                        <!-- è¨˜é??§å®¹å°‡åœ¨?™è£¡?•æ?è¼‰å…¥ -->
                    </div>
                </div>
            </div>
        </div>
    </div>
    
    <script>
    function addPoints(customerId, customerName) {{
        document.getElementById('customerId').value = customerId;
        document.getElementById('customerName').value = customerName;
        new bootstrap.Modal(document.getElementById('addPointsModal')).show();
    }}
    
    function viewHistory(customerId, customerName) {{
        // è¼‰å…¥å®¢æˆ¶?„é??¸è???        fetch(`/api/customer/${{customerId}}/points-history/`)
            .then(response => response.json())
            .then(data => {{
                if (data.success) {{
                    let historyHtml = `
                        <h6>${{customerName}} ?„é??¸è???/h6>
                        <div class="table-responsive">
                            <table class="table table-sm">
                                <thead>
                                    <tr>
                                        <th>?‚é?</th>
                                        <th>?‘é?</th>
                                        <th>é»æ•¸</th>
                                        <th>?™è¨»</th>
                                    </tr>
                                </thead>
                                <tbody>
                    `;
                    data.records.forEach(record => {{
                        const amountText = record.amount > 0 ? `+${{record.amount}}` : record.amount;
                        const pointsText = record.points_received > 0 ? `+${{record.points_received}}` : record.points_received;
                        historyHtml += `
                            <tr>
                                <td>${{record.created_at}}</td>
                                <td>${{amountText}}</td>
                                <td>${{pointsText}}</td>
                                <td>${{record.notes || 'ç³»çµ±?ä?'}}</td>
                            </tr>
                        `;
                    }});
                    historyHtml += `
                                </tbody>
                            </table>
                        </div>
                    `;
                    document.getElementById('historyContent').innerHTML = historyHtml;
                    new bootstrap.Modal(document.getElementById('historyModal')).show();
                }} else {{
                    alert('è¼‰å…¥è¨˜é?å¤±æ?: ' + data.error);
                }}
            }})
            .catch(error => {{
                console.error('Error:', error);
                alert('è¼‰å…¥è¨˜é?å¤±æ?');
            }});
    }}
    
    function submitAddPoints() {{
        const customerId = document.getElementById('customerId').value;
        const amount = document.getElementById('amount').value;
        const points = document.getElementById('points').value;
        const paymentMethod = document.getElementById('paymentMethod').value;
        const notes = document.getElementById('notes').value;
        
        if (!amount || !points) {{
            alert('è«‹å¡«å¯«æ??‰å?è¦æ?ä½?);
            return;
        }}
        
        fetch('/api/customer/add-points/', {{
            method: 'POST',
            headers: {{
                'Content-Type': 'application/json',
                'X-CSRFToken': document.querySelector('[name=csrfmiddlewaretoken]').value
            }},
            body: JSON.stringify({{
                customer_id: customerId,
                amount: amount,
                points: points,
                payment_method: paymentMethod,
                notes: notes
            }})
        }})
        .then(response => response.json())
        .then(data => {{
            if (data.success) {{
                alert('?¥é??å?ï¼?);
                location.reload();
            }} else {{
                alert('?¥é?å¤±æ?: ' + data.error);
            }}
        }})
        .catch(error => {{
            console.error('Error:', error);
            alert('?¥é?å¤±æ?');
        }});
    }}
    </script>
    """
    
    context = {
        'content': content
    }
    
    return render(request, 'base.html', context)

# API è¦–å?
@csrf_exempt
def get_service_points(request, service_id):
    """?²å??å??€?€é»æ•¸ API"""
    try:
        from django.db import connection
        cursor = connection.cursor()
        cursor.execute("SELECT points_required FROM core_service WHERE id = %s", [service_id])
        result = cursor.fetchone()
        
        if result:
            return JsonResponse({
                'success': True,
                'points_required': result[0]
            })
        else:
            return JsonResponse({
                'success': False,
                'error': '?å?ä¸å???
            }, status=404)
    except Exception as e:
        return JsonResponse({
            'success': False,
            'error': str(e)
        }, status=500)

@csrf_exempt
def add_customer_points(request):
    """?ºå®¢?¶å…¥??API"""
    if request.method != 'POST':
        return JsonResponse({'error': '?ªæ¥??POST è«‹æ?'}, status=405)
    
    try:
        import json
        data = json.loads(request.body)
        
        # ?²å??ƒæ•¸
        customer_id = data.get('customer_id')
        amount = float(data.get('amount', 0))
        points = int(data.get('points', 0))
        payment_method = data.get('payment_method', 'cash')
        notes = data.get('notes', '')
        
        if not customer_id or amount <= 0 or points <= 0:
            return JsonResponse({'error': '?ƒæ•¸?¯èª¤'}, status=400)
        
        # ?¥æ‰¾å®¢æˆ¶
        try:
            customer = Customer.objects.get(id=customer_id)
        except Customer.DoesNotExist:
            return JsonResponse({'error': 'å®¢æˆ¶ä¸å???}, status=404)
        
        # ?µå»º?¥é?è¨˜é?
        from core.models import TopUpRecord
        record = TopUpRecord.objects.create(
            customer=customer,
            amount=amount,
            points_received=points,
            payment_method=payment_method,
            status='completed',
            notes=notes
        )
        
        # å¢å?å®¢æˆ¶é¤˜é?
        customer.balance += points
        customer.save()
        
        return JsonResponse({
            'success': True,
            'message': '?¥é??å?',
            'customer_balance': float(customer.balance)
        })
        
    except json.JSONDecodeError:
        return JsonResponse({'error': '?¡æ???JSON ?¼å?'}, status=400)
    except Exception as e:
        return JsonResponse({'error': f'?¥é?å¤±æ?ï¼š{str(e)}'}, status=500)

@csrf_exempt
def get_customer_points_history(request, customer_id):
    """?²å?å®¢æˆ¶é»æ•¸è¨˜é? API"""
    try:
        customer = Customer.objects.get(id=customer_id)
        records = TopUpRecord.objects.filter(customer=customer).order_by('-created_at')[:20]
        
        records_data = []
        for record in records:
            records_data.append({
                'created_at': record.created_at.strftime('%Y-%m-%d %H:%M:%S'),
                'amount': float(record.amount),
                'points_received': record.points_received,
                'notes': record.notes or 'ç³»çµ±?ä?'
            })
        
        return JsonResponse({
            'success': True,
            'records': records_data
        })
        
    except Customer.DoesNotExist:
        return JsonResponse({'error': 'å®¢æˆ¶ä¸å???}, status=404)
    except Exception as e:
        return JsonResponse({'error': f'?²å?è¨˜é?å¤±æ?ï¼š{str(e)}'}, status=500)

@csrf_exempt
def update_customer_profile(request):
    """?´æ–°å®¢æˆ¶è³‡æ? API"""
    if request.method != 'POST':
        return JsonResponse({'error': '?ªæ¥??POST è«‹æ?'}, status=405)
    
    try:
        import json
        data = json.loads(request.body)
        
        # ?²å??ƒæ•¸
        line_user_id = data.get('line_user_id')
        name = data.get('name', '').strip()
        phone = data.get('phone', '').strip()
        email = data.get('email', '').strip()
        
        if not line_user_id:
            return JsonResponse({'error': 'ç¼ºå? line_user_id ?ƒæ•¸'}, status=400)
        
        # ?¥æ‰¾ LINE ?¨æˆ¶
        from line.models import LineUser
        try:
            line_user = LineUser.objects.get(line_user_id=line_user_id)
        except LineUser.DoesNotExist:
            return JsonResponse({'error': 'LINE ?¨æˆ¶ä¸å???}, status=404)
        
        # ?´æ–°å®¢æˆ¶è³‡æ?
        if line_user.customer:
            customer = line_user.customer
            if name:
                customer.name = name
            if phone:
                customer.phone = phone
            if email:
                customer.email = email
            customer.save()
            
            return JsonResponse({
                'success': True,
                'message': 'å®¢æˆ¶è³‡æ??´æ–°?å?',
                'customer': {
                    'id': customer.id,
                    'name': customer.name,
                    'phone': customer.phone,
                    'email': customer.email,
                    'balance': float(customer.balance)
                }
            })
        else:
            return JsonResponse({'error': 'å®¢æˆ¶è¨˜é?ä¸å???}, status=404)
            
    except json.JSONDecodeError:
        return JsonResponse({'error': '?¡æ???JSON ?¼å?'}, status=400)
    except Exception as e:
        return JsonResponse({'error': f'?´æ–°å¤±æ?ï¼š{str(e)}'}, status=500)

import secrets
import string

def forgot_password(request):
    """å¿˜è?å¯†ç¢¼?é¢"""
    if request.method == 'POST':
        company_code = request.POST.get('company_code')
        contact_email = request.POST.get('contact_email')
        
        try:
            # ?¥æ‰¾?¬å¸
            company = Company.objects.get(code=company_code, contact_email=contact_email)
            admin_user = company.get_admin_user()
            
            if admin_user:
                # ?Ÿæ??°å?ç¢?                new_password = ''.join(secrets.choice(string.ascii_letters + string.digits) for _ in range(8))
                
                # ?ç½®å¯†ç¢¼
                if company.reset_admin_password(new_password):
                    messages.success(request, f'å¯†ç¢¼?ç½®?å?ï¼æ–°å¯†ç¢¼?? {new_password}')
                    return redirect('admin:login')
                else:
                    messages.error(request, 'å¯†ç¢¼?ç½®å¤±æ?ï¼Œè??¯ç¹«ç®¡ç???)
            else:
                messages.error(request, '?¾ä??°å??‰ç?ç®¡ç??¡å¸³??)
                
        except Company.DoesNotExist:
            messages.error(request, '?¬å¸ä»?¢¼?–è¯çµ¡ä¿¡ç®±ä?æ­?¢º')
    
    return render(request, 'core/forgot_password.html')

@csrf_exempt
@require_http_methods(["POST"])
def reset_password_api(request):
    """API ?ç½®å¯†ç¢¼"""
    try:
        data = request.POST
        company_code = data.get('company_code')
        contact_email = data.get('contact_email')
        
        # ?¥æ‰¾?¬å¸
        company = Company.objects.get(code=company_code, contact_email=contact_email)
        admin_user = company.get_admin_user()
        
        if admin_user:
            # ?Ÿæ??°å?ç¢?            new_password = ''.join(secrets.choice(string.ascii_letters + string.digits) for _ in range(8))
            
            # ?ç½®å¯†ç¢¼
            if company.reset_admin_password(new_password):
                return JsonResponse({
                    'success': True,
                    'new_password': new_password,
                    'message': 'å¯†ç¢¼?ç½®?å?'
                })
            else:
                return JsonResponse({
                    'success': False,
                    'message': 'å¯†ç¢¼?ç½®å¤±æ?'
                })
        else:
            return JsonResponse({
                'success': False,
                'message': '?¾ä??°å??‰ç?ç®¡ç??¡å¸³??
            })
            
    except Company.DoesNotExist:
        return JsonResponse({
            'success': False,
            'message': '?¬å¸ä»?¢¼?–è¯çµ¡ä¿¡ç®±ä?æ­?¢º'
        })
    except Exception as e:
        return JsonResponse({
            'success': False,
            'message': f'?¼ç??¯èª¤: {str(e)}'
        })

def company_login(request, company_code):
    """æ¥­è€…ç™»?¥é???""
    company = get_object_or_404(Company, code=company_code)
    
    if request.method == 'POST':
        username = request.POST.get('username')
        password = request.POST.get('password')
        
        # é©—è??¨æˆ¶?æ˜¯?¦ç‚º?¬å¸ä»?¢¼
        if username != company_code:
            messages.error(request, '?¨æˆ¶?å??ˆæ˜¯?¬å¸ä»?¢¼')
            return render(request, 'core/company_login.html', {'company': company})
        
        # é©—è??¨æˆ¶
        user = authenticate(request, username=username, password=password)
        if user is not None:
            login(request, user)
            messages.success(request, f'æ­¡è??ä?ï¼Œ{company.name}ï¼?)
            return redirect('company_dashboard', company_code=company_code)  # ?å??‘åˆ°?¬å¸?€è¡¨æ¿
        else:
            messages.error(request, '?¨æˆ¶?æ?å¯†ç¢¼?¯èª¤')
    
    return render(request, 'core/company_login.html', {'company': company})

def company_logout(request):
    """æ¥­è€…ç™»??""
    logout(request)
    messages.success(request, '?¨å·²?å??»å‡º')
    return redirect('company_login', company_code='spa')  # ?å??‘åˆ°?è¨­?¬å¸?»å…¥??
@login_required
def company_dashboard(request, company_code):
    """æ¥­è€…å?è¡¨æ¿"""
    company = get_object_or_404(Company, code=company_code)
    
    # æª¢æŸ¥?¨æˆ¶?¯å¦?‰æ??è¨ª?æ­¤?¬å¸
    if request.user.username != company_code:
        messages.error(request, '?¨æ??‰æ??è¨ª?æ­¤?¬å¸')
        return redirect('company_login', company_code=company_code)
    
    # ?å??‘åˆ°ç®¡ç??€è¡¨æ¿
    return redirect('admin_dashboard')

@login_required
def permission_management(request):
    """æ¬Šé?ç®¡ç? - è¨­å??¡å·¥?¯ä»¥ä½¿ç”¨?ªä??Ÿèƒ½"""
    from django.contrib.auth.models import Permission
    
    # ?²å??¶å??¨æˆ¶?„å“¡å·¥è???    try:
        current_staff = Staff.objects.get(user=request.user)
    except Staff.DoesNotExist:
        messages.error(request, '?¨ä??¯å“¡å·¥ï??¡æ?è¨ªå?æ­¤é???)
        return redirect('admin_dashboard')
    
    # æª¢æŸ¥æ¬Šé?ï¼šåª?‰è?ç´šç®¡?†å“¡?Œå…¬?¸æ?é«˜ç®¡?†å“¡?¯ä»¥è¨ªå?
    if not (current_staff.is_super_admin() or current_staff.is_company_admin()):
        messages.error(request, '?¨æ??‰æ??è¨ª?æ­¤?é¢')
        return redirect('admin_dashboard')
    
    # ?²å??€?‰å“¡å·?    if current_staff.is_super_admin():
        # è¶…ç?ç®¡ç??¡å¯ä»¥æŸ¥?‹æ??‰å“¡å·?        staffs = Staff.objects.select_related('user', 'branch').all()
    else:
        # ?¬å¸?€é«˜ç®¡?†å“¡?ªèƒ½?¥ç??ªå·±?¬å¸?„å“¡å·?        staffs = Staff.objects.select_related('user', 'branch').filter(branch__company=current_staff.branch.company)
    
    # ?²å??¯ä»¥è¨­å??„å??½å?è¡?    permission_features = [
        {'codename': 'admin_dashboard', 'name': 'é¦–é?'},
        {'codename': 'admin_appointments', 'name': '?ç?ç®¡ç?'},
        {'codename': 'admin_customers', 'name': '?ƒå“¡ç®¡ç?'},
        {'codename': 'admin_inventory', 'name': 'åº«å?ç®¡ç?'},
        {'codename': 'admin_services', 'name': '?å?ç®¡ç?'},
        {'codename': 'admin_rooms', 'name': '?¿é?ç®¡ç?'},
        {'codename': 'payment_methods_management', 'name': 'ä»˜æ¬¾?¹å?ç®¡ç?'},
        {'codename': 'member_points_management', 'name': '?ƒå“¡é»æ•¸ç®¡ç?'},
    ]
    
    # ?µå»º?¡å·¥?—è¡¨??HTML ?§å®¹
    staffs_html = ""
    for staff in staffs:
        # ?²å??¡å·¥?„è???        role_badge = ""
        if staff.is_super_admin():
            role_badge = '<span class="badge bg-danger">è¶…ç?ç®¡ç???/span>'
        elif staff.is_company_admin():
            role_badge = '<span class="badge bg-primary">?¬å¸?€é«˜ç®¡?†å“¡</span>'
        elif staff.is_branch_admin():
            role_badge = '<span class="badge bg-info">?†å?ç®¡ç???/span>'
        else:
            role_badge = '<span class="badge bg-secondary">ä¸€?¬å“¡å·?/span>'
        
        staffs_html += f"""
        <tr>
            <td>{staff.user.username}</td>
            <td>{staff.user.first_name}{staff.user.last_name}</td>
            <td>{staff.branch.name if staff.branch else '?ªè¨­å®?}</td>
            <td>{role_badge}</td>
            <td>
                <a href="/admin/permissions/edit/{staff.id}/" class="btn btn-sm btn-outline-primary">
                    <i class="fas fa-edit"></i> è¨­å?æ¬Šé?
                </a>
            </td>
        </tr>
        """
    
    # ?µå»º?é¢?§å®¹
    content = f"""
    <div class="row">
        <div class="col-12">
            <div class="card">
                <div class="card-header d-flex justify-content-between align-items-center">
                    <h5 class="mb-0"><i class="fas fa-user-shield"></i> æ¬Šé?ç®¡ç?</h5>
                </div>
                <div class="card-body">
                    <div class="table-responsive">
                        <table class="table table-striped">
                            <thead>
                                <tr>
                                    <th>?¨æˆ¶??/th>
                                    <th>å§“å?</th>
                                    <th>?†å?</th>
                                    <th>è§’è‰²</th>
                                    <th>?ä?</th>
                                </tr>
                            </thead>
                            <tbody>
                                {staffs_html}
                            </tbody>
                        </table>
                    </div>
                </div>
            </div>
        </div>
    </div>
    """
    
    context = {
        'content': content
    }
    
    return render(request, 'base.html', context)@ l o g i n _ r e q u i r e d 
 

@login_required
def edit_permission(request, staff_id):
    " \\ç·¨è¼¯?¡å·¥æ¬Šé?\\\
