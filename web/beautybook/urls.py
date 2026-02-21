from django.contrib import admin
from django.urls import path, include
from django.conf import settings
from django.conf.urls.static import static
from django.http import JsonResponse
from django.contrib.auth import views as auth_views
from django.shortcuts import render
from rest_framework import routers
from core import views as core_views
from multi_tenant import views as multi_tenant_views
from line import views as line_views
from rest_framework_simplejwt.views import TokenObtainPairView, TokenRefreshView

def debug_info(request):
    """診斷系統狀態"""
    from django.conf import settings
    from django.http import JsonResponse
    import os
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

def get_base_url(request):
    """提供 BASE_URL 給前端使用"""
    return JsonResponse({
        'base_url': getattr(settings, 'BASE_URL', 'http://localhost:8000')
    })

def get_smart_home_url(request):
    """根據使用者狀態獲取最適合的首頁 URL"""
    if request.user.is_authenticated:
        # 如果是員工，嘗試導向公司管理後台
        try:
            from core.models import Staff, Company
            staff = Staff.objects.filter(user=request.user).first()
            if staff:
                if staff.branch and staff.branch.company:
                    return f"/{staff.branch.company.code}/admin-dashboard/"
                elif staff.company:
                    return f"/{staff.company.code}/admin-dashboard/"
            # 嘗試以 username 作為 company code 查找 (如 cdtest 帳號)
            company = Company.objects.filter(code=request.user.username).first()
            if company:
                return f"/{company.code}/admin-dashboard/"
        except:
            pass
        # 預設管理後台
        return "/admin-dashboard/"
    return "/login/"

def liff_redirect(request):
    """處理 LIFF 根路徑重定向"""
    from django.shortcuts import redirect
    from urllib.parse import parse_qs, urlparse
    from core.models import Company
    from line.models import LineBotConfig
    
    # 嘗試從 LIFF App ID 獲取對應的公司
    company_code = None
    
    # 從 URL 中提取 LIFF App ID
    current_url = request.build_absolute_uri()
    if 'liff.line.me' in current_url:
        # 從完整 URL 中提取 LIFF App ID
        import re
        liff_match = re.search(r'liff\.line\.me/([^/?]+)', current_url)
        if liff_match:
            liff_app_id = liff_match.group(1)
            print(f"🔍 檢測到 LIFF App ID: {liff_app_id}")
            
            # 根據 LIFF App ID 查找對應的公司
            try:
                bot_config = LineBotConfig.objects.get(liff_app_id=liff_app_id, is_active=True)
                company_code = bot_config.company.code
                print(f"✅ 找到對應公司: {bot_config.company.name} ({company_code})")
            except LineBotConfig.DoesNotExist:
                print(f"⚠️ 找不到 LIFF App ID {liff_app_id} 對應的公司配置")
            except Exception as e:
                print(f"❌ 查找 LIFF App ID 對應公司時發生錯誤: {str(e)}")
    
    # 如果無法從 LIFF App ID 獲取公司，使用預設邏輯
    if not company_code:
        try:
            # 優先使用 spa
            default_company = Company.objects.filter(code='spa').first()
            if not default_company:
                # 如果沒有 spa，使用第一個公司
                default_company = Company.objects.first()
            if not default_company:
                # 如果完全沒有公司，創建預設公司
                default_company = Company.objects.create(
                    name='安云SPA',
                    code='spa',
                    company_type='single',
                    contact_email='admin@spa.com',
                    contact_phone='02-1234-5678'
                )
            company_code = default_company.code
            print(f"🔄 使用預設公司: {default_company.name} ({company_code})")
        except Exception as e:
            # 如果出現任何錯誤，使用預設值
            company_code = 'spa'
            print(f"❌ 獲取預設公司時發生錯誤，使用硬編碼值: {company_code}")
    
    print(f"🎯 最終使用的公司代碼: {company_code}")
    
    # 首先檢查直接的 page 參數
    page = request.GET.get('page', '')
    
    if page:
        # 根據 page 參數重定向到相應的 LIFF 頁面
        if page == 'booking':
            return redirect(f'/liff/{company_code}/booking/')
        elif page == 'appointments':
            return redirect(f'/liff/{company_code}/appointments/')
        elif page == 'profile':
            return redirect(f'/liff/{company_code}/profile/')
        elif page == 'login':
            return redirect(f'/liff/{company_code}/login/')
        elif page == 'test_booking_page':
            return redirect(f'/liff/{company_code}/')
        elif page == 'services':
            return redirect(f'/liff/{company_code}/')
        elif page == 'contact':
            return redirect(f'/liff/{company_code}/')
        else:
            # 默認重定向到主頁
            return redirect(f'/liff/{company_code}/')
    
    # 如果沒有直接的 page 參數，檢查 liff.state 參數
    liff_state = request.GET.get('liff.state', '')
    
    if liff_state:
        # 解析 liff.state 參數
        try:
            # liff.state 是 URL 編碼的，需要解碼
            from urllib.parse import unquote
            decoded_state = unquote(liff_state)
            
            # 解析查詢參數
            if decoded_state.startswith('?'):
                query_params = parse_qs(decoded_state[1:])
                page = query_params.get('page', [''])[0]
                
                # 根據 page 參數重定向到相應的 LIFF 頁面
                if page == 'booking':
                    return redirect(f'/liff/{company_code}/booking/')
                elif page == 'appointments':
                    return redirect(f'/liff/{company_code}/appointments/')
                elif page == 'profile':
                    return redirect(f'/liff/{company_code}/profile/')
                elif page == 'login':
                    return redirect(f'/liff/{company_code}/login/')
                elif page == 'services':
                    return redirect(f'/liff/{company_code}/')
                elif page == 'contact':
                    return redirect(f'/liff/{company_code}/')
                else:
                    # 默認重定向到主頁
                    return redirect(f'/liff/{company_code}/')
            else:
                # 如果沒有查詢參數，重定向到主頁
                return redirect(f'/liff/{company_code}/')
        except Exception as e:
            # 如果解析失敗，重定向到主頁
            return redirect(f'/liff/{company_code}/')
    else:
        # 如果沒有 LIFF 參數，根據登入狀態導向（管理端優選）
        return redirect(get_smart_home_url(request))

def get_company_info(request):
    """提供公司資訊給前端使用"""
    from core.models import Company
    
    company_id = request.GET.get('company_id')
    if not company_id:
        return JsonResponse({'error': '缺少公司 ID'}, status=400)
    
    try:
        company = Company.objects.get(id=company_id)
        return JsonResponse({
            'id': company.id,
            'name': company.name,
            'code': company.code,
            'success': True
        })
    except Company.DoesNotExist:
        return JsonResponse({'error': '公司不存在'}, status=404)

def get_staff_by_branch(request):
    """根據分店獲取員工資料"""
    from core.models import Staff, Branch
    
    branch_id = request.GET.get('branch_id')
    if not branch_id:
        return JsonResponse({'error': '缺少分店 ID'}, status=400)
    
    try:
        branch = Branch.objects.get(id=branch_id)
        # 獲取該分店的所有員工
        staff_list = Staff.objects.filter(
            branch=branch
        ).select_related('user')
        
        staff_data = []
        for staff in staff_list:
            full_name = f'{staff.user.first_name}{staff.user.last_name}'
            staff_data.append({
                'id': staff.id,
                'name': full_name,
                'user_id': staff.user.id,
                'has_served': False,  # 暫時使用假資料，後續可以根據預約記錄判斷
                'rating': round(4.5 + (staff.id % 5) * 0.1, 1),  # 模擬評分
                'experience_years': 2 + (staff.id % 8),  # 模擬經驗年資
            })
        
        return JsonResponse({
            'success': True,
            'staff': staff_data,
            'branch_name': branch.name
        })
        
    except Branch.DoesNotExist:
        return JsonResponse({'error': '分店不存在'}, status=404)
    except Exception as e:
        return JsonResponse({'error': str(e)}, status=500)

