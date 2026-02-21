from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from django.contrib.auth.models import User
from django.contrib.auth import authenticate, login, logout
from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_http_methods
from django.contrib.auth.decorators import login_required
from .models import Company
# ?蝞賃秧????秋□??鞈?
from django.shortcuts import render, redirect
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from .models import Company, Branch, Staff, Customer, Service, Room, InventoryItem, Appointment, TopUpRecord
from .forms import CustomerForm, ServiceForm, RoomForm, InventoryItemForm, AppointmentForm

@login_required
def admin_dashboard(request):
    """??????萄豰?- ?鈭??潘撩?"""
    # ?????????????    appointments = Appointment.objects.select_related('customer', 'service', 'staff', 'branch').order_by('start_at')
    
    # ??????謍??謜冪 JSON ?瞉???謑?????    appointments_data = []
    for appointment in appointments:
        # ?撖?????澈?堊契???        status_colors = {
            'confirmed': '#28a745',  # ?秋滿??
            'pending': '#ffc107',    # ?綽??
            'canceled': '#dc3545',   # ???
            'no_show': '#dc3545',   # ???
            'done': '#17a2b8',      # ??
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
            'backgroundColor': color,  # ??魂??遴??
            'borderColor': color,      # ????遴??
            'textColor': '#ffffff',    # ????遴??
        })
    
    import json
    appointments_json = json.dumps(appointments_data, ensure_ascii=False)
    
    # ???鈭? HTML ??寞?
    content = f"""
    <div class="container-fluid">
        <h1 class="mb-4"><i class="fas fa-calendar-alt"></i> ????鈭?</h1>
        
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
    // ?豲??謘踐???    document.addEventListener('DOMContentLoaded', function() {{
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
            eventDisplay: 'block',  // ????輯???
            eventClick: function(info) {{
                // ?綜等??哨?颲?蹇革?改??餅?蹓遴?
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
        'page_title': '????鈭?',
        'content': content,
    }
    return render(request, 'base.html', context)

@login_required  
def admin_appointments(request):
    """??????"""
    appointments = Appointment.objects.select_related('customer', 'service', 'staff').order_by('-start_at')[:20]
    
    # ??????謅??HTML ??寞?
    appointments_html = ""
    for appointment in appointments:
        # ?撖?????澈?堊城?祈蹎???        status_color = 'success' if appointment.status == 'confirmed' else 'warning' if appointment.status == 'pending' else 'danger' if appointment.status in ['canceled', 'no_show'] else 'info'
        
        # ?撖?????????秋??輯????畸????
        delete_button = f'<a href="/admin/appointments/delete/{appointment.id}/" class="btn btn-sm btn-outline-danger" onclick="return confirm(\'?????秋撒???氐謕???????')"><i class="fas fa-trash"></i> ??畸?</a>' if request.user.is_superuser else ''
        
        appointments_html += f"""
        <tr>
            <td>{appointment.id}</td>
            <td>{appointment.customer.name if appointment.customer else 'N/A'}</td>
            <td>{appointment.service.name if appointment.service else 'N/A'}</td>
            <td>{appointment.start_at.strftime('%Y-%m-%d %H:%M') if appointment.start_at else 'N/A'}</td>
            <td><span class="badge bg-{status_color}">{appointment.status}</span></td>
            <td>
                <a href="/admin/appointments/edit/{appointment.id}/" class="btn btn-sm btn-outline-primary">
                    <i class="fas fa-edit"></i> ?箏??
                </a>
                {delete_button}
            </td>
        </tr>
        """
    
    content = f"""
    <div class="container-fluid">
        <h1 class="mb-4"><i class="fas fa-calendar"></i> ??????</h1>
        
        <div class="row mb-3">
            <div class="col-12">
                <button class="btn btn-primary" onclick="addAppointment()">
                    <i class="fas fa-plus"></i> ??????
                </button>
            </div>
        </div>
        
        <div class="row">
            <div class="col-12">
                <div class="card">
                    <div class="card-header">
                        <h5><i class="fas fa-list"></i> ????謅?/h5>
                    </div>
                    <div class="card-body">
                        <div class="table-responsive">
                            <table class="table table-hover">
                                <thead>
                                    <tr>
                                        <th>ID</th>
                                        <th>?堆撓??/th>
                                        <th>???</th>
                                        <th>?蹇?</th>
                                        <th>????/th>
                                        <th>???</th>
                                    </tr>
                                </thead>
                                <tbody>
                                    {appointments_html if appointments_html else '<tr><td colspan="6" class="text-center">???????殉死?</td></tr>'}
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
        'page_title': '??????',
        'content': content,
    }
    return render(request, 'base.html', context)