def get_branches_by_company(request):
    """根據公司獲取分店列表"""
    from core.models import Branch, Company
    
    company_id = request.GET.get('company_id')
    if not company_id:
        return JsonResponse({'error': '缺少公司 ID'}, status=400)
    
    try:
        company = Company.objects.get(id=company_id)
        branches = Branch.objects.filter(company=company).order_by('name')
        
        branch_data = []
        for branch in branches:
            branch_data.append({
                'id': branch.id,
                'name': branch.name,
                'code': branch.code,
                'address': branch.address,
            })
        
        return JsonResponse({
            'success': True,
            'branches': branch_data,
            'company_name': company.name
        })
        
    except Company.DoesNotExist:
        return JsonResponse({'error': '公司不存在'}, status=404)
    except Exception as e:
        return JsonResponse({'error': str(e)}, status=500)

def get_staff_time_slots(request):
    """獲取員工的詳細時間資訊，包括工作時間、已預約時段和休息時間"""
    from core.models import Staff, Appointment
    from datetime import datetime, timedelta
    from django.utils import timezone
    import json
    
    def convert_local_to_utc(local_datetime, local_tz_name='Asia/Taipei'):
        """將本地時間轉換為 UTC 時間"""
        from datetime import timezone as dt_timezone, timedelta
        # 手動處理台北時區轉換 (UTC+8)
        # 台北時間 09:00 = UTC 01:00
        local_tz_offset = dt_timezone(timedelta(hours=8))  # UTC+8
        local_aware = local_datetime.replace(tzinfo=local_tz_offset)
        return local_aware.astimezone(dt_timezone.utc)
    
    staff_id = request.GET.get('staff_id')
    date = request.GET.get('date')  # YYYY-MM-DD 格式
    exclude_appointment_id = request.GET.get('exclude_appointment_id')  # 排除的預約 ID
    
    print(f'[DEBUG] 時間槽 API 請求: staff_id={staff_id}, date={date}, exclude_appointment_id={exclude_appointment_id}')
    
    if not staff_id or not date:
        return JsonResponse({'error': '缺少員工ID或日期'}, status=400)
    
    try:
        staff = Staff.objects.get(id=staff_id)
        print(f'[DEBUG] 找到員工: {staff.user.first_name}{staff.user.last_name}')
        print(f'[DEBUG] 員工工作日資料: {staff.working_days}')
        print(f'[DEBUG] 員工休息時間: {staff.breaks}')
        
        target_date = datetime.strptime(date, '%Y-%m-%d').date()
        weekday = target_date.strftime('%A').lower()  # monday, tuesday, etc.
        print(f'[DEBUG] 目標日期: {target_date}, 星期: {weekday}')
        
        # 獲取員工的工作時間設定
        working_schedule = {}
        if isinstance(staff.working_days, dict) and staff.working_days:
            working_schedule = staff.working_days
        elif isinstance(staff.working_days, list) and staff.working_days:
            # 舊格式轉換
            for day in staff.working_days:
                working_schedule[day] = {'start': '09:00', 'end': '18:00'}
        else:
            # 如果沒有工作日設定，使用預設值（週一到週六）
            print(f'[DEBUG] 員工沒有工作日設定，使用預設值')
            working_schedule = {
                'monday': {'start': '09:00', 'end': '18:00'},
                'tuesday': {'start': '09:00', 'end': '18:00'},
                'wednesday': {'start': '09:00', 'end': '18:00'},
                'thursday': {'start': '09:00', 'end': '18:00'},
                'friday': {'start': '09:00', 'end': '18:00'},
                'saturday': {'start': '09:00', 'end': '18:00'}
            }
        
        print(f'[DEBUG] 處理後的工作時間: {working_schedule}')
        
        # 檢查當天是否為工作日
        if weekday not in working_schedule:
            print(f'[DEBUG] {weekday} 不在工作日中')
            return JsonResponse({
                'success': True,
                'is_working_day': False,
                'message': f'{staff.user.first_name}{staff.user.last_name} 當天不上班'
            })
        
        print(f'[DEBUG] {weekday} 是工作日，時間: {working_schedule[weekday]}')
        
        work_start = working_schedule[weekday]['start']
        work_end = working_schedule[weekday]['end']
        
        # 獲取員工的休息時間
        break_times = staff.breaks if staff.breaks else [{'start': '12:00', 'end': '13:00'}]
        print(f'[DEBUG] 休息時間: {break_times}')
        
        # 獲取當天已預約的時段
        # 獲取已預約時段（排除已取消的預約）
        booked_appointments_query = Appointment.objects.filter(
            staff=staff,
            start_at__date=target_date
        ).exclude(
            status__in=['canceled', 'cancelled']  # 排除已取消的預約
        )
        
        # 如果有排除的預約 ID，則排除該預約
        if exclude_appointment_id:
            booked_appointments_query = booked_appointments_query.exclude(id=exclude_appointment_id)
        
        booked_appointments = booked_appointments_query.values('start_at', 'end_at', 'service__name', 'customer__name')
        
        print(f'[DEBUG] 找到 {len(booked_appointments)} 個已預約時段')
        for apt in booked_appointments:
            print(f'[DEBUG] 預約詳情: {apt["start_at"]} - {apt["end_at"]}, 服務: {apt["service__name"]}, 客戶: {apt["customer__name"]}')
            print(f'[DEBUG] 預約時間類型: start_at={type(apt["start_at"])}, end_at={type(apt["end_at"])}')
            if hasattr(apt["start_at"], 'tzinfo'):
                print(f'[DEBUG] 時區資訊: start_at.tzinfo={apt["start_at"].tzinfo}')
            
            # 顯示 UTC 和本地時間對應關係
            start_utc = apt["start_at"]
            end_utc = apt["end_at"]
            print(f'[DEBUG] 數據庫時間: {start_utc} - {end_utc}')
            
            if hasattr(start_utc, 'tzinfo') and start_utc.tzinfo:
                from django.utils import timezone
                local_tz = timezone.get_current_timezone()
                start_local = start_utc.astimezone(local_tz)
                end_local = end_utc.astimezone(local_tz)
                print(f'[DEBUG] 對應本地時間: {start_local.strftime("%Y-%m-%d %H:%M:%S")} - {end_local.strftime("%Y-%m-%d %H:%M:%S")} ({local_tz})')
            else:
                print(f'[DEBUG] 無時區資訊: {start_utc} - {end_utc}')
        
        # 生成時間槽（每30分鐘一個）
        time_slots = []
        start_time = datetime.strptime(work_start, '%H:%M').time()
        end_time = datetime.strptime(work_end, '%H:%M').time()
        
        # 使用本地時間生成時間槽，然後轉換為 UTC 進行比較
        current_datetime = datetime.combine(target_date, start_time)
        end_datetime = datetime.combine(target_date, end_time)
        
        while current_datetime < end_datetime:
            slot_end = current_datetime + timedelta(minutes=30)
            
            # 檢查是否在休息時間
            is_break_time = False
            break_reason = ""
            for break_time in break_times:
                break_start = datetime.strptime(break_time['start'], '%H:%M').time()
                break_end = datetime.strptime(break_time['end'], '%H:%M').time()
                break_start_dt = datetime.combine(target_date, break_start)
                break_end_dt = datetime.combine(target_date, break_end)
                
                if (current_datetime >= break_start_dt and current_datetime < break_end_dt):
                    is_break_time = True
                    break_reason = "休息時間"
                    break
            
            # 檢查是否已被預約（簡化邏輯，使用本地時間比較）
            is_booked = False
            booking_info = ""
            for appointment in booked_appointments:
                apt_start = appointment['start_at']
                apt_end = appointment['end_at']
                
                # 統一轉換為 naive datetime 進行比較
                if hasattr(apt_start, 'tzinfo') and apt_start.tzinfo:
                    # 如果預約時間有時區資訊，轉換為本地時間後移除時區資訊
                    apt_start_local = apt_start.astimezone(timezone.get_current_timezone()).replace(tzinfo=None)
                    apt_end_local = apt_end.astimezone(timezone.get_current_timezone()).replace(tzinfo=None)
                else:
                    # 如果預約時間沒有時區資訊，直接使用
                    apt_start_local = apt_start
                    apt_end_local = apt_end
                
                # 檢查時間槽是否與預約時間重疊（都是 naive datetime）
                slot_start = current_datetime  # 已經是 naive datetime
                slot_end = current_datetime + timedelta(minutes=30)
                
                # 檢查重疊：時間槽開始 < 預約結束 且 時間槽結束 > 預約開始
                if (slot_start < apt_end_local and slot_end > apt_start_local):
                    is_booked = True
                    booking_info = f"{appointment['service__name']} - {appointment['customer__name']}"
                    print(f'[DEBUG] ✅ 標記 {current_datetime.strftime("%H:%M")} 為已預約: {booking_info}')
                    print(f'[DEBUG] 預約時間: {apt_start_local.strftime("%H:%M")} - {apt_end_local.strftime("%H:%M")}')
                    print(f'[DEBUG] 時間槽: {slot_start.strftime("%H:%M")} - {slot_end.strftime("%H:%M")}')
                    break
            
            # 判斷可用性
            is_available = not is_break_time and not is_booked
            
            time_slots.append({
                'start_time': current_datetime.strftime('%H:%M'),
                'end_time': slot_end.strftime('%H:%M'),
                'is_available': is_available,
                'is_break_time': is_break_time,
                'is_booked': is_booked,
                'break_reason': break_reason,
                'booking_info': booking_info,
                'datetime': current_datetime.isoformat()
            })
            
            current_datetime += timedelta(minutes=30)
        
        # 統計資訊
        available_count = len([slot for slot in time_slots if slot['is_available']])
        booked_count = len([slot for slot in time_slots if slot['is_booked']])
        break_count = len([slot for slot in time_slots if slot['is_break_time']])
        
        print(f'[DEBUG] 時間槽統計: 總計={len(time_slots)}, 可用={available_count}, 已預約={booked_count}, 休息={break_count}')
        
        return JsonResponse({
            'success': True,
            'is_working_day': True,
            'staff_name': f"{staff.user.first_name}{staff.user.last_name}",
            'work_start': work_start,
            'work_end': work_end,
            'date': date,
            'time_slots': time_slots,
            'total_slots': len(time_slots),
            'available_slots': available_count,
            'booked_slots': booked_count,
            'break_slots': break_count
        })
        
    except Staff.DoesNotExist:
        return JsonResponse({'error': '員工不存在'}, status=404)
    except ValueError as e:
        return JsonResponse({'error': f'日期格式錯誤: {str(e)}'}, status=400)
    except Exception as e:
        print(f'[DEBUG] API 異常: {type(e).__name__}: {str(e)}')
        import traceback
        traceback.print_exc()
        return JsonResponse({'error': f'獲取時間槽失敗: {str(e)}'}, status=500)

def submit_booking(request):
    """提交預約資料到資料庫"""
    if request.method != 'POST':
        return JsonResponse({'error': '只接受 POST 請求'}, status=405)
    
    try:
        import json
        from datetime import datetime, timedelta
        from core.models import Branch, Staff, Service, Room, Appointment, Customer
        from line.models import LineUser
        
        # 記錄請求資料用於調試
        print(f'[DEBUG] 收到預約請求: {request.body}')
        
        data = json.loads(request.body)
        print(f'[DEBUG] 解析後的資料: {data}')
        
        # 驗證必要欄位
        required_fields = ['branch_id', 'staff_id', 'service_id', 'booking_date', 'start_time', 'room_name']
        for field in required_fields:
            if not data.get(field):
                print(f'[DEBUG] 缺少欄位: {field}')
                return JsonResponse({'error': f'缺少必要欄位: {field}'}, status=400)
        
        # 獲取相關物件
        print(f'[DEBUG] 開始獲取相關物件')
        branch = Branch.objects.get(id=data['branch_id'])
        print(f'[DEBUG] 找到分店: {branch.name}')
        
        staff = Staff.objects.get(id=data['staff_id'])
        print(f'[DEBUG] 找到員工: {staff.user.first_name}{staff.user.last_name}')
        
        service = Service.objects.get(id=data['service_id'])
        print(f'[DEBUG] 找到服務: {service.name}')
        
        # 處理房間（如果資料庫中沒有對應房間，則創建）
        print(f'[DEBUG] 處理房間: {data["room_name"]}')
        room, room_created = Room.objects.get_or_create(
            name=data['room_name'],
            branch=branch,
            defaults={
                'allow_double': True
            }
        )
        print(f'[DEBUG] 房間處理結果: {room.name}, 新建: {room_created}')
        
        # 處理客戶（從 LINE 用戶 ID 獲取或創建）
        print(f'[DEBUG] 處理客戶')
        line_user_id = data.get('line_user_id')
        print(f'[DEBUG] 收到的 line_user_id: {line_user_id}')
        print(f'[DEBUG] 收到的 customer_name: {data.get("customer_name")}')
        print(f'[DEBUG] 收到的 customer_phone: {data.get("customer_phone")}')
        print(f'[DEBUG] 收到的 customer_email: {data.get("customer_email")}')
        print(f'[DEBUG] 完整請求資料: {data}')
        
        line_user = None
        if line_user_id:
            # 嘗試從 LINE 用戶 ID 獲取客戶
            try:
                from line.models import LineUser
                line_user = LineUser.objects.get(line_user_id=line_user_id, company=branch.company)
                customer = line_user.customer
                
                # 如果 LineUser 沒有關聯的 Customer，創建一個
                if not customer:
                    customer_name = data.get('customer_name', 'LINE預約客戶')
                    customer = Customer.objects.create(
                        name=customer_name,
                        phone=data.get('customer_phone', '0000000000'),
                        email=data.get('customer_email', 'line@booking.com'),
                        company=branch.company
                    )
                    line_user.customer = customer
                    line_user.save()
                    print(f'[DEBUG] 為 LineUser 創建新客戶: {customer.name}')
                else:
                    # 更新客戶資訊（如果提供了新的資訊）
                    customer_name = data.get('customer_name')
                    if customer_name and customer_name != 'LINE預約客戶':
                        customer.name = customer_name
                        customer.save()
                        print(f'[DEBUG] 更新客戶姓名: {customer.name}')
                    else:
                        print(f'[DEBUG] 找到現有客戶: {customer.name}')
                    
            except LineUser.DoesNotExist:
                # 如果沒有找到 LINE 用戶，創建新客戶和 LINE 用戶
                customer_name = data.get('customer_name', 'LINE預約客戶')
                customer = Customer.objects.create(
                    name=customer_name,
                    phone=data.get('customer_phone', '0000000000'),
                    email=data.get('customer_email', 'line@booking.com'),
                    company=branch.company
                )
                
                # 創建對應的 LINE 用戶記錄
                line_user = LineUser.objects.create(
                    line_user_id=line_user_id,
                    customer=customer,
                    company=branch.company
                )
                print(f'[DEBUG] 創建新客戶和 LINE 用戶: {customer.name}')
        else:
            # 如果沒有 LINE 用戶 ID，創建匿名客戶（僅用於測試）
            customer, customer_created = Customer.objects.get_or_create(
                name='LINE預約客戶',
                company=branch.company,
                defaults={
                    'phone': '0000000000',
                    'email': 'line@booking.com'
                }
            )
            print(f'[DEBUG] 客戶處理結果: {customer.name}, 新建: {customer_created}')
        
        # 計算預約時間（包含緩衝時間）
        print(f'[DEBUG] 處理時間: {data["booking_date"]} {data["start_time"]}')
        booking_date = datetime.strptime(data['booking_date'], '%Y-%m-%d').date()
        start_time = datetime.strptime(data['start_time'], '%H:%M').time()
        from django.utils import timezone
        start_datetime = timezone.make_aware(datetime.combine(booking_date, start_time))
        
        # 計算總時間：服務時間 + 緩衝時間
        total_duration = service.duration_min + service.buffer_min
        end_datetime = start_datetime + timedelta(minutes=total_duration)
        print(f'[DEBUG] 計算時間結果: {start_datetime} - {end_datetime} (服務時間: {service.duration_min}分鐘, 緩衝時間: {service.buffer_min}分鐘, 總計: {total_duration}分鐘)')
        
        # 檢查時間衝突（排除已取消的預約）
        print(f'[DEBUG] 檢查時間衝突')
        
        # 檢查員工時間衝突
        staff_conflict = Appointment.objects.filter(
            staff=staff,
            start_at__lt=end_datetime,
            end_at__gt=start_datetime
        ).exclude(
            status__in=['canceled', 'cancelled']  # 排除已取消的預約
        ).exists()
        
        # 檢查房間時間衝突
        room_conflict = Appointment.objects.filter(
            room=room,
            start_at__lt=end_datetime,
            end_at__gt=start_datetime
        ).exclude(
            status__in=['canceled', 'cancelled']  # 排除已取消的預約
        ).exists()
        
        if staff_conflict:
            print(f'[DEBUG] 發現員工時間衝突')
            return JsonResponse({'error': '該員工在此時段已有預約，請選擇其他時間'}, status=409)
            
        if room_conflict:
            print(f'[DEBUG] 發現房間時間衝突')
            return JsonResponse({'error': '該房間在此時段已被預約，請選擇其他房間或時間'}, status=409)
        
        # 處理付款方式
        payment_method = None
        points_used = 0
        cash_amount = 0
        
        payment_method_type = data.get('payment_method')
        
        # 手機預約預設只使用點數付款
        if not payment_method_type:
            payment_method_type = 'points'
            print(f'[DEBUG] 手機預約預設使用點數付款')
        
        # 檢查點數付款
        if payment_method_type == 'points':
            # 使用服務的 points_required 欄位
            points_needed = service.points_required
            print(f'[DEBUG] 檢查點數：需要 {points_needed} 點，客戶餘額 {customer.balance} 點')
            
            # 檢查點數是否足夠（僅提示，不阻止預約）
            if customer.balance < points_needed:
                shortage = points_needed - customer.balance
                print(f'[WARNING] 客戶點數不足：需要 {points_needed} 點，目前有 {customer.balance} 點，不足 {shortage} 點')
                # 不阻止預約，但會在成功回應中包含提示
            
            points_used = points_needed
            # 原子性扣除點數
            from django.db.models import F
            Customer.objects.filter(id=customer.id).update(balance=F('balance') - points_used)
            customer.refresh_from_db()
            
            # 建立異動記錄
            from core.models import PointRecord
            PointRecord.objects.create(
                customer=customer,
                record_type=PointRecord.CONSUME,
                points_received=-points_used,  # 扣除為負數
                payment_method=PointRecord.POINTS,
                status=PointRecord.COMPLETED,
                notes=f"預約扣點 (服務: {service.name})"
            )
            print(f'[DEBUG] 點數扣除成功並紀錄：扣除 {points_used} 點，剩餘 {customer.balance} 點')
            
            # 嘗試獲取點數付款方式（如果存在）
            try:
                from core.models import PaymentMethod
                payment_method = PaymentMethod.objects.get(payment_type='points', is_active=True)
                # 檢查付款方式是否對當前公司可用
                if not payment_method.is_available_for_company(branch.company):
                    print(f'[DEBUG] 點數付款方式對公司 {branch.company.name} 不可用')
                    payment_method = None
            except PaymentMethod.DoesNotExist:
                print(f'[DEBUG] 點數付款方式未設定，使用預設')
                payment_method = None
        else:
            # 其他付款方式需要管理員設定
            try:
                from core.models import PaymentMethod
                payment_method = PaymentMethod.objects.get(payment_type=payment_method_type, is_active=True)
                
                # 檢查付款方式是否對當前公司可用
                if not payment_method.is_available_for_company(branch.company):
                    return JsonResponse({'error': f'付款方式 {payment_method.name} 對公司 {branch.company.name} 不可用'}, status=400)
                
                cash_amount = float(service.price)
                print(f'[DEBUG] 使用付款方式：{payment_method.name}，金額：{cash_amount}')
            except PaymentMethod.DoesNotExist:
                return JsonResponse({'error': '該付款方式未開放或已停用'}, status=400)
        
        # 創建預約
        print(f'[DEBUG] 開始創建預約')
        appointment = Appointment.objects.create(
            customer=customer,
            line_user=line_user,  # 加入 LINE 用戶關聯
            branch=branch,
            staff=staff,
            room=room,
            service=service,
            start_at=start_datetime,
            end_at=end_datetime,
            status=Appointment.PENDING,
            deposit=0,
            payment_method=payment_method,
            points_used=points_used,
            cash_amount=cash_amount
        )
        print(f'[DEBUG] 預約創建成功: ID {appointment.id}, LINE用戶: {line_user.line_user_id if line_user else "無"}')
        
        # 發送預約建立通知
        try:
            from line.notification_service import NotificationService
            notification_service = NotificationService(appointment.branch.company.code)
            notification_service.send_appointment_created(appointment)
            print(f'[DEBUG] 預約建立通知已發送')
        except Exception as e:
            print(f'[DEBUG] 通知發送失敗: {str(e)}')
            # 通知失敗不影響預約創建
        
        # 準備回應訊息
        message = '預約成功！'
        if payment_method_type == 'points' and customer.balance < 0:
            shortage = abs(customer.balance)
            message = f'預約成功！注意：您的點數餘額不足，目前餘額為 {customer.balance} 點，不足 {shortage} 點。請盡快補充點數。'
        
        return JsonResponse({
            'success': True,
            'appointment_id': appointment.id,
            'message': message,
            'appointment_details': {
                'id': appointment.id,
                'branch': branch.name,
                'staff': f'{staff.user.first_name}{staff.user.last_name}',
                'service': service.name,
                'room': room.name,
                'date': booking_date.strftime('%Y-%m-%d'),
                'start_time': start_time.strftime('%H:%M'),
                'end_time': end_datetime.strftime('%H:%M'),
                'price': str(service.price),
                'status': appointment.get_status_display()
            }
        })
        
    except Branch.DoesNotExist:
        print(f'[DEBUG] 分店不存在: {data.get("branch_id")}')
        return JsonResponse({'error': '分店不存在'}, status=404)
    except Staff.DoesNotExist:
        print(f'[DEBUG] 員工不存在: {data.get("staff_id")}')
        return JsonResponse({'error': '員工不存在'}, status=404)
    except Service.DoesNotExist:
        print(f'[DEBUG] 服務不存在: {data.get("service_id")}')
        return JsonResponse({'error': '服務不存在'}, status=404)
    except json.JSONDecodeError as e:
        print(f'[DEBUG] JSON 解析錯誤: {str(e)}')
        return JsonResponse({'error': '無效的 JSON 資料'}, status=400)
    except ValueError as e:
        print(f'[DEBUG] 數值錯誤: {str(e)}')
        return JsonResponse({'error': f'日期時間格式錯誤: {str(e)}'}, status=400)
    except Exception as e:
        print(f'[DEBUG] 未預期錯誤: {type(e).__name__}: {str(e)}')
        import traceback
        traceback.print_exc()
        return JsonResponse({'error': f'預約失敗: {str(e)}'}, status=500)