@login_required
def admin_customers(request):
    """?堆撓????"""
    customers = Customer.objects.order_by('-id')[:20]
    
    # ???堆撓??謅??HTML ??寞?
    customers_html = ""
    for customer in customers:
        customers_html += f"""
        <tr>
            <td>{customer.id}</td>
            <td>{customer.name}</td>
            <td>{customer.phone}</td>
            <td>{customer.email if customer.email else 'N/A'}</td>
            <td><span class="badge bg-info">{customer.balance} ??/span></td>
            <td>
                <a href="/admin/customers/edit/{customer.id}/" class="btn btn-sm btn-outline-primary">
                    <i class="fas fa-edit"></i> ?箏??
                </a>
                <a href="/admin/customers/delete/{customer.id}/" class="btn btn-sm btn-outline-danger" onclick="return confirm('?????秋撒???氐謕??????)">
                    <i class="fas fa-trash"></i> ??畸?
                </a>
            </td>
        </tr>
        """
    
    content = f"""
    <div class="container-fluid">
        <h1 class="mb-4"><i class="fas fa-users"></i> ?堆撓????</h1>
        
        <div class="row mb-3">
            <div class="col-12">
                <button class="btn btn-primary" onclick="addCustomer()">
                    <i class="fas fa-plus"></i> ????堆撓??
                </button>
            </div>
        </div>
        
        <div class="row">
            <div class="col-12">
                <div class="card">
                    <div class="card-header">
                        <h5><i class="fas fa-list"></i> ?堆撓??謅?/h5>
                    </div>
                    <div class="card-body">
                        <div class="table-responsive">
                            <table class="table table-hover">
                                <thead>
                                    <tr>
                                        <th>ID</th>
                                        <th>?軋?</th>
                                        <th>?擗?</th>
                                        <th>?賤???/th>
                                        <th>?死?</th>
                                        <th>???</th>
                                    </tr>
                                </thead>
                                <tbody>
                                    {customers_html if customers_html else '<tr><td colspan="6" class="text-center">????堆撓?謢?</td></tr>'}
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
        'page_title': '?堆撓????',
        'content': content,
    }
    return render(request, 'base.html', context)

@login_required
def admin_inventory(request):
    """?冽????"""
    inventory_items = InventoryItem.objects.select_related('company').order_by('name')[:20]
    
    # ???冽??謅??HTML ??寞?
    inventory_html = ""
    for item in inventory_items:
        inventory_html += f"""
        <tr>
            <td>{item.id}</td>
            <td>{item.name}</td>
            <td>{item.sku}</td>
            <td>{item.unit}</td>
            <td><span class="badge bg-{'success' if item.is_active else 'secondary'}">{'?賹?' if item.is_active else '?謚秋?'}</span></td>
        </tr>
        """
    
    content = f"""
    <div class="container-fluid">
        <h1 class="mb-4"><i class="fas fa-boxes"></i> ?冽????</h1>
        
        <div class="row mb-3">
            <div class="col-12">
                <button class="btn btn-primary" onclick="addInventory()">
                    <i class="fas fa-plus"></i> ????冽???梱?
                </button>
            </div>
        </div>
        
        <div class="row">
            <div class="col-12">
                <div class="card">
                    <div class="card-header">
                        <h5><i class="fas fa-list"></i> ?冽???梱??謅?/h5>
                    </div>
                    <div class="card-body">
                        <div class="table-responsive">
                            <table class="table table-hover">
                                <thead>
                                    <tr>
                                        <th>ID</th>
                                        <th>??????</th>
                                        <th>????箏?</th>
                                        <th>?獢?</th>
                                        <th>????/th>
                                    </tr>
                                </thead>
                                <tbody>
                                    {inventory_html if inventory_html else '<tr><td colspan="5" class="text-center">????冽???梱?</td></tr>'}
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
        'page_title': '?冽????',
        'content': content,
    }
    return render(request, 'base.html', context)

@login_required
def admin_services(request):
    """??????"""
    services = Service.objects.select_related('company').order_by('name')[:20]
    
    # ??????謅??HTML ??寞?
    services_html = ""
    for service in services:
        services_html += f"""
        <tr>
            <td>{service.id}</td>
            <td>{service.name}</td>
            <td>${service.price}</td>
            <td>{service.duration_min} ???</td>
            <td><span class="badge bg-{'success' if service.is_active else 'secondary'}">{'?賹?' if service.is_active else '?謚秋?'}</span></td>
        </tr>
        """
    
    content = f"""
    <div class="container-fluid">
        <h1 class="mb-4"><i class="fas fa-concierge-bell"></i> ??????</h1>
        
        <div class="row mb-3">
            <div class="col-12">
                <button class="btn btn-primary" onclick="addService()">
                    <i class="fas fa-plus"></i> ??????
                </button>
            </div>
        </div>
        
        <div class="row">
            <div class="col-12">
                <div class="card">
                    <div class="card-header">
                        <h5><i class="fas fa-list"></i> ????謅?/h5>
                    </div>
                    <div class="card-body">
                        <div class="table-responsive">
                            <table class="table table-hover">
                                <thead>
                                    <tr>
                                        <th>ID</th>
                                        <th>??????</th>
                                        <th>?撖僱</th>
                                        <th>?蹇</th>
                                        <th>????/th>
                                    </tr>
                                </thead>
                                <tbody>
                                    {services_html if services_html else '<tr><td colspan="5" class="text-center">????????梱?</td></tr>'}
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
        'page_title': '??????',
        'content': content,
    }
    return render(request, 'base.html', context)

@login_required
def admin_rooms(request):
    """?頛????"""
    rooms = Room.objects.select_related('branch').order_by('name')[:20]
    
    # ???頛??謅??HTML ??寞?
    rooms_html = ""
    for room in rooms:
        rooms_html += f"""
        <tr>
            <td>{room.id}</td>
            <td>{room.name}</td>
            <td><span class="badge bg-{'info' if room.allow_double else 'primary'}">{'?謕??? if room.allow_double else '?獢???}</span></td>
            <td>{'2 ?? if room.allow_double else '1 ??}</td>
            <td><span class="badge bg-success">???</span></td>
        </tr>
        """
    
    content = f"""
    <div class="container-fluid">
        <h1 class="mb-4"><i class="fas fa-door-open"></i> ?頛????</h1>
        
        <div class="row mb-3">
            <div class="col-12">
                <button class="btn btn-primary" onclick="addRoom()">
                    <i class="fas fa-plus"></i> ????頛?
                </button>
            </div>
        </div>
        
        <div class="row">
            <div class="col-12">
                <div class="card">
                    <div class="card-header">
                        <h5><i class="fas fa-list"></i> ?頛??謅?/h5>
                    </div>
                    <div class="card-body">
                        <div class="table-responsive">
                            <table class="table table-hover">
                                <thead>
                                    <tr>
                                        <th>ID</th>
                                        <th>?頛????</th>
                                        <th>?遴竣?</th>
                                        <th>?啣砲?</th>
                                        <th>????/th>
                                    </tr>
                                </thead>
                                <tbody>
                                    {rooms_html if rooms_html else '<tr><td colspan="5" class="text-center">????頛??殉死?</td></tr>'}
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
        'page_title': '?頛????',
        'content': content,
    }
    return render(request, 'base.html', context)