def get_appointment_detail(request, appointment_id):
    """獲取預約詳情"""
    from core.models import Appointment
    from django.utils import timezone
    
    try:
        appointment = Appointment.objects.select_related(
            'staff__user', 'branch', 'service', 'customer', 'room'
        ).get(id=appointment_id)
        
        # 轉換為本地時間
        local_start = appointment.start_at.astimezone(timezone.get_current_timezone())
        local_end = appointment.end_at.astimezone(timezone.get_current_timezone())
        
        appointment_data = {
            'id': appointment.id,
            'start_at': appointment.start_at.isoformat(),
            'end_at': appointment.end_at.isoformat(),
            'status': appointment.status,
            'staff': {
                'id': appointment.staff.id,
                'user': {
                    'first_name': appointment.staff.user.first_name,
                    'last_name': appointment.staff.user.last_name
                }
            },
            'branch': {
                'id': appointment.branch.id,
                'name': appointment.branch.name
            },
            'service': {
                'id': appointment.service.id,
                'name': appointment.service.name,
                'price': float(appointment.service.price)
            },
            'customer': {
                'id': appointment.customer.id,
                'name': appointment.customer.name
            },
            'room': {
                'id': appointment.room.id,
                'name': appointment.room.name
            }
        }
        
        return JsonResponse(appointment_data)
        
    except Appointment.DoesNotExist:
        return JsonResponse({
            'error': '預約不存在'
        }, status=404)
    except Exception as e:
        return JsonResponse({
            'error': f'獲取預約詳情失敗: {str(e)}'
        }, status=500)

def cancel_appointment(request, appointment_id):
    """取消預約"""
    from core.models import Appointment
    from django.utils import timezone
    
    try:
        appointment = Appointment.objects.get(id=appointment_id)
        
        # 調用統一的取消邏輯
        success, message = appointment.cancel()
        if not success:
            return JsonResponse({'success': False, 'error': message})
        
        # 發送預約取消通知
        try:
            from line.notification_service import NotificationService
            notification_service = NotificationService(appointment.branch.company.code)
            notification_service.send_appointment_cancelled(appointment)
            print(f'[DEBUG] 預約取消通知已發送')
        except Exception as e:
            print(f'[DEBUG] 通知發送失敗: {str(e)}')
            # 通知失敗不影響預約取消
        
        return JsonResponse({
            'success': True,
            'message': '預約已成功取消'
        })
        
    except Appointment.DoesNotExist:
        return JsonResponse({
            'success': False,
            'error': '預約不存在'
        })
    except Exception as e:
        return JsonResponse({
            'success': False,
            'error': f'取消預約失敗: {str(e)}'
        })

def modify_appointment(request, appointment_id):
    """修改預約時間"""
    from core.models import Appointment
    from django.utils import timezone
    import json
    
    if request.method != 'POST':
        return JsonResponse({
            'success': False,
            'error': '只接受 POST 請求'
        })
    
    try:
        appointment = Appointment.objects.get(id=appointment_id)
        
        # 檢查是否可以修改（例如：不能修改已完成的預約）
        if appointment.status in ['done', 'cancelled']:
            return JsonResponse({
                'success': False,
                'error': '此預約無法修改'
            })
        
        # 解析請求數據
        data = json.loads(request.body)
        new_start_at = data.get('start_at')
        new_end_at = data.get('end_at')
        new_staff_id = data.get('staff_id')
        new_service_id = data.get('service_id')
        
        # 更新預約信息
        if new_start_at:
            appointment.start_at = timezone.datetime.fromisoformat(new_start_at.replace('Z', '+00:00'))
        if new_end_at:
            appointment.end_at = timezone.datetime.fromisoformat(new_end_at.replace('Z', '+00:00'))
        if new_staff_id:
            from core.models import Staff
            appointment.staff = Staff.objects.get(id=new_staff_id)
        if new_service_id:
            from core.models import Service
            appointment.service = Service.objects.get(id=new_service_id)
        
        appointment.save()
        
        return JsonResponse({
            'success': True,
            'message': '預約已成功修改'
        })
        
    except Appointment.DoesNotExist:
        return JsonResponse({
            'success': False,
            'error': '預約不存在'
        })
    except Exception as e:
        return JsonResponse({
            'success': False,
            'error': f'修改預約失敗: {str(e)}'
        })

def get_rich_menu_templates(request):
    """提供 Rich Menu 範本給前端使用"""
    from line.models import RichMenuTemplate
    
    category = request.GET.get('category', '')
    template_id = request.GET.get('template_id', '')
    include_areas = request.GET.get('include_areas', 'false').lower() == 'true'
    
    # 如果指定了特定範本 ID，返回單個範本
    if template_id:
        try:
            template = RichMenuTemplate.objects.get(id=template_id, is_active=True)
            template_info = {
                'id': template.id,
                'name': template.name,
                'category': template.category,
                'category_display': template.get_category_display(),
                'description': template.description,
                'size_type': template.size_type,
                'size_display': template.get_size_type_display(),
                'template_url': template.get_template_image_url,
                'preview_url': template.get_preview_image_url,
                'designer': template.designer,
                'design_tags': template.design_tags.split(',') if template.design_tags else [],
                'recommended_layout': template.recommended_layout,
                'is_featured': template.is_featured,
                'download_count': template.download_count,
                'width': template.width,
                'height': template.height
            }
            
            # 載入區域資料
            if include_areas:
                areas = []
                for area in template.template_areas.filter(is_active=True).order_by('sort_order'):
                    areas.append({
                        'name': area.name,
                        'action_type': area.action_type,
                        'x': area.x,
                        'y': area.y,
                        'width': area.width,
                        'height': area.height,
                        'action_data': area.action_data,
                        'action_text': area.action_text,
                        'action_uri': area.action_uri,
                        'sort_order': area.sort_order
                    })
                template_info['areas'] = areas
                template_info['area_count'] = len(areas)
            
            return JsonResponse({
                'success': True,
                'template': template_info
            })
        except RichMenuTemplate.DoesNotExist:
            return JsonResponse({
                'success': False,
                'error': '範本不存在'
            })
    
    # 查詢範本列表
    templates = RichMenuTemplate.objects.filter(is_active=True)
    if category:
        templates = templates.filter(category=category)
    
    templates = templates.order_by('-is_featured', '-download_count')[:20]  # 限制數量
    
    # 轉換為 JSON 格式
    template_data = []
    for template in templates:
        template_info = {
            'id': template.id,
            'name': template.name,
            'category': template.category,
            'category_display': template.get_category_display(),
            'description': template.description,
            'size_type': template.size_type,
            'size_display': template.get_size_type_display(),
            'template_url': template.get_template_image_url,
            'preview_url': template.get_preview_image_url,
            'designer': template.designer,
            'design_tags': template.design_tags.split(',') if template.design_tags else [],
            'recommended_layout': template.recommended_layout,
            'is_featured': template.is_featured,
            'download_count': template.download_count,
            'width': template.width,
            'height': template.height
        }
        
        # 如果需要包含區域資料
        if include_areas:
            areas = []
            for area in template.template_areas.filter(is_active=True).order_by('sort_order'):
                areas.append({
                    'name': area.name,
                    'action_type': area.action_type,
                    'x': area.x,
                    'y': area.y,
                    'width': area.width,
                    'height': area.height,
                    'action_data': area.action_data,
                    'action_text': area.action_text,
                    'action_uri': area.action_uri,
                    'sort_order': area.sort_order
                })
            template_info['areas'] = areas
            template_info['area_count'] = len(areas)
        
        template_data.append(template_info)
    
    return JsonResponse({
        'templates': template_data,
        'total': len(template_data)
    })

router = routers.DefaultRouter()
router.register(r"services", multi_tenant_views.ServiceViewSet, basename="service")
router.register(r"branches", multi_tenant_views.BranchViewSet, basename="branch")
router.register(r"staff", multi_tenant_views.StaffViewSet, basename="staff")
router.register(r"appointments", multi_tenant_views.AppointmentViewSet, basename="appointment")

from django.views.decorators.csrf import csrf_exempt
from core.models import Appointment

@csrf_exempt
def complete_appointment(request, appointment_id):
    """完成預約並更新客戶積分"""
    if request.method != 'POST':
        return JsonResponse({'error': '只支援 POST 請求'}, status=405)
    
    try:
        appointment = Appointment.objects.get(id=appointment_id)
        
        # 檢查預約狀態
        if appointment.status == 'done':
            return JsonResponse({'error': '預約已完成'}, status=400)
        
        if appointment.status in ['canceled', 'cancelled']:
            return JsonResponse({'error': '已取消的預約無法完成'}, status=400)
        
        # 檢查客戶點數餘額（如果使用點數付款且餘額為負數）
        if (appointment.payment_method and 
            appointment.payment_method.payment_type == 'points' and 
            appointment.customer.balance < 0):
            
            return JsonResponse({
                'error': f'無法完成預約！客戶點數餘額不足（{appointment.customer.balance} 點），請先為客戶補充點數。',
                'customer_name': appointment.customer.name,
                'balance': float(appointment.customer.balance),
                'points_needed': abs(int(appointment.customer.balance))
            }, status=400)
        
        # 更新預約狀態
        appointment.status = 'done'
        appointment.save()
        
        # 更新客戶積分（根據服務價格計算，每100元獲得1積分）
        points_earned = 0
        if appointment.service and appointment.service.price:
            points_earned = int(appointment.service.price / 100)
            appointment.customer.points += points_earned
            appointment.customer.save()
            print(f'[DEBUG] 預約完成，客戶 {appointment.customer.name} 獲得 {points_earned} 積分，總積分: {appointment.customer.points}')
        
        # 發送完成通知
        try:
            from line.notification_service import NotificationService
            notification_service = NotificationService()
            notification_service.send_appointment_completed(appointment)
            print(f'[DEBUG] 預約完成通知已發送')
        except Exception as e:
            print(f'[DEBUG] 發送預約完成通知失敗: {e}')
        
        return JsonResponse({
            'success': True,
            'message': '預約已完成',
            'points_earned': points_earned,
            'total_points': appointment.customer.points
        })
        
    except Appointment.DoesNotExist:
        return JsonResponse({'error': '預約不存在'}, status=404)
    except Exception as e:
        print(f'[DEBUG] 完成預約錯誤: {e}')
        return JsonResponse({'error': '完成預約失敗'}, status=500)