@login_required
def member_dashboard(request):
    """??蛔???萄豰?""
    return render(request, 'base.html', {'page_title': '??蛔???'})

@login_required
def member_appointments(request):
    """??蛔???"""
    return render(request, 'base.html', {'page_title': '??????'})

@login_required
def member_profile(request):
    """??蛔??"""
    return render(request, 'base.html', {'page_title': '?????'})

@login_required
def member_points(request):
    """??蛔???"""
    return render(request, 'base.html', {'page_title': '??????'})

# ????賹??秋□?
@login_required
def add_customer(request):
    """????堆撓??""
    if request.method == 'POST':
        form = CustomerForm(request.POST)
        if form.is_valid():
            customer = form.save(commit=False)
            # ?桀??剜謢????
            customer.company = Company.objects.first()
            customer.save()
            messages.success(request, '?堆撓?????????)
            return redirect('admin_customers')
    else:
        form = CustomerForm()
    
    context = {
        'page_title': '????堆撓??,
        'form_title': '?堆撓????',
        'form': form,
        'submit_text': '????堆撓??,
        'cancel_url': '/admin-customers/'
    }
    
    return render(request, 'core/add_form.html', context)

@login_required
def add_service(request):
    """??????"""
    if request.method == 'POST':
        form = ServiceForm(request.POST)
        if form.is_valid():
            try:
                service = form.save(commit=False)
                # ?桀???????踝????閰????
                try:
                    staff = Staff.objects.get(user=request.user)
                    service.company = staff.branch.company
                    service.branch = staff.branch
                except Staff.DoesNotExist:
                    # ????????芣扔?殉死???????歹???                    service.company = Company.objects.first()
                    service.branch = Branch.objects.first()
                
                # ??頨怨?ID?????冽剁?????                service.id = None
                service.save()
                messages.success(request, '???????????)
                return redirect('admin_services')
            except Exception as e:
                messages.error(request, f'???????剜???爸str(e)}')
    else:
        form = ServiceForm()
    
    context = {
        'page_title': '??????',
        'form_title': '?????',
        'form': form,
        'submit_text': '??????',
        'cancel_url': '/admin-services/'
    }
    
    return render(request, 'core/add_form.html', context)

@login_required
def add_room(request):
    """????頛?"""
    if request.method == 'POST':
        form = RoomForm(request.POST)
        if form.is_valid():
            try:
                room = form.save(commit=False)
                # ?桀???????踝??????                try:
                    staff = Staff.objects.get(user=request.user)
                    room.branch = staff.branch
                except Staff.DoesNotExist:
                    # ????????芣扔?殉死?????賣斯??????                    room.branch = Branch.objects.first()
                
                # ??頨怨?ID?????冽剁?????                room.id = None
                room.save()
                messages.success(request, '?頛?????????)
                return redirect('admin_rooms')
            except Exception as e:
                messages.error(request, f'????頛??剜???爸str(e)}')
    else:
        form = RoomForm()
    
    context = {
        'page_title': '????頛?',
        'form_title': '?頛???',
        'form': form,
        'submit_text': '????頛?',
        'cancel_url': '/admin-rooms/'
    }
    
    return render(request, 'core/add_form.html', context)

@login_required
def add_inventory(request):
    """????冽???梱?"""
    if request.method == 'POST':
        form = InventoryItemForm(request.POST)
        if form.is_valid():
            item = form.save(commit=False)
            # ?桀???????踝????閰????
            try:
                staff = Staff.objects.get(user=request.user)
                item.company = staff.branch.company
                item.branch = staff.branch
            except Staff.DoesNotExist:
                # ????????芣扔?殉死???????歹???                item.company = Company.objects.first()
                item.branch = Branch.objects.first()
            item.save()
            messages.success(request, '?冽???梱?????????)
            return redirect('admin_inventory')
    else:
        form = InventoryItemForm()
    
    context = {
        'page_title': '????冽???梱?',
        'form_title': '?冽???梱???',
        'form': form,
        'submit_text': '????冽???梱?',
        'cancel_url': '/admin-inventory/'
    }
    
    return render(request, 'core/add_form.html', context)

@login_required
def add_appointment(request):
    """??????"""
    if request.method == 'POST':
        form = AppointmentForm(request.POST)
        if form.is_valid():
            appointment = form.save(commit=False)
            # ?桀???????踝??????            try:
                staff = Staff.objects.get(user=request.user)
                appointment.branch = staff.branch
            except Staff.DoesNotExist:
                # ????????芣扔?殉死?????賣斯??????                appointment.branch = Branch.objects.first()
            
            # ????殷???荒???蹇?????謚???????
            if not appointment.end_at and appointment.service:
                from datetime import timedelta
                appointment.end_at = appointment.start_at + timedelta(minutes=appointment.service.duration_min)
            
            # ????綜等???謒??湔
            if appointment.points_used > 0:
                # ?潘撓貔豯伍??秋???????????擗翰?????                if appointment.customer.balance < appointment.points_used:
                    shortage = appointment.points_used - appointment.customer.balance
                    messages.warning(request, f'???城?????閮????????{appointment.points_used} ?綜筑??獢???{appointment.customer.balance} ?綜筑?????{shortage} ?綜窖?蹇????????????????堆撓??謚??綜等???)
                
                # ?皝???謒豯伍????格０??鞈?
                appointment.customer.balance -= appointment.points_used
                appointment.customer.save()
            
            appointment.save()
            success_message = f'???????????
            if appointment.points_used > 0:
                if appointment.customer.balance < 0:
                    success_message += f' ???城?????鞈??選?蹌剝?蹎?appointment.customer.balance} ?綜筑???????堆撓??謚??綜等???
                else:
                    success_message += ' ?綜等?脫??恬???
            messages.success(request, success_message)
            return redirect('admin_appointments')
    else:
        form = AppointmentForm()
    
    context = {
        'page_title': '??????',
        'form_title': '?????',
        'form': form,
        'submit_text': '??????',
        'cancel_url': '/admin-appointments/'
    }
    
    return render(request, 'core/add_form.html', context)

# ?箏???綽?????鞈???@login_required
def edit_customer(request, customer_id):
    """?箏?拇嚗賂?"""
    try:
        customer = Customer.objects.get(id=customer_id)
    except Customer.DoesNotExist:
        messages.error(request, '?堆撓???????')
        return redirect('admin_customers')
    
    if request.method == 'POST':
        form = CustomerForm(request.POST, instance=customer)
        if form.is_valid():
            form.save()
            messages.success(request, '?堆撓??皝??????)
            return redirect('admin_customers')
    else:
        form = CustomerForm(instance=customer)
    
    context = {
        'page_title': '?箏?拇嚗賂?',
        'form_title': '?堆撓????',
        'form': form,
        'submit_text': '?皝??堆撓??,
        'cancel_url': '/admin-customers/'
    }
    
    return render(request, 'core/add_form.html', context)

@login_required
def delete_customer(request, customer_id):
    """??畸??堆撓??""
    try:
        customer = Customer.objects.get(id=customer_id)
        customer.delete()
        messages.success(request, '?堆撓???畸??????)
    except Customer.DoesNotExist:
        messages.error(request, '?堆撓???????')
    
    return redirect('admin_customers')

@login_required
def edit_service(request, service_id):
    """?箏????"""
    try:
        service = Service.objects.get(id=service_id)
    except Service.DoesNotExist:
        messages.error(request, '?????????')
        return redirect('admin_services')
    
    if request.method == 'POST':
        form = ServiceForm(request.POST, instance=service)
        if form.is_valid():
            form.save()
            messages.success(request, '????皝??????)
            return redirect('admin_services')
    else:
        form = ServiceForm(instance=service)
    
    context = {
        'page_title': '?箏????',
        'form_title': '?????',
        'form': form,
        'submit_text': '?皝????',
        'cancel_url': '/admin-services/'
    }
    
    return render(request, 'core/add_form.html', context)

@login_required
def delete_service(request, service_id):
    """??畸????"""
    try:
        service = Service.objects.get(id=service_id)
        service.delete()
        messages.success(request, '?????畸??????)
    except Service.DoesNotExist:
        messages.error(request, '?????????')
    
    return redirect('admin_services')

@login_required
def edit_room(request, room_id):
    """?箏??頛?"""
    try:
        room = Room.objects.get(id=room_id)
    except Room.DoesNotExist:
        messages.error(request, '?頛???????')
        return redirect('admin_rooms')
    
    if request.method == 'POST':
        form = RoomForm(request.POST, instance=room)
        if form.is_valid():
            form.save()
            messages.success(request, '?頛??皝??????)
            return redirect('admin_rooms')
    else:
        form = RoomForm(instance=room)
    
    context = {
        'page_title': '?箏??頛?',
        'form_title': '?頛???',
        'form': form,
        'submit_text': '?皝??頛?',
        'cancel_url': '/admin-rooms/'
    }
    
    return render(request, 'core/add_form.html', context)

@login_required
def delete_room(request, room_id):
    """??畸??頛?"""
    try:
        room = Room.objects.get(id=room_id)
        room.delete()
        messages.success(request, '?頛???畸??????)
    except Room.DoesNotExist:
        messages.error(request, '?頛???????')
    
    return redirect('admin_rooms')

@login_required
def edit_appointment(request, appointment_id):
    """?箏????"""
    try:
        appointment = Appointment.objects.get(id=appointment_id)
    except Appointment.DoesNotExist:
        messages.error(request, '?????????')
        return redirect('admin_appointments')
    
    if request.method == 'POST':
        form = AppointmentForm(request.POST, instance=appointment)
        if form.is_valid():
            # ?踐?????????瞏??鞎????綜筆??獢? initial ?鞊??????            old_status = form.initial.get('status', appointment.status)
            old_points_used = form.initial.get('points_used', appointment.points_used)
            
            print(f'[DEBUG] ?萄謘?豲????? {form.initial.get("status")}')
            print(f'[DEBUG] ?萄謘?豲??綜等?? {form.initial.get("points_used")}')
            print(f'[DEBUG] ?????????? {appointment.status}')
            
            # ?踐???萄謘?鞊?
            appointment = form.save()
            
            # ????綜等???湔
            print(f'[DEBUG] ??????皝??? {old_status} -> {appointment.status}')
            print(f'[DEBUG] ?輯撒?豯伍: {appointment.points_used}')
            print(f'[DEBUG] ?堆撓??謢?: {appointment.customer.balance}')
            
            if old_status != appointment.status:
                print(f'[DEBUG] ?????正??皜?')
                
                # ???1?城??豯??剁??????皜∵冪?謘?????????????                if (old_status not in [Appointment.CANCELED, Appointment.NO_SHOW] and 
                    appointment.status in [Appointment.CANCELED, Appointment.NO_SHOW] and 
                    appointment.points_used > 0):
                    
                    print(f'[DEBUG] ?????????????????????)
                    # ???????                    appointment.customer.balance += appointment.points_used
                    appointment.customer.save()
                    
                    print(f'[DEBUG] ??????死?: {appointment.customer.balance}')
                    messages.success(request, f'????皝?????撚??閰冽?????{appointment.points_used} ??)
                
                # ???2?城??謘???????皜∵冪?豯??剁??????????謒豯伍
                elif (old_status in [Appointment.CANCELED, Appointment.NO_SHOW] and 
                      appointment.status not in [Appointment.CANCELED, Appointment.NO_SHOW] and 
                      appointment.points_used > 0):
                    
                    print(f'[DEBUG] ???????????颲?????迎???????)
                    # ?潘撓貔豯伍??秋???
                    if appointment.customer.balance >= appointment.points_used:
                        # ??謒豯伍
                        appointment.customer.balance -= appointment.points_used
                        appointment.customer.save()
                        
                        print(f'[DEBUG] ??謒???? {appointment.customer.balance}')
                        messages.success(request, f'????皝?????撚??閰冽???謒?{appointment.points_used} ??)
                    else:
                        print(f'[DEBUG] ?綜等?脤????????)
                        messages.error(request, f'?綜等?脤??????{appointment.points_used} ?綜筑??獢???{appointment.customer.balance} ??)
                        return redirect('admin_appointments')
                
                else:
                    print(f'[DEBUG] ??瘜????鞊??遴鬥???)
                    messages.success(request, '????皝??????)
            else:
                print(f'[DEBUG] ??????????)
                messages.success(request, '????皝??????)
            
            return redirect('admin_appointments')
    else:
        form = AppointmentForm(instance=appointment)
    
    context = {
        'page_title': '?箏????',
        'form_title': '?????',
        'form': form,
        'submit_text': '?皝????',
        'cancel_url': '/admin-appointments/'
    }
    
    return render(request, 'core/add_form.html', context)

@login_required
def delete_appointment(request, appointment_id):
    """??畸???? - ??????????軋?????""
    # ?潘撓貔??秋??蝞??垓???
    if not request.user.is_superuser:
        messages.error(request, '????????????鞈ｇ???????')
        return redirect('admin_appointments')
    
    try:
        appointment = Appointment.objects.get(id=appointment_id)
        
        # ????綜等????????        if appointment.points_used > 0:
            print(f'[DEBUG] ??畸???? - ?????????? {appointment.points_used} ??)
            print(f'[DEBUG] ??????死?: {appointment.customer.balance}')
            
            appointment.customer.balance += appointment.points_used
            appointment.customer.save()
            
            print(f'[DEBUG] ??????死?: {appointment.customer.balance}')
            messages.success(request, f'?????畸?????撚??閰冽?????{appointment.points_used} ??)
        else:
            messages.success(request, '?????畸??????)
        
        appointment.delete()
    except Appointment.DoesNotExist:
        messages.error(request, '?????????')
    
    return redirect('admin_appointments')

# ?朵??摮?????秋□?
@login_required
def payment_methods_management(request):
    """?朵??摮????"""
    from core.models import PaymentMethod
    
    # ?????????謘??    payment_methods = PaymentMethod.objects.all().order_by('id')
    
    # ???朵??摮??謅??HTML ??寞?
    methods_html = ""
    for method in payment_methods:
        status_badge = "success" if method.is_active else "danger"
        status_text = "?賹?" if method.is_active else "?謚秋?"
        
        # ?撖?????????秋??輯????畸???????????垓?????剛???畸???        delete_button = f'<a href="/admin/payment-methods/delete/{method.id}/" class="btn btn-sm btn-outline-danger" onclick="return confirm(\'?????秋撒?????謘??純?烯ethod.name}?????')"><i class="fas fa-trash"></i> ??畸?</a>' if request.user.is_superuser else ''
        
        methods_html += f"""
        <tr>
            <td>{method.id}</td>
            <td>{method.name}</td>
            <td>{method.payment_type}</td>
            <td><span class="badge bg-{status_badge}">{status_text}</span></td>
            <td>
                <a href="/admin/payment-methods/edit/{method.id}/" class="btn btn-sm btn-outline-primary">
                    <i class="fas fa-edit"></i> ?箏??
                </a>
                {delete_button}
            </td>
        </tr>
        """
    
    # ???蹓遴???寞?
    content = f"""
    <div class="row">
        <div class="col-12">
            <div class="card">
                <div class="card-header d-flex justify-content-between align-items-center">
                    <h5 class="mb-0"><i class="fas fa-credit-card"></i> ?朵??摮????</h5>
                    <a href="/admin/payment-methods/add/" class="btn btn-primary">
                        <i class="fas fa-plus"></i> ????朵??摮?
                    </a>
                </div>
                <div class="card-body">
                    <div class="table-responsive">
                        <table class="table table-striped">
                            <thead>
                                <tr>
                                    <th>ID</th>
                                    <th>?朵??摮????</th>
                                    <th>?遴竣?????/th>
                                    <th>????/th>
                                    <th>???</th>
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

# ?朵??摮???畸??秋□?
@login_required
def delete_payment_method(request, payment_method_id):
    """??畸??朵??摮? - ??????????軋?????""
    # ?潘撓貔??秋??蝞??垓???
    if not request.user.is_superuser:
        messages.error(request, '????????????鞈ｇ?????謘???')
        return redirect('payment_methods_management')
    
    try:
        from core.models import PaymentMethod
        payment_method = PaymentMethod.objects.get(id=payment_method_id)
        
        # ?潘撓貔??秋?????????質縐?朵??摮?
        from core.models import Appointment
        appointments_using = Appointment.objects.filter(payment_method=payment_method).count()
        
        if appointments_using > 0:
            messages.error(request, f'?????畸??朵??摮???犁ayment_method.name}????蹎冪??{appointments_using} ?????餈??嗉???質縐?朵??摮???)
            return redirect('payment_methods_management')
        
        payment_method_name = payment_method.name
        payment_method.delete()
        messages.success(request, f'?朵??摮???犁ayment_method_name}????????畸???)
        
    except PaymentMethod.DoesNotExist:
        messages.error(request, '?朵??摮???????')
    
    return redirect('payment_methods_management')

# ?朵??摮?????秋□?
@login_required
def add_payment_method(request):
    """????朵??摮? - ????交???喉???剛????"""
    
    if request.method == 'POST':
        from core.models import PaymentMethod
        from core.forms import PaymentMethodForm
        
        form = PaymentMethodForm(request.POST)
        if form.is_valid():
            form.save()
            messages.success(request, '?朵??摮?????????)
            return redirect('payment_methods_management')
    else:
        from core.forms import PaymentMethodForm
        form = PaymentMethodForm()
    
    context = {
        'page_title': '????朵??摮?',
        'form_title': '?朵??摮???',
        'form': form,
        'submit_text': '????朵??摮?',
        'cancel_url': '/admin/payment-methods/'
    }
    
    return render(request, 'core/add_form.html', context)

# ?朵??摮??箏?拚謘?
@login_required
def edit_payment_method(request, payment_method_id):
    """?箏?拚?謢瑞?摮? - ????交???喉???剛??箏??""
    
    try:
        from core.models import PaymentMethod
        payment_method = PaymentMethod.objects.get(id=payment_method_id)
    except PaymentMethod.DoesNotExist:
        messages.error(request, '?朵??摮???????')
        return redirect('payment_methods_management')
    
    if request.method == 'POST':
        from core.forms import PaymentMethodForm
        
        form = PaymentMethodForm(request.POST, instance=payment_method)
        if form.is_valid():
            form.save()
            messages.success(request, '?朵??摮??皝??????)
            return redirect('payment_methods_management')
    else:
        from core.forms import PaymentMethodForm
        form = PaymentMethodForm(instance=payment_method)
    
    context = {
        'page_title': '?箏?拚?謢瑞?摮?',
        'form_title': '?朵??摮???',
        'form': form,
        'submit_text': '?皝??朵??摮?',
        'cancel_url': '/admin/payment-methods/'
    }
    
    return render(request, 'core/add_form.html', context)

# ??蛔?綜等?脰????秋□?
@login_required
def member_points_management(request):
    """??蛔?綜等?脰???"""
    # ??????????    customers = Customer.objects.all().order_by('-id')[:50]
    
    # ???堆撓??謅??HTML ??寞?
    customers_html = ""
    for customer in customers:
        # ?????擗??綜等?脤謢?
        recent_records = TopUpRecord.objects.filter(customer=customer).order_by('-created_at')[:5]
        records_html = ""
        for record in recent_records:
            amount_text = f"+{record.amount}" if record.amount > 0 else str(record.amount)
            records_html += f"""
            <tr>
                <td>{record.created_at.strftime('%Y-%m-%d %H:%M')}</td>
                <td>{amount_text}</td>
                <td>{record.notes or '??蝯???'}</td>
            </tr>
            """
        
        customers_html += f"""
        <tr>
            <td>{customer.id}</td>
            <td>{customer.name}</td>
            <td>{customer.phone or 'N/A'}</td>
            <td>{customer.email or 'N/A'}</td>
            <td><span class="badge bg-primary">{customer.balance} ??/span></td>
            <td>
                <button class="btn btn-sm btn-success" onclick="addPoints({customer.id}, '{customer.name}')">
                    <i class="fas fa-plus"></i> ?隞?
                </button>
                <button class="btn btn-sm btn-info" onclick="viewHistory({customer.id}, '{customer.name}')">
                    <i class="fas fa-history"></i> ?殉死?
                </button>
            </td>
        </tr>
        """
    
    # ???蹓遴???寞?
    content = f"""
    <div class="row">
        <div class="col-12">
            <div class="card">
                <div class="card-header d-flex justify-content-between align-items-center">
                    <h5 class="mb-0"><i class="fas fa-coins"></i> ??蛔?綜等?脰???</h5>
                    <button class="btn btn-primary" onclick="addPoints(0, '?????)">
                        <i class="fas fa-plus"></i> ????堆撓?豯伍
                    </button>
                </div>
                <div class="card-body">
                    <div class="table-responsive">
                        <table class="table table-striped">
                            <thead>
                                <tr>
                                    <th>ID</th>
                                    <th>?軋?</th>
                                    <th>?擗?</th>
                                    <th>Email</th>
                                    <th>?死?</th>
                                    <th>???</th>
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
    
    <!-- ?隞?????-->
    <div class="modal fade" id="addPointsModal" tabindex="-1">
        <div class="modal-dialog">
            <div class="modal-content">
                <div class="modal-header">
                    <h5 class="modal-title">?蝞????/h5>
                    <button type="button" class="btn-close" data-bs-dismiss="modal"></button>
                </div>
                <div class="modal-body">
                    <form id="addPointsForm">
                        <div class="mb-3">
                            <label class="form-label">?堆撓??/label>
                            <input type="text" class="form-control" id="customerName" readonly>
                            <input type="hidden" id="customerId">
                        </div>
                        <div class="mb-3">
                            <label class="form-label">?隞????</label>
                            <input type="number" class="form-control" id="amount" min="1" required>
                        </div>
                        <div class="mb-3">
                            <label class="form-label">????綜等??/label>
                            <input type="number" class="form-control" id="points" min="1" required>
                        </div>
                        <div class="mb-3">
                            <label class="form-label">?朵??摮?</label>
                            <select class="form-control" id="paymentMethod" required>
                                <option value="cash">???</option>
                                <option value="line_pay">LINE Pay</option>
                                <option value="credit_card">?賤????/option>
                            </select>
                        </div>
                        <div class="mb-3">
                            <label class="form-label">?謕?</label>
                            <textarea class="form-control" id="notes" rows="3"></textarea>
                        </div>
                    </form>
                </div>
                <div class="modal-footer">
                    <button type="button" class="btn btn-secondary" data-bs-dismiss="modal">?謘?</button>
                    <button type="button" class="btn btn-primary" onclick="submitAddPoints()">?????隞?</button>
                </div>
            </div>
        </div>
    </div>
    
    <!-- ?殉死??鈭?????-->
    <div class="modal fade" id="historyModal" tabindex="-1">
        <div class="modal-dialog modal-lg">
            <div class="modal-content">
                <div class="modal-header">
                    <h5 class="modal-title">?綜等?脤頛魂??殉死?</h5>
                    <button type="button" class="btn-close" data-bs-dismiss="modal"></button>
                </div>
                <div class="modal-body">
                    <div id="historyContent">
                        <!-- ?殉死???寞??謓?謕???????-->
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
        // ??舀嚗賂?????鞎???        fetch(`/api/customer/${{customerId}}/points-history/`)
            .then(response => response.json())
            .then(data => {{
                if (data.success) {{
                    let historyHtml = `
                        <h6>${{customerName}} ????鞎???/h6>
                        <div class="table-responsive">
                            <table class="table table-sm">
                                <thead>
                                    <tr>
                                        <th>?蹇?</th>
                                        <th>???</th>
                                        <th>?綜等??/th>
                                        <th>?謕?</th>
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
                                <td>${{record.notes || '??蝯???'}}</td>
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
                    alert('??舫謢??剜??: ' + data.error);
                }}
            }})
            .catch(error => {{
                console.error('Error:', error);
                alert('??舫謢??剜??');
            }});
    }}
    
    function submitAddPoints() {{
        const customerId = document.getElementById('customerId').value;
        const amount = document.getElementById('amount').value;
        const points = document.getElementById('points').value;
        const paymentMethod = document.getElementById('paymentMethod').value;
        const notes = document.getElementById('notes').value;
        
        if (!amount || !points) {{
            alert('?ｇ??菜???????秋撮???);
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
                alert('?隞??????);
                location.reload();
            }} else {{
                alert('?隞??剜??: ' + data.error);
            }}
        }})
        .catch(error => {{
            console.error('Error:', error);
            alert('?隞??剜??');
        }});
    }}
    </script>
    """
    
    context = {
        'content': content
    }
    
    return render(request, 'base.html', context)

# API ?秋□?
@csrf_exempt
def get_service_points(request, service_id):
    """???????????綜等??API"""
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
                'error': '????????
            }, status=404)
    except Exception as e:
        return JsonResponse({
            'success': False,
            'error': str(e)
        }, status=500)

@csrf_exempt
def add_customer_points(request):
    """?蝞????API"""
    if request.method != 'POST':
        return JsonResponse({'error': '??????POST ?ｇ??'}, status=405)
    
    try:
        import json
        data = json.loads(request.body)
        
        # ?????塗
        customer_id = data.get('customer_id')
        amount = float(data.get('amount', 0))
        points = int(data.get('points', 0))
        payment_method = data.get('payment_method', 'cash')
        notes = data.get('notes', '')
        
        if not customer_id or amount <= 0 or points <= 0:
            return JsonResponse({'error': '??塗??芰?'}, status=400)
        
        # ?鈭歹?堆撓??
        try:
            customer = Customer.objects.get(id=customer_id)
        except Customer.DoesNotExist:
            return JsonResponse({'error': '?堆撓??????}, status=404)
        
        # ???隞??殉死?
        from core.models import TopUpRecord
        record = TopUpRecord.objects.create(
            customer=customer,
            amount=amount,
            points_received=points,
            payment_method=payment_method,
            status='completed',
            notes=notes
        )
        
        # ?竣??堆撓??謢?
        customer.balance += points
        customer.save()
        
        return JsonResponse({
            'success': True,
            'message': '?隞????',
            'customer_balance': float(customer.balance)
        })
        
    except json.JSONDecodeError:
        return JsonResponse({'error': '?????JSON ?瞉?'}, status=400)
    except Exception as e:
        return JsonResponse({'error': f'?隞??剜???爸str(e)}'}, status=500)

@csrf_exempt
def get_customer_points_history(request, customer_id):
    """????堆撓?豯伍?殉死? API"""
    try:
        customer = Customer.objects.get(id=customer_id)
        records = TopUpRecord.objects.filter(customer=customer).order_by('-created_at')[:20]
        
        records_data = []
        for record in records:
            records_data.append({
                'created_at': record.created_at.strftime('%Y-%m-%d %H:%M:%S'),
                'amount': float(record.amount),
                'points_received': record.points_received,
                'notes': record.notes or '??蝯???'
            })
        
        return JsonResponse({
            'success': True,
            'records': records_data
        })
        
    except Customer.DoesNotExist:
        return JsonResponse({'error': '?堆撓??????}, status=404)
    except Exception as e:
        return JsonResponse({'error': f'????殉死??剜???爸str(e)}'}, status=500)

@csrf_exempt
def update_customer_profile(request):
    """?皝??堆撓???? API"""
    if request.method != 'POST':
        return JsonResponse({'error': '??????POST ?ｇ??'}, status=405)
    
    try:
        import json
        data = json.loads(request.body)
        
        # ?????塗
        line_user_id = data.get('line_user_id')
        name = data.get('name', '').strip()
        phone = data.get('phone', '').strip()
        email = data.get('email', '').strip()
        
        if not line_user_id:
            return JsonResponse({'error': '?餌?? line_user_id ??塗'}, status=400)
        
        # ?鈭歹 LINE ??踝?
        from line.models import LineUser
        try:
            line_user = LineUser.objects.get(line_user_id=line_user_id)
        except LineUser.DoesNotExist:
            return JsonResponse({'error': 'LINE ??踝??????}, status=404)
        
        # ?皝??堆撓????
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
                'message': '?堆撓?????皝????',
                'customer': {
                    'id': customer.id,
                    'name': customer.name,
                    'phone': customer.phone,
                    'email': customer.email,
                    'balance': float(customer.balance)
                }
            })
        else:
            return JsonResponse({'error': '?堆撓?謢??????}, status=404)
            
    except json.JSONDecodeError:
        return JsonResponse({'error': '?????JSON ?瞉?'}, status=400)
    except Exception as e:
        return JsonResponse({'error': f'?皝??剜???爸str(e)}'}, status=500)

import secrets
import string

def forgot_password(request):
    """?察此?????蹓遴?"""
    if request.method == 'POST':
        company_code = request.POST.get('company_code')
        contact_email = request.POST.get('contact_email')
        
        try:
            # ?鈭歹???
            company = Company.objects.get(code=company_code, contact_email=contact_email)
            admin_user = company.get_admin_user()
            
            if admin_user:
                # ?賹??????                new_password = ''.join(secrets.choice(string.ascii_letters + string.digits) for _ in range(8))
                
                # ??????
                if company.reset_admin_password(new_password):
                    messages.success(request, f'?????????撮謘???? {new_password}')
                    return redirect('admin:login')
                else:
                    messages.error(request, '??????剜????????????)
            else:
                messages.error(request, '??????????????芾??)
                
        except Company.DoesNotExist:
            messages.error(request, '???????謘遴??胼蝮???????)
    
    return render(request, 'core/forgot_password.html')

@csrf_exempt
@require_http_methods(["POST"])
def reset_password_api(request):
    """API ??????""
    try:
        data = request.POST
        company_code = data.get('company_code')
        contact_email = data.get('contact_email')
        
        # ?鈭歹???
        company = Company.objects.get(code=company_code, contact_email=contact_email)
        admin_user = company.get_admin_user()
        
        if admin_user:
            # ?賹??????            new_password = ''.join(secrets.choice(string.ascii_letters + string.digits) for _ in range(8))
            
            # ??????
            if company.reset_admin_password(new_password):
                return JsonResponse({
                    'success': True,
                    'new_password': new_password,
                    'message': '????????'
                })
            else:
                return JsonResponse({
                    'success': False,
                    'message': '??????剜??'
                })
        else:
            return JsonResponse({
                'success': False,
                'message': '??????????????芾??
            })
            
    except Company.DoesNotExist:
        return JsonResponse({
            'success': False,
            'message': '???????謘遴??胼蝮???????
        })
    except Exception as e:
        return JsonResponse({
            'success': False,
            'message': f'?瞏???芰?: {str(e)}'
        })

def company_login(request, company_code):
    """????梱貝?隞???""
    company = get_object_or_404(Company, code=company_code)
    
    if request.method == 'POST':
        username = request.POST.get('username')
        password = request.POST.get('password')
        
        # ?踐????踝?????銵?冪???????
        if username != company_code:
            messages.error(request, '??踝??????????????)
            return render(request, 'core/company_login.html', {'company': company})
        
        # ?踐????踝?
        user = authenticate(request, username=username, password=password)
        if user is not None:
            login(request, user)
            messages.success(request, f'????豯??company.name}??)
            return redirect('company_dashboard', company_code=company_code)  # ?????恬???????萄豰?
        else:
            messages.error(request, '??踝?????????芰?')
    
    return render(request, 'core/company_login.html', {'company': company})

def company_logout(request):
    """????梱貝??""
    logout(request)
    messages.success(request, '??豢?????擗')
    return redirect('company_login', company_code='spa')  # ?????恬???澈????擗??
@login_required
def company_dashboard(request, company_code):
    """??????萄豰?""
    company = get_object_or_404(Company, code=company_code)
    
    # ?潘撓貔??踝???秋??????竣??脰縐???
    if request.user.username != company_code:
        messages.error(request, '????????竣??脰縐???')
        return redirect('company_login', company_code=company_code)
    
    # ?????恬???????萄豰?
    return redirect('admin_dashboard')

@login_required
def permission_management(request):
    """?????? - ?桀????芣扔??剛??輯撒?????賹?"""
    from django.contrib.auth.models import Permission
    
    # ????????踝????漸???    try:
        current_staff = Staff.objects.get(user=request.user)
    except Staff.DoesNotExist:
        messages.error(request, '?????秋???????株?????)
        return redirect('admin_dashboard')
    
    # ?潘撓貔????城?????垓?????綽?鞊??次?????剛??株?
    if not (current_staff.is_super_admin() or current_staff.is_company_admin()):
        messages.error(request, '????????竣??脰縐?蹓遴?')
        return redirect('admin_dashboard')
    
    # ??????????    if current_staff.is_super_admin():
        # ???????軋?漱貔????????        staffs = Staff.objects.select_related('user', 'branch').all()
    else:
        # ??????次?????橘??鈭???豢????????        staffs = Staff.objects.select_related('user', 'branch').filter(branch__company=current_staff.branch.company)
    
    # ?????剛??桀??????鞈???    permission_features = [
        {'codename': 'admin_dashboard', 'name': '???'},
        {'codename': 'admin_appointments', 'name': '??????'},
        {'codename': 'admin_customers', 'name': '??蛔???'},
        {'codename': 'admin_inventory', 'name': '?冽????'},
        {'codename': 'admin_services', 'name': '??????'},
        {'codename': 'admin_rooms', 'name': '?頛????'},
        {'codename': 'payment_methods_management', 'name': '?朵??摮????'},
        {'codename': 'member_points_management', 'name': '??蛔?綜等?脰???'},
    ]
    
    # ????芣扔?謅??HTML ??寞?
    staffs_html = ""
    for staff in staffs:
        # ?????芣扔?????        role_badge = ""
        if staff.is_super_admin():
            role_badge = '<span class="badge bg-danger">???????/span>'
        elif staff.is_company_admin():
            role_badge = '<span class="badge bg-primary">??????次???</span>'
        elif staff.is_branch_admin():
            role_badge = '<span class="badge bg-info">????????/span>'
        else:
            role_badge = '<span class="badge bg-secondary">?????/span>'
        
        staffs_html += f"""
        <tr>
            <td>{staff.user.username}</td>
            <td>{staff.user.first_name}{staff.user.last_name}</td>
            <td>{staff.branch.name if staff.branch else '??曇澈??}</td>
            <td>{role_badge}</td>
            <td>
                <a href="/admin/permissions/edit/{staff.id}/" class="btn btn-sm btn-outline-primary">
                    <i class="fas fa-edit"></i> ?桀?????
                </a>
            </td>
        </tr>
        """
    
    # ???蹓遴???寞?
    content = f"""
    <div class="row">
        <div class="col-12">
            <div class="card">
                <div class="card-header d-flex justify-content-between align-items-center">
                    <h5 class="mb-0"><i class="fas fa-user-shield"></i> ??????</h5>
                </div>
                <div class="card-body">
                    <div class="table-responsive">
                        <table class="table table-striped">
                            <thead>
                                <tr>
                                    <th>??踝???/th>
                                    <th>?軋?</th>
                                    <th>???</th>
                                    <th>?恃???/th>
                                    <th>???</th>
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
    " \\?箏???芣扔???\\\