@csrf_exempt
def check_room_availability(request):
    """檢查房間在指定時間的可用性"""
    if request.method != 'GET':
        return JsonResponse({'error': '只支援 GET 請求'}, status=405)
    
    try:
        from core.models import Room, Appointment
        from datetime import datetime, timedelta
        
        branch_id = request.GET.get('branch_id')
        date = request.GET.get('date')  # YYYY-MM-DD 格式
        start_time = request.GET.get('start_time')  # HH:MM 格式
        end_time = request.GET.get('end_time')  # HH:MM 格式
        exclude_appointment_id = request.GET.get('exclude_appointment_id')
        
        if not all([branch_id, date, start_time, end_time]):
            return JsonResponse({'error': '缺少必要參數'}, status=400)
        
        # 解析時間並轉換為 UTC
        booking_date = datetime.strptime(date, '%Y-%m-%d').date()
        start_datetime = datetime.combine(booking_date, datetime.strptime(start_time, '%H:%M').time())
        end_datetime = datetime.combine(booking_date, datetime.strptime(end_time, '%H:%M').time())
        
        # 轉換為 UTC 時間進行比較
        from datetime import timezone as dt_timezone, timedelta
        local_tz_offset = dt_timezone(timedelta(hours=8))  # UTC+8
        start_datetime = start_datetime.replace(tzinfo=local_tz_offset).astimezone(dt_timezone.utc)
        end_datetime = end_datetime.replace(tzinfo=local_tz_offset).astimezone(dt_timezone.utc)
        
        # 獲取分店的所有房間
        rooms = Room.objects.filter(branch_id=branch_id)
        
        room_availability = []
        for room in rooms:
            # 檢查房間在指定時間是否有預約
            conflicting_appointments = Appointment.objects.filter(
                room=room,
                start_at__lt=end_datetime,
                end_at__gt=start_datetime
            ).exclude(
                status__in=['canceled', 'cancelled']
            )
            
            # 如果有排除的預約 ID，則排除該預約
            if exclude_appointment_id:
                conflicting_appointments = conflicting_appointments.exclude(id=exclude_appointment_id)
            
            is_available = not conflicting_appointments.exists()
            
            room_availability.append({
                'id': room.id,
                'name': room.name,
                'type': '標準房',  # 預設類型
                'capacity': 2 if room.allow_double else 1,  # 根據 allow_double 設定容量
                'amenities': ['按摩椅', '音響'],  # 預設設施
                'is_available': is_available
            })
        
        return JsonResponse({
            'success': True,
            'rooms': room_availability
        })
        
    except Exception as e:
        print(f'[DEBUG] 檢查房間可用性錯誤: {e}')
        return JsonResponse({'error': '檢查房間可用性失敗'}, status=500)

@csrf_exempt
def topup_points(request):
    """儲值點數"""
    if request.method != 'POST':
        return JsonResponse({'error': '只支援 POST 請求'}, status=405)
    
    try:
        from core.models import Customer, PointRecord, PaymentMethod
        import uuid
        import json
        from datetime import datetime
        
        data = json.loads(request.body)
        customer_id = data.get('customer_id')
        amount = float(data.get('amount', 0))
        payment_method_type = data.get('payment_method')
        
        if not customer_id or amount <= 0 or not payment_method_type:
            return JsonResponse({'error': '缺少必要參數'}, status=400)
        
        # 獲取客戶
        try:
            customer = Customer.objects.get(id=customer_id)
        except Customer.DoesNotExist:
            return JsonResponse({'error': '客戶不存在'}, status=404)
        
        # 獲取儲值方案
        plan_id = data.get('plan_id')
        if not plan_id:
            return JsonResponse({'error': '請選擇儲值方案'}, status=400)
        
        try:
            from core.models import TopUpPlan
            plan = TopUpPlan.objects.get(id=plan_id, is_active=True)
        except TopUpPlan.DoesNotExist:
            return JsonResponse({'error': '儲值方案不存在或已停用'}, status=400)
        
        # 檢查金額是否匹配
        if amount != float(plan.amount):
            return JsonResponse({'error': f'儲值金額必須為 ${plan.amount}'}, status=400)
        
        # 使用方案的點數設定
        points_received = plan.total_points
        
        # 獲取付款方式
        try:
            payment_method = PaymentMethod.objects.get(payment_type=payment_method_type, is_active=True)
        except PaymentMethod.DoesNotExist:
            return JsonResponse({'error': '付款方式不存在或已停用'}, status=400)
        
        # 創建儲值記錄（使用 PointRecord）
        transaction_id = f"TOPUP_{datetime.now().strftime('%Y%m%d%H%M%S')}_{uuid.uuid4().hex[:8]}"
        
        point_record = PointRecord.objects.create(
            customer=customer,
            record_type=PointRecord.TOPUP,
            amount=amount,
            points_received=points_received,
            payment_method=payment_method_type,
            transaction_id=transaction_id,
            status='pending'
        )
        
        # 這裡可以整合第三方支付 API（如 LINE Pay, Apple Pay 等）
        # 目前先直接設為完成狀態
        point_record.status = 'completed'
        point_record.completed_at = datetime.now()
        point_record.save()
        
        # 更新客戶餘額和點數
        customer.balance += amount
        customer.points += points_received
        customer.save()
        
        return JsonResponse({
            'success': True,
            'message': '儲值成功',
            'transaction_id': transaction_id,
            'amount': amount,
            'points_received': points_received,
            'new_balance': float(customer.balance),
            'new_points': customer.points
        })
        
    except Exception as e:
        print(f'[DEBUG] 儲值錯誤: {e}')
        return JsonResponse({'error': '儲值失敗'}, status=500)

@csrf_exempt
def get_payment_methods(request):
    """獲取付款方式列表"""
    if request.method != 'GET':
        return JsonResponse({'error': '只支援 GET 請求'}, status=405)
    
    try:
        from core.models import PaymentMethod
        
        payment_methods = PaymentMethod.objects.filter(is_active=True).values(
            'id', 'name', 'payment_type', 'icon', 'description'
        )
        
        return JsonResponse({
            'success': True,
            'payment_methods': list(payment_methods)
        })
        
    except Exception as e:
        print(f'[DEBUG] 獲取付款方式錯誤: {e}')
        return JsonResponse({'error': '獲取付款方式失敗'}, status=500)

@csrf_exempt
def get_customer_balance(request):
    """獲取客戶餘額和點數"""
    if request.method != 'GET':
        return JsonResponse({'error': '只支援 GET 請求'}, status=405)
    
    try:
        from core.models import Customer
        
        customer_id = request.GET.get('customer_id')
        if not customer_id:
            return JsonResponse({'error': '缺少客戶ID'}, status=400)
        
        try:
            customer = Customer.objects.get(id=customer_id)
        except Customer.DoesNotExist:
            return JsonResponse({'error': '客戶不存在'}, status=404)
        
        # 獲取公司的儲值設定
        company = customer.company
        topup_rate = 1.20  # 預設值
        min_topup_amount = 100  # 預設值
        
        if company:
            topup_rate = float(company.topup_rate)
            min_topup_amount = float(company.min_topup_amount)
        
        return JsonResponse({
            'success': True,
            'balance': float(customer.balance),
            'points': customer.points,
            'topup_rate': topup_rate,
            'min_topup_amount': min_topup_amount
        })
        
    except Exception as e:
        print(f'[DEBUG] 獲取客戶餘額錯誤: {e}')
        return JsonResponse({'error': '獲取客戶餘額失敗'}, status=500)

@csrf_exempt
def get_topup_plans(request):
    """獲取儲值方案列表"""
    if request.method != 'GET':
        return JsonResponse({'error': '只支援 GET 請求'}, status=405)
    
    try:
        from core.models import TopUpPlan
        
        company_id = request.GET.get('company_id')
        if not company_id:
            return JsonResponse({'error': '缺少公司ID'}, status=400)
        
        plans = TopUpPlan.objects.filter(
            company_id=company_id,
            is_active=True
        ).order_by('sort_order', 'amount')
        
        plans_data = []
        for plan in plans:
            plans_data.append({
                'id': plan.id,
                'name': plan.name,
                'amount': float(plan.amount),
                'points_received': plan.points_received,
                'bonus_points': plan.bonus_points,
                'total_points': plan.total_points,
                'effective_rate': plan.effective_rate,
                'description': plan.description
            })
        
        return JsonResponse({
            'success': True,
            'plans': plans_data
        })
        
    except Exception as e:
        print(f'[DEBUG] 獲取儲值方案錯誤: {e}')
        return JsonResponse({'error': '獲取儲值方案失敗'}, status=500)

@csrf_exempt
def get_customer_by_line_user(request):
    """根據 LINE 用戶 ID 獲取客戶資料"""
    if request.method != 'GET':
        return JsonResponse({'error': '只支援 GET 請求'}, status=405)
    
    try:
        from core.models import Customer
        from line.models import LineUser
        
        line_user_id = request.GET.get('line_user_id')
        if not line_user_id:
            return JsonResponse({'error': '缺少 LINE 用戶 ID'}, status=400)
        
        try:
            line_user = LineUser.objects.get(line_user_id=line_user_id)
            customer = line_user.customer
            
            if not customer:
                return JsonResponse({'error': 'LINE 用戶未關聯客戶資料'}, status=404)
            
            return JsonResponse({
                'success': True,
                'customer_id': customer.id,
                'company_id': customer.company.id if customer.company else None,
                'customer_name': customer.name
            })
            
        except LineUser.DoesNotExist:
            return JsonResponse({'error': 'LINE 用戶不存在'}, status=404)
        
    except Exception as e:
        print(f'[DEBUG] 根據 LINE 用戶獲取客戶資料錯誤: {e}')
        return JsonResponse({'error': '獲取客戶資料失敗'}, status=500)

urlpatterns = [
    path("debug-info/", debug_info),
    path("", liff_redirect, name="liff_redirect"),  # 根路徑處理 LIFF 重定向
    path("admin/get-base-url/", get_base_url, name="get_base_url"),
    path("admin/get-company-info/", get_company_info, name="get_company_info"),
    path("admin/get-rich-menu-templates/", get_rich_menu_templates, name="get_rich_menu_templates"),
    path("api/staff/", get_staff_by_branch, name="get_staff_by_branch"),
    path("api/branches/", get_branches_by_company, name="get_branches_by_company"),
    path("api/time-slots/", get_staff_time_slots, name="get_staff_time_slots"),
    path("api/booking/submit/", submit_booking, name="submit_booking"),
    path("api/appointments/<int:appointment_id>/", get_appointment_detail, name="get_appointment_detail"),
    path("api/appointments/<int:appointment_id>/complete/", complete_appointment, name="complete_appointment"),
    path("api/rooms/availability/", check_room_availability, name="check_room_availability"),
    path("api/topup/", topup_points, name="topup_points"),
    path("api/payment-methods/", get_payment_methods, name="get_payment_methods"),
    path("api/customer/balance/", get_customer_balance, name="get_customer_balance"),
    path("api/topup-plans/", get_topup_plans, name="get_topup_plans"),
    path("api/customer/by-line-user/", get_customer_by_line_user, name="get_customer_by_line_user"),
    path("api/customer/update/", core_views.update_customer_profile, name="update_customer_profile"),
    path("api/customer/add-points/", core_views.add_customer_points, name="add_customer_points"),
    path("api/customer/<int:customer_id>/points-history/", core_views.get_customer_points_history, name="get_customer_points_history"),
    path("api/service/<int:service_id>/points/", core_views.get_service_points, name="get_service_points"),
    path("api/appointments/<int:appointment_id>/cancel/", cancel_appointment, name="cancel_appointment"),
    path("api/appointments/<int:appointment_id>/modify/", modify_appointment, name="modify_appointment"),
    path("forgot-password/", core_views.forgot_password, name="forgot_password"),
    path("change-password/", core_views.change_password, name="change_password"),
    path("api/reset-password/", core_views.reset_password_api, name="reset_password_api"),
    
    # LINE Bot 管理與功能（必須在 Django Admin 之前）
    path("", include("line.urls")),
    
    # 付款方式管理
    path("admin/payment-methods/", core_views.payment_methods_management, name="payment_methods_management"),
    path("admin/payment-methods/add/", core_views.add_payment_method, name="add_payment_method"),
    path("admin/payment-methods/edit/<int:payment_method_id>/", core_views.edit_payment_method, name="edit_payment_method"),
    path("admin/payment-methods/delete/<int:payment_method_id>/", core_views.delete_payment_method, name="delete_payment_method"),
    
    # 會員點數管理
    path("admin/member-points/add/<int:customer_id>/", core_views.add_member_points, name="add_member_points"),
    
    # 員工管理
    path("admin/staffs/", core_views.admin_staffs, name="admin_staffs"),
    path("admin/staffs/add/", core_views.add_staff, name="add_staff"),
    path("admin/staffs/edit/<int:staff_id>/", core_views.edit_staff, name="edit_staff"),
    path("admin/staffs/delete/<int:staff_id>/", core_views.delete_staff, name="delete_staff"),
    path("admin/permissions/", core_views.permission_management, name="permission_management"),
    path("admin/access-logs/", core_views.admin_access_logs, name="admin_access_logs"),
    
    # 新增功能頁面（必須在 Django Admin 之前）
    path("admin/customers/add/", core_views.add_customer, name="add_customer"),
    path("admin/services/add/", core_views.add_service, name="add_service"),
    path("admin/rooms/add/", core_views.add_room, name="add_room"),
    path("admin/inventory/add/", core_views.add_inventory, name="add_inventory"),
    path("admin/inventory/edit/<int:inventory_item_id>/", core_views.edit_inventory, name="edit_inventory"),
    path("admin/inventory/toggle/<int:inventory_item_id>/", core_views.toggle_inventory, name="toggle_inventory"),
    path("admin/inventory/<int:inventory_item_id>/detail/", core_views.inventory_detail, name="inventory_detail"),
    path("admin/inventory/<int:inventory_item_id>/transaction/", core_views.inventory_transaction, name="inventory_transaction"),
    path("admin/appointments/add/", core_views.add_appointment, name="add_appointment"),

# 編輯和刪除功能頁面
path("admin/customers/edit/<int:customer_id>/", core_views.edit_customer, name="edit_customer"),
path("admin/customers/delete/<int:customer_id>/", core_views.delete_customer, name="delete_customer"),
path("admin/services/edit/<int:service_id>/", core_views.edit_service, name="edit_service"),
path("admin/services/delete/<int:service_id>/", core_views.delete_service, name="delete_service"),
path("admin/rooms/edit/<int:room_id>/", core_views.edit_room, name="edit_room"),
path("admin/rooms/delete/<int:room_id>/", core_views.delete_room, name="delete_room"),
path("admin/appointments/edit/<int:appointment_id>/", core_views.edit_appointment, name="edit_appointment"),
path("admin/appointments/delete/<int:appointment_id>/", core_views.delete_appointment, name="delete_appointment"),
    
    path("admin/", admin.site.urls),
    path("api/", include(router.urls)),
    path("api/auth/token/", TokenObtainPairView.as_view(), name="token_obtain_pair"),
    path("api/auth/token/refresh/", TokenRefreshView.as_view(), name="token_refresh"),
    path("api/slots/", multi_tenant_views.AppointmentViewSet.as_view({'get': 'available_slots'}), name="available_slots"),
    # 多租戶 API
    path("multi-tenant/", include("multi_tenant.urls")),
    
    # 原本在這裡的 include("line.urls") 已移至上方
    
    # 統一登入頁面
    path("login/", core_views.unified_login, name="unified_login"),
    
    # 業者登入頁面（保留用於向後兼容）
    path("company/<str:company_code>/login/", core_views.company_login, name="company_login"),
    path('line/staff-logout/', line_views.staff_logout, name='staff_logout'),
    path('line-bot/<str:company_code>/webhook/', line_views.line_webhook, name='line_webhook'),
    path("company/<str:company_code>/dashboard/", core_views.company_dashboard, name="company_dashboard"),
    path("company/logout/", core_views.company_logout, name="company_logout"),
    
    # 系統管理員登入（保留原有的 admin/ 路徑）
    path("admin/login/", auth_views.LoginView.as_view(template_name='registration/login.html'), name="admin_login"),
    
    # 管理層面前端 - 使用舊的 BeautyBook 系統
    path("admin-dashboard/", core_views.admin_dashboard, name="admin_dashboard"),
    path("admin-appointments/", core_views.admin_appointments, name="admin_appointments"),
    path("admin-customers/", core_views.admin_customers, name="admin_customers"),
    path("admin-inventory/", core_views.admin_inventory, name="admin_inventory"),
    path("admin-inventory-transfers/", core_views.admin_inventory_transfers, name="admin_inventory_transfers"),
    path("admin/inventory/transfer/add/", core_views.add_inventory_transfer, name="add_inventory_transfer"),
    path("admin/inventory/transfer/<int:transfer_id>/<str:action>/", core_views.process_inventory_transfer, name="process_inventory_transfer"),
    path("admin-services/", core_views.admin_services, name="admin_services"),
    path("admin-rooms/", core_views.admin_rooms, name="admin_rooms"),
    
    # 帶公司代碼的管理層面路由
    path("<str:company_code>/admin-dashboard/", core_views.admin_dashboard, name="company_admin_dashboard"),
    path("<str:company_code>/admin-appointments/", core_views.admin_appointments, name="company_admin_appointments"),
    path("<str:company_code>/admin-customers/", core_views.admin_customers, name="company_admin_customers"),
    path("<str:company_code>/admin-inventory/", core_views.admin_inventory, name="company_admin_inventory"),
    path("<str:company_code>/admin-inventory-transfers/", core_views.admin_inventory_transfers, name="company_admin_inventory_transfers"),
    path("<str:company_code>/admin/inventory/transfer/add/", core_views.add_inventory_transfer, name="company_add_inventory_transfer"),
    path("<str:company_code>/admin/inventory/transfer/<int:transfer_id>/<str:action>/", core_views.process_inventory_transfer, name="company_process_inventory_transfer"),
    path("<str:company_code>/admin-services/", core_views.admin_services, name="company_admin_services"),
    path("<str:company_code>/admin-rooms/", core_views.admin_rooms, name="company_admin_rooms"),
    
    # 帶公司代碼的預約操作
    path("<str:company_code>/admin/appointments/add/", core_views.add_appointment, name="company_add_appointment"),
    path("<str:company_code>/admin/appointments/edit/<int:appointment_id>/", core_views.edit_appointment, name="company_edit_appointment"),
    path("<str:company_code>/admin/appointments/delete/<int:appointment_id>/", core_views.delete_appointment, name="company_delete_appointment"),
    
    # 帶公司代碼的會員操作
    path("<str:company_code>/admin/customers/add/", core_views.add_customer, name="company_add_customer"),
    path("<str:company_code>/admin/customers/edit/<int:customer_id>/", core_views.edit_customer, name="company_edit_customer"),
    path("<str:company_code>/admin/customers/delete/<int:customer_id>/", core_views.delete_customer, name="company_delete_customer"),
    
    # 帶公司代碼的服務操作
    path("<str:company_code>/admin/services/add/", core_views.add_service, name="company_add_service"),
    path("<str:company_code>/admin/services/edit/<int:service_id>/", core_views.edit_service, name="company_edit_service"),
    path("<str:company_code>/admin/services/delete/<int:service_id>/", core_views.delete_service, name="company_delete_service"),
    
    # 帶公司代碼的房間操作
    path("<str:company_code>/admin/rooms/add/", core_views.add_room, name="company_add_room"),
    path("<str:company_code>/admin/rooms/edit/<int:room_id>/", core_views.edit_room, name="company_edit_room"),
    path("<str:company_code>/admin/rooms/delete/<int:room_id>/", core_views.delete_room, name="company_delete_room"),
    
    # 帶公司代碼的庫存操作
    path("<str:company_code>/admin/inventory/add/", core_views.add_inventory, name="company_add_inventory"),
    path("<str:company_code>/admin/inventory/edit/<int:inventory_item_id>/", core_views.edit_inventory, name="company_edit_inventory"),
    path("<str:company_code>/admin/inventory/toggle/<int:inventory_item_id>/", core_views.toggle_inventory, name="company_toggle_inventory"),
    path("<str:company_code>/admin/inventory/<int:inventory_item_id>/detail/", core_views.inventory_detail, name="company_inventory_detail"),
    path("<str:company_code>/admin/inventory/<int:inventory_item_id>/transaction/", core_views.inventory_transaction, name="company_inventory_transaction"),
    
    # 帶公司代碼的 LINE Bot 管理
    path("<str:company_code>/admin/line-bot/", line_views.line_bot_dashboard, name="company_line_bot_dashboard"),
    
    # 帶公司代碼的付款方式管理
    path("<str:company_code>/admin/payment-methods/", core_views.payment_methods_management, name="company_payment_methods_management"),
    path("<str:company_code>/admin/payment-methods/add/", core_views.add_payment_method, name="company_add_payment_method"),
    path("<str:company_code>/admin/payment-methods/edit/<int:payment_method_id>/", core_views.edit_payment_method, name="company_edit_payment_method"),
    path("<str:company_code>/admin/payment-methods/delete/<int:payment_method_id>/", core_views.delete_payment_method, name="company_delete_payment_method"),
    
    # 帶公司代碼的會員點數管理
    path("<str:company_code>/admin/member-points/add/<int:customer_id>/", core_views.add_member_points, name="company_add_member_points"),
    
    # 帶公司代碼的員工管理
    path("<str:company_code>/admin/staffs/", core_views.admin_staffs, name="company_admin_staffs"),
    path("<str:company_code>/admin/staffs/add/", core_views.add_staff, name="company_add_staff"),
    path("<str:company_code>/admin/staffs/edit/<int:staff_id>/", core_views.edit_staff, name="company_edit_staff"),
    path("<str:company_code>/admin/staffs/delete/<int:staff_id>/", core_views.delete_staff, name="company_delete_staff"),
    path("<str:company_code>/admin/permissions/", core_views.permission_management, name="company_permission_management"),
    path("<str:company_code>/admin/access-logs/", core_views.admin_access_logs, name="company_admin_access_logs"),
    
    # 帶公司代碼的分店管理 (僅公司負責人可見)
    path("<str:company_code>/admin/branches/", core_views.admin_branches, name="company_admin_branches"),
    path("<str:company_code>/admin/branches/add/", core_views.add_branch, name="company_add_branch"),
    path("<str:company_code>/admin/branches/edit/<int:branch_id>/", core_views.edit_branch, name="company_edit_branch"),
    path("<str:company_code>/admin/branches/delete/<int:branch_id>/", core_views.delete_branch, name="company_delete_branch"),
    
# 一般會員頁面
path("member-dashboard/", core_views.member_dashboard, name="member_dashboard"),
path("member-appointments/", core_views.member_appointments, name="member_appointments"),
path("member-profile/", core_views.member_profile, name="member_profile"),
path("member-points/", core_views.member_points, name="member_points"),

]


# 強制開放靜態檔案與媒體檔案服務（繞過 DEBUG=False 限制）
from django.urls import re_path
from django.views.static import serve
from django.contrib.staticfiles.urls import staticfiles_urlpatterns

urlpatterns += [
    re_path(r'^static/(?P<path>.*)$', serve, {'document_root': settings.STATIC_ROOT}),
    re_path(r'^media/(?P<path>.*)$', serve, {'document_root': settings.MEDIA_ROOT}),
]
urlpatterns += staticfiles_urlpatterns()

# 自訂錯誤處理器
handler404 = 'beautybook.urls.custom_404'
handler500 = 'beautybook.urls.custom_500'
handler403 = 'beautybook.urls.custom_403'

def custom_404(request, exception):
    """自訂 404 錯誤頁面"""
    return render(request, '404.html', {'home_url': get_smart_home_url(request)}, status=404)

def custom_500(request):
    """自訂 500 錯誤頁面"""
    try:
        home_url = get_smart_home_url(request)
    except:
        home_url = "/login/"
    return render(request, '500.html', {'home_url': home_url}, status=500)

def custom_403(request, exception):
    """自訂 403 錯誤頁面"""
    return render(request, '403.html', {'home_url': get_smart_home_url(request)}, status=403)
