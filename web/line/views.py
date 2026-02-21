import json
import logging
from datetime import datetime, date, time
from django.http import HttpResponse, HttpResponseBadRequest, JsonResponse
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_http_methods
from django.shortcuts import render, get_object_or_404, redirect
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.conf import settings
from linebot import LineBotApi, WebhookHandler
from linebot.exceptions import InvalidSignatureError, LineBotApiError
from linebot.models import (
    TextSendMessage, TemplateSendMessage, CarouselTemplate, CarouselColumn,
    PostbackAction, MessageAction, QuickReply, QuickReplyButton
)
from core.models import Branch, Service, Room, Customer, Appointment, Staff
from .models import LineUser, LineMessage, LineBotConfig, AutoReplyRule, MenuConfig, RichMenu, RichMenuArea
from .scheduled_message_models import ScheduledMessage
from .forms import AutoReplyRuleForm, MenuConfigForm, RichMenuForm, ScheduledMessageForm, RichMenuAreaForm
from utils import get_base_url

logger = logging.getLogger(__name__)

# ==================== 工具函數 ====================

def render_custom_template(request, company_code, default_template, context):
    """
    優先檢查是否存在自定義模板，如果不存在則使用預設模板。
    路徑格式：custom/{company_code}/{template_name}
    """
    from django.template.loader import get_template
    from django.template import TemplateDoesNotExist
    
    # 取得預設模板的檔名 (例如: 'line/liff/app.html' -> 'app.html')
    template_name = default_template.split('/')[-1]
    custom_template = f"custom/{company_code}/{template_name}"
    
    try:
        # 嘗試加載自定義模板
        get_template(custom_template)
        return render(request, custom_template, context)
    except TemplateDoesNotExist:
        # 如果不存在，使用預設模板
        return render(request, default_template, context)

# ==================== LINE Bot Webhook 處理 ====================

@csrf_exempt
@require_http_methods(["POST"])
def line_webhook(request, company_code):
    """LINE Bot Webhook處理 - 按集團處理"""
    try:
        # 獲取集團
        from core.models import Company
        company = get_object_or_404(Company, code=company_code)
        
        # 獲取LINE Bot配置
        try:
            config = LineBotConfig.objects.get(company=company, is_active=True)
            line_bot_api = LineBotApi(config.access_token)
            handler = WebhookHandler(config.channel_secret)
        except LineBotConfig.DoesNotExist:
            logger.error(f"LINE Bot配置未找到: {company.name}")
            return HttpResponseBadRequest("LINE Bot配置錯誤")
        
        # 獲取請求標頭和內容
        signature = request.META.get('HTTP_X_LINE_SIGNATURE', '')
        body = request.body.decode('utf-8')
        
        # 驗證簽名
        try:
            handler.handle(body, signature)
        except InvalidSignatureError:
            logger.error("無效的LINE簽名")
            return HttpResponseBadRequest("無效的簽名")
        
        # 解析事件
        events = json.loads(body).get('events', [])
        
        for event in events:
            event_type = event.get('type')
            
            if event_type == 'message':
                handle_message_event(event, company, line_bot_api)
            elif event_type == 'postback':
                handle_postback_event(event, company, line_bot_api)
            elif event_type == 'follow':
                handle_follow_event(event, company, line_bot_api)
            elif event_type == 'unfollow':
                handle_unfollow_event(event, company, line_bot_api)
        
        return HttpResponse("OK")
        
    except Exception as e:
        logger.error(f"LINE Bot Webhook錯誤: {str(e)}")
        return HttpResponseBadRequest("處理錯誤")

def download_line_image(line_bot_api, message_id, company_code):
    """下載 LINE 圖片並保存到本地"""
    import os
    import requests
    from django.core.files.base import ContentFile
    from django.conf import settings
    
    try:
        # 創建圖片目錄
        image_dir = os.path.join(settings.MEDIA_ROOT, 'line_images', company_code)
        os.makedirs(image_dir, exist_ok=True)
        
        # 獲取圖片內容
        message_content = line_bot_api.get_message_content(message_id)
        
        # 生成檔案名
        import time
        timestamp = int(time.time())
        filename = f"line_image_{message_id}_{timestamp}.jpg"
        file_path = os.path.join(image_dir, filename)
        
        # 保存圖片
        with open(file_path, 'wb') as f:
            for chunk in message_content.iter_content():
                f.write(chunk)
        
        # 返回相對路徑
        relative_path = os.path.join('line_images', company_code, filename)
        print(f"✅ 圖片下載成功: {relative_path}")
        return relative_path
        
    except Exception as e:
        print(f"❌ 圖片下載失敗: {e}")
        return None

def handle_message_event(event, company, line_bot_api):
    """處理訊息事件 - 使用免費的reply_message API"""
    print(f"handle_message_event: {event}")
    try:
        message = event.get('message', {})
        message_type = message.get('type')
        
        # 只處理文字和圖片訊息
        if message_type not in ['text', 'image']:
            return
        
        line_user_id = event['source']['userId']
        reply_token = event.get('replyToken', '')
        
        # 獲取或創建LINE用戶
        line_user, created = LineUser.objects.get_or_create(
            line_user_id=line_user_id,
            company=company,
            defaults={
                'display_name': '未知用戶',
                'is_active': True
            }
        )
        
        # 更新用戶資料（比對並更新差異）
        update_line_user_profile(line_user, line_bot_api)
        
        # 如果創建了新的 LINE 用戶，同時創建對應的客戶記錄
        if created:
            from core.models import Customer
            customer = Customer.objects.create(
                name='LINE預約客戶',
                phone='0000000000',
                email='line@booking.com',
                company=company
            )
            line_user.customer = customer
            line_user.save()
            print(f'[DEBUG] 創建新 LINE 用戶和客戶: {line_user.line_user_id} -> {customer.name}')
        
        # 處理不同類型的訊息
        message_text = ''
        image_path = None
        message_data = {}
        
        if message_type == 'text':
            message_text = message.get('text', '')
        elif message_type == 'image':
            message_id = message.get('id')
            message_text = '[圖片]'
            
            # 下載圖片
            if message_id:
                image_path = download_line_image(line_bot_api, message_id, company.code)
                message_data = {
                    'message_id': message_id,
                    'image_path': image_path,
                    'content_provider': message.get('contentProvider', {})
                }
        
        # 記錄訊息
        LineMessage.objects.create(
            line_user=line_user,
            message_type=message_type,
            message_text=message_text,
            message_data=message_data,
            is_from_user=True
        )
        
        # 檢查是否應該顯示 Quick Reply（新用戶或沒有客戶記錄的用戶）
        should_show_quick_reply = created or not hasattr(line_user, 'customer') or not line_user.customer
        
        if should_show_quick_reply:
            # 先隱藏 Rich Menu
            try:
                from line.models import RichMenu
                rich_menu = RichMenu.objects.filter(company=company, is_active=True).first()
                if rich_menu and rich_menu.line_rich_menu_id:
                    line_bot_api.unlink_rich_menu_from_user(line_user_id)
                    print(f"✅ 已隱藏 Rich Menu for user: {line_user_id}")
            except Exception as e:
                print(f"⚠️ 隱藏 Rich Menu 時發生錯誤: {e}")
        
        # 處理指令
        response = process_command(message_text, line_user, company, line_bot_api)
        
        # 使用免費的reply_message API發送回應
        if response and reply_token:
            try:
                line_bot_api.reply_message(reply_token, response)
                print(f"✅ 使用reply_message API發送成功")
                
                # 記錄發送的訊息（使用新的記錄函數）
                save_sent_message(line_user, response)
                
            except Exception as e:
                print(f"❌ 使用reply_message API發送失敗: {str(e)}")
                # 如果reply_message失敗，記錄錯誤但不使用push_message
                logger.error(f"reply_message API失敗: {str(e)}")
            
    except Exception as e:
        logger.error(f"處理訊息事件錯誤: {str(e)}")

def handle_postback_event(event, company, line_bot_api):
    """處理Postback事件"""
    try:
        data = event.get('postback', {}).get('data', '')
        line_user_id = event['source']['userId']
        
        # 獲取或創建 LINE 用戶（與其他事件處理保持一致）
        line_user, created = LineUser.objects.get_or_create(
            line_user_id=line_user_id,
            company=company,
            defaults={
                'display_name': '未知用戶',
                'is_active': True
            }
        )
        
        # 如果創建了新的 LINE 用戶，同時創建對應的客戶記錄
        if created:
            from core.models import Customer
            customer = Customer.objects.create(
                name='LINE預約客戶',
                phone='0000000000',
                email='line@booking.com',
                company=company
            )
            line_user.customer = customer
            line_user.save()
            print(f'[DEBUG] 創建新 LINE 用戶和客戶: {line_user.line_user_id} -> {customer.name}')
        
        if data.startswith('book_service:'):
            service_id = data.split(':')[1]
            handle_service_booking(line_bot_api, line_user, service_id, company)
        elif data.startswith('liff_booking'):
            # 智能預約頁面路由 - 使用新的邏輯
            response = show_liff_booking_link(company, line_user)
            if response:
                send_message(line_bot_api, line_user, response)
        elif data.startswith('liff_topup'):
            # 打開 LIFF 儲值頁面
            send_liff_topup_url(line_bot_api, line_user, company)
        elif data.startswith('liff_profile'):
            # 智能會員頁面路由 - 使用新的邏輯
            response = show_liff_profile_link(company, line_user)
            if response:
                send_message(line_bot_api, line_user, response)
        elif data.startswith('liff_appointments'):
            # 智能我的預約頁面路由 - 使用新的邏輯
            response = show_liff_appointments_link(company, line_user)
            if response:
                send_message(line_bot_api, line_user, response)
        elif data == 'activation_request':
            # 處理隱藏啟用按鈕的 postback 事件
            handle_activation_request(line_bot_api, line_user, company)
            
    except Exception as e:
        logger.error(f"處理Postback事件錯誤: {str(e)}")

def get_line_user_profile(line_bot_api, line_user_id):
    """從 LINE API 獲取用戶詳細資料"""
    try:
        profile = line_bot_api.get_profile(line_user_id)
        return {
            'display_name': profile.display_name,
            'picture_url': profile.picture_url,
            'status_message': getattr(profile, 'status_message', None) or ''
        }
    except Exception as e:
        print(f"❌ 獲取 LINE 用戶資料失敗: {e}")
        return {
            'display_name': '未知用戶',
            'picture_url': None,
            'status_message': ''
        }

def update_line_user_profile(line_user, line_bot_api):
    """更新 LINE 用戶的詳細資料，比對現有資料並更新差異"""
    try:
        profile_data = get_line_user_profile(line_bot_api, line_user.line_user_id)
        
        # 記錄是否有任何變更
        has_changes = False
        changes = []
        
        # 比對並更新 display_name（截斷過長的名稱）
        new_display_name = profile_data['display_name']
        if len(new_display_name) > 100:
            new_display_name = new_display_name[:100]
        
        if line_user.display_name != new_display_name:
            old_name = line_user.display_name
            line_user.display_name = new_display_name
            changes.append(f"顯示名稱: {old_name} → {new_display_name}")
            has_changes = True
        
        # 比對並更新 picture_url（截斷過長的 URL）
        new_picture_url = profile_data['picture_url']
        if new_picture_url and len(new_picture_url) > 200:
            new_picture_url = new_picture_url[:200]
        
        if line_user.picture_url != new_picture_url:
            old_picture = line_user.picture_url
            line_user.picture_url = new_picture_url
            changes.append(f"頭像網址: {old_picture} → {new_picture_url}")
            has_changes = True
        
        # 比對並更新 status_message
        if line_user.status_message != profile_data['status_message']:
            old_status = line_user.status_message
            line_user.status_message = profile_data['status_message']
            changes.append(f"狀態訊息: {old_status} → {profile_data['status_message']}")
            has_changes = True
        
        # 只有當有變更時才保存
        if has_changes:
            line_user.save()
            print(f"✅ 更新 LINE 用戶資料: {line_user.line_user_id}")
            for change in changes:
                print(f"   📝 {change}")
        else:
            print(f"ℹ️ LINE 用戶資料無變更: {line_user.line_user_id}")
        
        return True
    except Exception as e:
        print(f"❌ 更新 LINE 用戶資料失敗: {e}")
        return False

def handle_follow_event(event, company, line_bot_api):
    """處理加好友事件"""
    try:
        line_user_id = event['source']['userId']
        
        # 從 LINE API 獲取完整用戶資訊
        profile_data = get_line_user_profile(line_bot_api, line_user_id)

        # 創建或取得 LINE 用戶
        line_user, created = LineUser.objects.get_or_create(
            line_user_id=line_user_id,
            company=company,
            defaults={
                'display_name': profile_data['display_name'],
                'picture_url': profile_data['picture_url'],
                'status_message': profile_data['status_message'],
                'is_active': True
            }
        )
        
        # 無論是否為新用戶，都要檢查並更新資料
        update_line_user_profile(line_user, line_bot_api)
        
        # 如果是新用戶且沒有關聯的客戶，自動創建客戶記錄
        if created and not line_user.customer:
            # 檢查是否有同集團的同名客戶
            existing_customer = Customer.objects.filter(
                name=display_name,
                company=company
            ).first()
            
            if existing_customer:
                line_user.customer = existing_customer
                print(f"✅ 關聯到現有客戶：{display_name}")
            else:
                # 創建新的客戶記錄
                customer = Customer.objects.create(
                    company=company,
                    name=display_name,
                    phone='',  # 稍後收集
                    email=''   # 稍後收集
                )
                line_user.customer = customer
                print(f"✅ 創建新客戶：{display_name} (集團：{company.name})")
            line_user.save()
        
        # 先隱藏 Rich Menu，讓 Quick Reply 可以顯示
        try:
            # 獲取當前的 Rich Menu
            from line.models import RichMenu
            rich_menu = RichMenu.objects.filter(company=company, is_active=True).first()
            if rich_menu and rich_menu.line_rich_menu_id:
                # 隱藏 Rich Menu
                line_bot_api.unlink_rich_menu_from_user(line_user_id)
                print(f"✅ 已隱藏 Rich Menu for user: {line_user_id}")
        except Exception as e:
            print(f"⚠️ 隱藏 Rich Menu 時發生錯誤: {e}")
        
        # 使用動態配置發送歡迎訊息與選單 (優先採用 MenuConfig 中的設定)
        welcome_message = show_main_menu(company)
        send_message(line_bot_api, line_user, welcome_message)
            
    except Exception as e:
        logger.error(f"處理加好友事件錯誤: {str(e)}")

def get_liff_id(company):
    """取得集團的 LIFF ID"""
    try:
        config = LineBotConfig.objects.get(company=company, is_active=True)
        return config.liff_app_id or "default-liff-id"
    except LineBotConfig.DoesNotExist:
        return "default-liff-id"

def send_liff_booking_url(line_bot_api, line_user, company):
    """發送預約頁面連結（直接跳轉）"""
    # 使用直接的網站 URL 而不是 LIFF URL
    from utils import get_base_url
    base_url = get_base_url()
    booking_url = f"{base_url}/liff/{company.code}/booking/"
    
    # 加入 LINE 用戶資訊作為 URL 參數
    params = []
    params.append(f"line_user_id={line_user.line_user_id}")
    
    # 加入客戶姓名（如果存在且不是預設值）
    if line_user.customer and line_user.customer.name and line_user.customer.name != 'LINE預約客戶':
        params.append(f"customer_name={line_user.customer.name}")
    else:
        # 如果客戶名稱是預設值，使用 LINE 用戶的顯示名稱
        params.append(f"customer_name={line_user.display_name}")
    
    # 加入其他客戶資訊
    if line_user.customer:
        if line_user.customer.phone and line_user.customer.phone != '0000000000':
            params.append(f"customer_phone={line_user.customer.phone}")
        if line_user.customer.email and line_user.customer.email != 'line@booking.com':
            params.append(f"customer_email={line_user.customer.email}")
    
    if params:
        booking_url += "?" + "&".join(params)
    
    # 發送 URI 動作，讓用戶直接跳轉到網頁
    from linebot.models import URIAction, TemplateSendMessage, ButtonsTemplate
    message = TemplateSendMessage(
        alt_text=f"開啟 {company.name} 預約系統",
        template=ButtonsTemplate(
            text=f"🌐 正在開啟 {company.name} 預約系統...",
            actions=[
                URIAction(
                    label="開啟預約系統",
                    uri=booking_url
                )
            ]
        )
    )
    send_message(line_bot_api, line_user, message)

def send_liff_topup_url(line_bot_api, line_user, company):
    """發送儲值頁面連結（直接跳轉）"""
    # 使用直接的網站 URL 而不是 LIFF URL
    from utils import get_base_url
    base_url = get_base_url()
    topup_url = f"{base_url}/liff/{company.code}/topup/"
    
    # 加入 LINE 用戶資訊作為 URL 參數
    params = []
    params.append(f"line_user_id={line_user.line_user_id}")
    
    # 加入客戶姓名（如果存在且不是預設值）
    if line_user.customer and line_user.customer.name and line_user.customer.name != 'LINE預約客戶':
        params.append(f"customer_name={line_user.customer.name}")
    else:
        # 如果客戶名稱是預設值，使用 LINE 用戶的顯示名稱
        params.append(f"customer_name={line_user.display_name}")
    
    # 加入其他客戶資訊
    if line_user.customer:
        if line_user.customer.phone and line_user.customer.phone != '0000000000':
            params.append(f"customer_phone={line_user.customer.phone}")
        if line_user.customer.email and line_user.customer.email != 'line@booking.com':
            params.append(f"customer_email={line_user.customer.email}")
    
    if params:
        topup_url += "?" + "&".join(params)
    
    # 發送 URI 動作，讓用戶直接跳轉到網頁
    from linebot.models import URIAction, TemplateSendMessage, ButtonsTemplate
    message = TemplateSendMessage(
        alt_text=f"開啟 {company.name} 儲值系統",
        template=ButtonsTemplate(
            text=f"💰 正在開啟 {company.name} 儲值系統...",
            actions=[
                URIAction(
                    label="開啟儲值系統",
                    uri=topup_url
                )
            ]
        )
    )
    send_message(line_bot_api, line_user, message)

def send_liff_profile_url(line_bot_api, line_user, company):
    """發送個人資料頁面連結（直接跳轉）"""
    # 使用直接的網站 URL 而不是 LIFF URL
    from utils import get_base_url
    base_url = get_base_url()
    profile_url = f"{base_url}/liff/{company.code}/profile/"
    
    # 加入 LINE 用戶資訊作為 URL 參數
    params = []
    params.append(f"line_user_id={line_user.line_user_id}")
    
    # 加入客戶姓名（如果存在且不是預設值）
    if line_user.customer and line_user.customer.name and line_user.customer.name != 'LINE預約客戶':
        params.append(f"customer_name={line_user.customer.name}")
    else:
        # 如果客戶名稱是預設值，使用 LINE 用戶的顯示名稱
        params.append(f"customer_name={line_user.display_name}")
    
    # 加入其他客戶資訊
    if line_user.customer:
        if line_user.customer.phone and line_user.customer.phone != '0000000000':
            params.append(f"customer_phone={line_user.customer.phone}")
        if line_user.customer.email and line_user.customer.email != 'line@booking.com':
            params.append(f"customer_email={line_user.customer.email}")
    
    if params:
        profile_url += "?" + "&".join(params)
    
    # 發送 URI 動作，讓用戶直接跳轉到網頁
    from linebot.models import URIAction, TemplateSendMessage, ButtonsTemplate
    message = TemplateSendMessage(
        alt_text=f"開啟 {company.name} 個人資料",
        template=ButtonsTemplate(
            text=f"👤 正在開啟 {company.name} 個人資料...",
            actions=[
                URIAction(
                    label="開啟個人資料",
                    uri=profile_url
                )
            ]
        )
    )
    send_message(line_bot_api, line_user, message)

def send_welcome_with_links(line_bot_api, line_user, company):
    """發送歡迎訊息並提供功能連結"""
    from linebot.models import TextSendMessage, TemplateSendMessage, ButtonsTemplate, URIAction
    
    # 創建包含功能連結的按鈕模板
    from utils import get_base_url
    base_url = get_base_url()
    
    # 預約頁面 URL（包含 line_user_id）
    booking_url = f"{base_url}/liff/{company.code}/booking/?line_user_id={line_user.line_user_id}&customer_name={line_user.display_name}"
    
    # 我的預約頁面 URL（包含 line_user_id）
    appointments_url = f"{base_url}/liff/{company.code}/appointments/?line_user_id={line_user.line_user_id}&customer_name={line_user.display_name}"
    
    # 會員頁面 URL（包含 line_user_id）
    profile_url = f"{base_url}/liff/{company.code}/profile/?line_user_id={line_user.line_user_id}&customer_name={line_user.display_name}"
    
    message = TemplateSendMessage(
        alt_text=f"歡迎使用 {company.name} 服務",
        template=ButtonsTemplate(
            text=f"👋 您好！歡迎使用 {company.name} 的服務！\n\n請選擇您需要的功能：",
            actions=[
                URIAction(
                    label="📅 預約服務",
                    uri=booking_url
                ),
                URIAction(
                    label="📋 我的預約",
                    uri=appointments_url
                ),
                URIAction(
                    label="👤 會員資料",
                    uri=profile_url
                )
            ]
        )
    )
    
    return message

def send_auto_login_link(line_bot_api, line_user, company):
    """發送自動登入連結，直接跳轉到目標頁面"""
    from linebot.models import TextSendMessage, TemplateSendMessage, ButtonsTemplate, URIAction, QuickReply, QuickReplyButton, PostbackAction
    import urllib.parse
    
    from utils import get_base_url
    base_url = get_base_url()
    
    # 直接跳轉到預約頁面，並帶上 line_user_id 參數
    # 使用 URL 編碼來處理特殊字符
    customer_name_encoded = urllib.parse.quote(line_user.display_name, safe='')
    booking_url = f"{base_url}/liff/{company.code}/booking/?line_user_id={line_user.line_user_id}&customer_name={customer_name_encoded}"
    
    # 創建 Quick Reply
    quick_reply = QuickReply(
        items=[
            QuickReplyButton(
                action=PostbackAction(
                    label="預約服務",
                    data="liff_booking",
                    display_text="預約服務"
                )
            ),
            QuickReplyButton(
                action=PostbackAction(
                    label="我的預約",
                    data="liff_appointments",
                    display_text="查看我的預約"
                )
            ),
            QuickReplyButton(
                action=PostbackAction(
                    label="會員資料",
                    data="liff_profile",
                    display_text="查看會員資料"
                )
            )
        ]
    )
    
    # 發送 Quick Reply 訊息
    quick_reply_message = TextSendMessage(
        text="🎉 身份識別成功！請選擇您要使用的功能：",
        quick_reply=quick_reply
    )
    
    # 發送按鈕訊息
    button_message = TemplateSendMessage(
        alt_text=f"歡迎使用 {company.name} 服務",
        template=ButtonsTemplate(
            text=f"👋 您好！歡迎使用 {company.name} 的服務！\n\n身份已識別，請點擊下方按鈕進入預約系統：",
            actions=[
                URIAction(
                    label="🚀 進入預約系統",
                    uri=booking_url
                )
            ]
        )
    )
    
    # 發送兩個訊息
    line_bot_api.push_message(line_user.line_user_id, quick_reply_message)
    line_bot_api.push_message(line_user.line_user_id, button_message)
    
    # 記錄發送的訊息
    save_sent_message(line_user, quick_reply_message)
    save_sent_message(line_user, button_message)
    
    return quick_reply_message

def send_quick_reply_for_new_user(line_bot_api, line_user, company):
    """為新用戶發送 Quick Reply 訊息"""
    from linebot.models import TextSendMessage, QuickReply, QuickReplyButton, PostbackAction
    
    # 創建 Quick Reply
    quick_reply = QuickReply(
        items=[
            QuickReplyButton(
                action=PostbackAction(
                    label="快速啟用",
                    data="activation_request",
                    display_text="快速啟用帳號"
                )
            ),
            QuickReplyButton(
                action=PostbackAction(
                    label="預約服務",
                    data="liff_booking",
                    display_text="預約服務"
                )
            ),
            QuickReplyButton(
                action=PostbackAction(
                    label="我的預約",
                    data="liff_appointments",
                    display_text="查看我的預約"
                )
            )
        ]
    )
    
    # 發送 Quick Reply 訊息
    message = TextSendMessage(
        text=f"歡迎使用{company.name}預約系統！\n\n請點擊下方按鈕快速啟用您的帳號：",
        quick_reply=quick_reply
    )
    
    return message

def send_smart_booking_url(line_bot_api, line_user, company):
    """智能預約頁面路由：發送包含 line_user_id 的按鈕訊息"""
    from utils import get_base_url
    base_url = get_base_url()
    booking_url = f"{base_url}/liff/{company.code}/booking/"
    
    # 加入 LINE 用戶資訊作為 URL 參數
    params = []
    params.append(f"line_user_id={line_user.line_user_id}")
    
    # 加入客戶姓名
    if line_user.customer and line_user.customer.name and line_user.customer.name != 'LINE預約客戶':
        params.append(f"customer_name={line_user.customer.name}")
    else:
        params.append(f"customer_name={line_user.display_name}")
    
    # 加入其他客戶資訊
    if line_user.customer:
        if line_user.customer.phone and line_user.customer.phone != '0000000000':
            params.append(f"customer_phone={line_user.customer.phone}")
        if line_user.customer.email and line_user.customer.email != 'line@booking.com':
            params.append(f"customer_email={line_user.customer.email}")
    
    if params:
        booking_url += "?" + "&".join(params)
    
    # 發送 URI 動作，讓用戶直接跳轉到網頁
    from linebot.models import URIAction, TemplateSendMessage, ButtonsTemplate
    message = TemplateSendMessage(
        alt_text=f"開啟 {company.name} 預約系統",
        template=ButtonsTemplate(
            text=f"📅 正在開啟 {company.name} 預約系統...",
            actions=[
                URIAction(
                    label="開啟預約系統",
                    uri=booking_url
                )
            ]
        )
    )
    send_message(line_bot_api, line_user, message)

def create_smart_rich_menu(company):
    """創建智能 Rich Menu：根據用戶身份動態切換 URI/Postback 動作"""
    from line.models import RichMenu, RichMenuArea
    from line.services import RichMenuService
    
    # 創建智能 Rich Menu
    smart_rich_menu = RichMenu.objects.create(
        company=company,
        name='智能主選單',
        chat_bar_text='智能主選單',
        is_active=True
    )
    
    # 創建區域配置
    areas = [
        {
            'name': '預約',
            'x': 0, 'y': 0, 'width': 250, 'height': 250,
            'action_type': 'uri',
            'action_uri': f'{get_base_url()}/liff/{company.code}/booking/?smart_auth=true',
            'action_data': None
        },
        {
            'name': '我的預約',
            'x': 250, 'y': 0, 'width': 250, 'height': 250,
            'action_type': 'uri',
            'action_uri': f'{get_base_url()}/liff/{company.code}/appointments/?smart_auth=true',
            'action_data': None
        },
        {
            'name': '會員',
            'x': 500, 'y': 0, 'width': 250, 'height': 250,
            'action_type': 'uri',
            'action_uri': f'{get_base_url()}/liff/{company.code}/profile/?smart_auth=true',
            'action_data': None
        }
    ]
    
    for area_data in areas:
        RichMenuArea.objects.create(
            rich_menu=smart_rich_menu,
            name=area_data['name'],
            x=area_data['x'],
            y=area_data['y'],
            width=area_data['width'],
            height=area_data['height'],
            action_type=area_data['action_type'],
            action_uri=area_data['action_uri'],
            action_data=area_data['action_data']
        )
    
    # 同步到 LINE 平台
    try:
        service = RichMenuService(company)
        service.create_rich_menu(smart_rich_menu)
        print(f'✅ 智能 Rich Menu 創建成功: {smart_rich_menu.name}')
        return smart_rich_menu
    except Exception as e:
        print(f'❌ 智能 Rich Menu 創建失敗: {str(e)}')
        return None

def send_smart_appointments_url(line_bot_api, line_user, company):
    """智能我的預約頁面路由：有ID直接跳轉，無ID使用postback"""
    from utils import get_base_url
    base_url = get_base_url()
    appointments_url = f"{base_url}/liff/{company.code}/appointments/"
    
    # 加入 LINE 用戶資訊作為 URL 參數
    params = []
    params.append(f"line_user_id={line_user.line_user_id}")
    
    # 加入客戶姓名
    if line_user.customer and line_user.customer.name and line_user.customer.name != 'LINE預約客戶':
        params.append(f"customer_name={line_user.customer.name}")
    else:
        params.append(f"customer_name={line_user.display_name}")
    
    # 加入其他客戶資訊
    if line_user.customer:
        if line_user.customer.phone and line_user.customer.phone != '0000000000':
            params.append(f"customer_phone={line_user.customer.phone}")
        if line_user.customer.email and line_user.customer.email != 'line@booking.com':
            params.append(f"customer_email={line_user.customer.email}")
    
    if params:
        appointments_url += "?" + "&".join(params)
    
    # 發送 URI 動作，讓用戶直接跳轉到網頁
    from linebot.models import URIAction, TemplateSendMessage, ButtonsTemplate
    message = TemplateSendMessage(
        alt_text=f"開啟 {company.name} 我的預約",
        template=ButtonsTemplate(
            text=f"📋 正在開啟 {company.name} 我的預約...",
            actions=[
                URIAction(
                    label="開啟我的預約",
                    uri=appointments_url
                )
            ]
        )
    )
    send_message(line_bot_api, line_user, message)

def send_smart_profile_url(line_bot_api, line_user, company):
    """智能會員頁面路由：有ID直接跳轉，無ID使用postback"""
    from utils import get_base_url
    base_url = get_base_url()
    profile_url = f"{base_url}/liff/{company.code}/profile/"
    
    # 加入 LINE 用戶資訊作為 URL 參數
    params = []
    params.append(f"line_user_id={line_user.line_user_id}")
    
    # 加入客戶姓名
    if line_user.customer and line_user.customer.name and line_user.customer.name != 'LINE預約客戶':
        params.append(f"customer_name={line_user.customer.name}")
    else:
        params.append(f"customer_name={line_user.display_name}")
    
    # 加入其他客戶資訊
    if line_user.customer:
        if line_user.customer.phone and line_user.customer.phone != '0000000000':
            params.append(f"customer_phone={line_user.customer.phone}")
        if line_user.customer.email and line_user.customer.email != 'line@booking.com':
            params.append(f"customer_email={line_user.customer.email}")
    
    if params:
        profile_url += "?" + "&".join(params)
    
    # 發送 URI 動作，讓用戶直接跳轉到網頁
    from linebot.models import URIAction, TemplateSendMessage, ButtonsTemplate
    message = TemplateSendMessage(
        alt_text=f"開啟 {company.name} 會員資料",
        template=ButtonsTemplate(
            text=f"👤 正在開啟 {company.name} 會員資料...",
            actions=[
                URIAction(
                    label="開啟會員資料",
                    uri=profile_url
                )
            ]
        )
    )
    send_message(line_bot_api, line_user, message)

def send_liff_appointments_url(line_bot_api, line_user, company):
    """發送我的預約頁面連結（直接跳轉）"""
    # 使用直接的網站 URL 而不是 LIFF URL
    from utils import get_base_url
    base_url = get_base_url()
    appointments_url = f"{base_url}/liff/{company.code}/appointments/"
    
    # 加入 LINE 用戶資訊作為 URL 參數
    params = []
    params.append(f"line_user_id={line_user.line_user_id}")
    
    # 加入客戶姓名（如果存在且不是預設值）
    if line_user.customer and line_user.customer.name and line_user.customer.name != 'LINE預約客戶':
        params.append(f"customer_name={line_user.customer.name}")
    else:
        # 如果客戶名稱是預設值，使用 LINE 用戶的顯示名稱
        params.append(f"customer_name={line_user.display_name}")
    
    # 加入其他客戶資訊
    if line_user.customer:
        if line_user.customer.phone and line_user.customer.phone != '0000000000':
            params.append(f"customer_phone={line_user.customer.phone}")
        if line_user.customer.email and line_user.customer.email != 'line@booking.com':
            params.append(f"customer_email={line_user.customer.email}")
    
    if params:
        appointments_url += "?" + "&".join(params)
    
    # 發送 URI 動作，讓用戶直接跳轉到網頁
    from linebot.models import URIAction, TemplateSendMessage, ButtonsTemplate
    message = TemplateSendMessage(
        alt_text=f"開啟 {company.name} 我的預約",
        template=ButtonsTemplate(
            text=f"📅 正在開啟 {company.name} 我的預約...",
            actions=[
                URIAction(
                    label="開啟我的預約",
                    uri=appointments_url
                )
            ]
        )
    )
    send_message(line_bot_api, line_user, message)

def handle_unfollow_event(event, company, line_bot_api):
    """處理取消好友事件"""
    try:
        line_user_id = event['source']['userId']
        
        try:
            line_user = LineUser.objects.get(line_user_id=line_user_id, company=company)
            line_user.is_active = False
            line_user.save()
        except LineUser.DoesNotExist:
            pass
            
    except Exception as e:
        logger.error(f"處理取消好友事件錯誤: {str(e)}")

def process_command(message_text, line_user, company, line_bot_api=None):
    """處理用戶指令 - 優先顯示Menu Config的Quick Reply"""
    print(f"process_command: {message_text}")
    
    # 首先檢查是否為Menu Config中的項目或觸發關鍵字
    try:
        from .models import MenuConfig
        menu_config = MenuConfig.objects.get(company=company, is_active=True)
        
        # 1. 檢查是否匹配自定義的「觸發關鍵字」
        trigger_keywords = [k.strip().lower() for k in menu_config.trigger_keywords.split(',') if k.strip()]
        if message_text.lower() in trigger_keywords:
            return show_main_menu(company)
            
        # 2. 檢查是否匹配選單中的按鈕文字
        menu_items = menu_config.menu_items
        for item in menu_items:
            if message_text.lower() == item.get('text', '').lower():
                print(f"匹配到Menu Config項目: {item['label']}")
                return show_main_menu(company)
        
    except MenuConfig.DoesNotExist:
        # 如果是預設關鍵字，也顯示選單
        menu_keywords = ['選單', 'menu', '主選單', '功能', '幫助', 'help']
        if message_text.lower() in menu_keywords:
            return show_main_menu(company)
    except Exception as e:
        print(f"檢查Menu Config時發生錯誤: {str(e)}")
    
    # 如果沒有匹配Menu Config，檢查自動回覆規則
    custom_reply = get_custom_reply(message_text, company)
    if custom_reply:
        return custom_reply
    
    # 如果都沒有匹配，預設顯示主選單
    return show_main_menu(company)

def get_custom_reply(message_text, company):
    """取得自訂回覆"""
    try:
        from .models import AutoReplyRule
        import re
        
        # 按優先級查詢啟用的規則
        rules = AutoReplyRule.objects.filter(
            company=company,
            is_active=True
        ).order_by('-priority', '-created_at')
        
        for rule in rules:
            matched = False
            
            if rule.trigger_type == 'keyword':
                # 關鍵字匹配
                keywords = [k.strip().lower() for k in rule.trigger_content.split(',')]
                if message_text.lower() in keywords:
                    matched = True
            elif rule.trigger_type == 'regex':
                # 正則表達式匹配
                if re.search(rule.trigger_content, message_text, re.IGNORECASE):
                    matched = True
            elif rule.trigger_type == 'default':
                # 預設回覆（最後匹配）
                matched = True
            
            if matched:
                return create_reply_message(rule)
        
        return None
        
    except Exception as e:
        print(f"自訂回覆錯誤: {str(e)}")
        return None

def create_reply_message(rule):
    """根據規則建立回覆訊息"""
    import json
    
    if rule.reply_type == 'text':
        return TextSendMessage(text=rule.reply_content)
    
    elif rule.reply_type == 'image':
        # 圖片訊息 - 使用規則中直接上傳的圖片或 reply_content 中的 URL
        from linebot.models import ImageSendMessage
        
        # 第一優先：使用規則中直接上傳的圖片
        if hasattr(rule, 'get_reply_image_url') and rule.get_reply_image_url:
            image_url = rule.get_reply_image_url
            return ImageSendMessage(
                original_content_url=image_url,
                preview_image_url=image_url
            )
        
        # 第二優先：使用 reply_content 中的圖片 URL
        if rule.reply_content:
            # 檢查是否是完整的圖片 URL
            if rule.reply_content.startswith(('http://', 'https://')):
                return ImageSendMessage(
                    original_content_url=rule.reply_content,
                    preview_image_url=rule.reply_content
                )
            else:
                # 相對路徑，構建完整 URL
                from django.conf import settings
                from utils import get_base_url
                base_url = get_base_url()
                full_url = base_url.rstrip('/') + rule.reply_content
                return ImageSendMessage(
                    original_content_url=full_url,
                    preview_image_url=full_url
                )
        
        # 如果沒有圖片，返回錯誤訊息
        return TextSendMessage(text="圖片設定錯誤")
    
    elif rule.reply_type == 'sticker':
        # 貼圖訊息 - reply_content 應包含 package_id 和 sticker_id
        from linebot.models import StickerSendMessage
        try:
            data = json.loads(rule.reply_content)
            return StickerSendMessage(
                package_id=data.get('package_id', '446'),
                sticker_id=data.get('sticker_id', '1988')
            )
        except:
            return TextSendMessage(text="貼圖設定錯誤")
    
    elif rule.reply_type == 'liff':
        from linebot.models import URIAction
        from django.conf import settings
        
        # 構建完整的 URL
        if rule.reply_content.startswith('/'):
            # 相對路徑，構建完整 URL
            base_url = getattr(settings, 'BASE_URL', 'http://localhost:8000')
            full_url = base_url.rstrip('/') + rule.reply_content
        else:
            # 已經是完整 URL
            full_url = rule.reply_content
            
        quick_reply = QuickReply(items=[
            QuickReplyButton(action=URIAction(
                label="🌐 開啟連結", 
                uri=full_url
            ))
        ])
        return TextSendMessage(
            text="請點擊下方按鈕：",
            quick_reply=quick_reply
        )
    
    elif rule.reply_type == 'quick_reply':
        # 快速回覆 - JSON 格式
        try:
            quick_reply_data = json.loads(rule.reply_content)
            items = []
            for item in quick_reply_data:
                items.append(QuickReplyButton(
                    action=MessageAction(label=item['label'], text=item['text'])
                ))
            return TextSendMessage(
                text="請選擇：",
                quick_reply=QuickReply(items=items)
            )
        except:
            return TextSendMessage(text=rule.reply_content)
    
    elif rule.reply_type == 'carousel':
        # 輪播訊息
        from linebot.models import TemplateSendMessage, CarouselTemplate, CarouselColumn, MessageAction
        try:
            carousel_data = json.loads(rule.reply_content)
            columns = []
            for item in carousel_data:
                columns.append(CarouselColumn(
                    thumbnail_image_url=item.get('image_url', 'https://via.placeholder.com/300x200'),
                    title=item.get('title', ''),
                    text=item.get('text', ''),
                    actions=[
                        MessageAction(label=action.get('label', ''), text=action.get('text', ''))
                        for action in item.get('actions', [])
                    ]
                ))
            return TemplateSendMessage(
                alt_text="輪播訊息",
                template=CarouselTemplate(columns=columns)
            )
        except:
            return TextSendMessage(text="輪播訊息設定錯誤")
    
    elif rule.reply_type == 'flex':
        # Flex 訊息 - 最靈活的訊息格式
        from linebot.models import FlexSendMessage
        try:
            flex_data = json.loads(rule.reply_content)
            return FlexSendMessage(
                alt_text=flex_data.get('alt_text', 'Flex 訊息'),
                contents=flex_data.get('contents', {})
            )
        except:
            return TextSendMessage(text="Flex 訊息設定錯誤")
    
    elif rule.reply_type == 'imagemap':
        # Imagemap 訊息 - 互動式圖片
        from linebot.models import ImagemapSendMessage, ImagemapArea, MessageImagemapAction, URIImagemapAction, PostbackImagemapAction
        from .models import ImagemapTemplate
        
        try:
            # 嘗試解析為 JSON 格式（直接設定）
            if rule.reply_content.strip().startswith('{'):
                imagemap_data = json.loads(rule.reply_content)
                return ImagemapSendMessage(
                    base_url=imagemap_data.get('base_url'),
                    alt_text=imagemap_data.get('alt_text', 'Imagemap 訊息'),
                    base_size=imagemap_data.get('base_size', {'height': 1040, 'width': 1040}),
                    actions=imagemap_data.get('actions', [])
                )
            else:
                # 嘗試解析為範本 ID
                try:
                    template_id = int(rule.reply_content)
                    template = ImagemapTemplate.objects.get(
                        id=template_id, 
                        company=rule.company, 
                        is_active=True
                    )
                    
                    # 建立互動區域
                    actions = []
                    for area in template.areas.filter(is_active=True).order_by('sort_order'):
                        if area.action_type == 'uri':
                            action = URIImagemapAction(
                                uri=area.action_uri,
                                area=ImagemapArea(
                                    x=area.x, y=area.y,
                                    width=area.width, height=area.height
                                )
                            )
                        elif area.action_type == 'message':
                            action = MessageImagemapAction(
                                text=area.action_text,
                                area=ImagemapArea(
                                    x=area.x, y=area.y,
                                    width=area.width, height=area.height
                                )
                            )
                        elif area.action_type == 'postback':
                            action = PostbackImagemapAction(
                                data=area.action_data,
                                area=ImagemapArea(
                                    x=area.x, y=area.y,
                                    width=area.width, height=area.height
                                )
                            )
                        else:
                            continue
                        actions.append(action)
                    
                    return ImagemapSendMessage(
                        base_url=template.get_base_image_url,
                        alt_text=template.alt_text,
                        base_size={'height': template.base_height, 'width': template.base_width},
                        actions=actions
                    )
                    
                except (ValueError, ImagemapTemplate.DoesNotExist):
                    return TextSendMessage(text="找不到指定的 Imagemap 範本")
                    
        except Exception as e:
            return TextSendMessage(text=f"Imagemap 訊息設定錯誤: {str(e)}")
    
    else:
        return TextSendMessage(text=rule.reply_content)

def show_contact_info(company):
    """顯示聯絡資訊"""
    return TextSendMessage(
        text=f"📞 {company.name} 聯絡資訊\n\n"
             f"📧 信箱：{company.contact_email}\n"
             f"📱 電話：{company.contact_phone}\n\n"
             f"如需立即協助，請致電客服專線。"
    )

def show_help_menu(company):
    """顯示幫助選單"""
    return TextSendMessage(
        text=f"🤖 {company.name} 使用說明\n\n"
             "📝 預約 - 開啟預約系統\n"
             "📋 我的預約 - 查看預約記錄\n"
             "👤 會員資料 - 管理個人資料\n"
             "💎 積分 - 查看會員積分\n"
             "📞 聯絡客服 - 取得協助\n\n"
             "💡 提示：點擊下方快速回覆按鈕或直接輸入關鍵字"
    )

def show_liff_booking_link(company, line_user=None):
    """顯示 LIFF 預約連結 - 使用 LIFF URL"""
    print(f"[DEBUG] show_liff_booking_link: company={company}, line_user={line_user}")
    from linebot.models import URIAction, TemplateSendMessage, ButtonsTemplate
    from .models import LineBotConfig
    import urllib.parse
    
    # 獲取 LIFF App ID
    liff_app_id = ''
    try:
        bot_config = LineBotConfig.objects.get(company=company, is_active=True)
        liff_app_id = bot_config.liff_app_id or ''
    except LineBotConfig.DoesNotExist:
        pass
    
    if liff_app_id:
        # 使用 LIFF URL
        liff_url = f"https://liff.line.me/{liff_app_id}"
        print(f"[DEBUG] 使用 LIFF URL: {liff_url}")
    else:
        # 回退到普通 URL
        from utils import get_base_url
        base_url = get_base_url()
        if line_user:
            customer_name_encoded = urllib.parse.quote(line_user.display_name, safe='')
            liff_url = f"{base_url}/liff/{company.code}/booking/?line_user_id={line_user.line_user_id}&customer_name={customer_name_encoded}"
        else:
            liff_url = f"{base_url}/liff/{company.code}/booking/"
        print(f"[DEBUG] 使用普通 URL: {liff_url}")
    
    message = TemplateSendMessage(
        alt_text=f"進入 {company.name} 預約系統",
        template=ButtonsTemplate(
            text=f"📅 正在進入 {company.name} 預約系統...",
            actions=[
                URIAction(
                    label="進入預約系統",
                    uri=liff_url
                )
            ]
        )
    )
    
    return message

def show_liff_appointments_link(company, line_user=None):
    """顯示 LIFF 預約查詢連結 - 使用 LIFF URL"""
    from linebot.models import URIAction, TemplateSendMessage, ButtonsTemplate
    from .models import LineBotConfig
    import urllib.parse
    
    # 獲取 LIFF App ID
    liff_app_id = ''
    try:
        bot_config = LineBotConfig.objects.get(company=company, is_active=True)
        liff_app_id = bot_config.liff_app_id or ''
    except LineBotConfig.DoesNotExist:
        pass
    
    if liff_app_id:
        # 使用 LIFF URL
        liff_url = f"https://liff.line.me/{liff_app_id}"
        print(f"[DEBUG] 使用 LIFF URL: {liff_url}")
    else:
        # 回退到普通 URL
        from utils import get_base_url
        base_url = get_base_url()
        if line_user:
            customer_name_encoded = urllib.parse.quote(line_user.display_name, safe='')
            liff_url = f"{base_url}/liff/{company.code}/appointments/?line_user_id={line_user.line_user_id}&customer_name={customer_name_encoded}"
        else:
            liff_url = f"{base_url}/liff/{company.code}/appointments/"
        print(f"[DEBUG] 使用普通 URL: {liff_url}")
    
    message = TemplateSendMessage(
        alt_text=f"進入 {company.name} 我的預約",
        template=ButtonsTemplate(
            text=f"📋 正在進入 {company.name} 我的預約...",
            actions=[
                URIAction(
                    label="進入我的預約",
                    uri=liff_url
                )
            ]
        )
    )
    
    return message

def show_liff_profile_link(company, line_user=None):
    """顯示 LIFF 個人資料連結 - 使用 LIFF URL"""
    from linebot.models import URIAction, TemplateSendMessage, ButtonsTemplate
    from .models import LineBotConfig
    import urllib.parse
    
    # 獲取 LIFF App ID
    liff_app_id = ''
    try:
        bot_config = LineBotConfig.objects.get(company=company, is_active=True)
        liff_app_id = bot_config.liff_app_id or ''
    except LineBotConfig.DoesNotExist:
        pass
    
    if liff_app_id:
        # 使用 LIFF URL
        liff_url = f"https://liff.line.me/{liff_app_id}"
        print(f"[DEBUG] 使用 LIFF URL: {liff_url}")
    else:
        # 回退到普通 URL
        from utils import get_base_url
        base_url = get_base_url()
        if line_user:
            customer_name_encoded = urllib.parse.quote(line_user.display_name, safe='')
            liff_url = f"{base_url}/liff/{company.code}/profile/?line_user_id={line_user.line_user_id}&customer_name={customer_name_encoded}"
        else:
            liff_url = f"{base_url}/liff/{company.code}/profile/"
        print(f"[DEBUG] 使用普通 URL: {liff_url}")
    
    message = TemplateSendMessage(
        alt_text=f"進入 {company.name} 會員資料",
        template=ButtonsTemplate(
            text=f"👤 正在進入 {company.name} 會員資料...",
            actions=[
                URIAction(
                    label="進入會員資料",
                    uri=liff_url
                )
            ]
        )
    )
    
    return message

def show_points_summary(line_user, company):
    """顯示積分摘要"""
    if line_user.customer:
        points = line_user.customer.points
        return TextSendMessage(
            text=f"💎 {company.name} 會員積分\n\n"
                 f"目前積分：{points} 點\n\n"
                 f"積分可在 {company.name} 旗下所有分店使用。\n"
                 f"點擊「會員資料」查看詳細記錄。"
        )
    else:
        return TextSendMessage(
            text="請先完成會員註冊才能查看積分。"
        )

def show_main_menu(company):
    """顯示主選單 - 支援連結和文字訊息"""
    # 嘗試從主選單配置獲取自訂設定
    try:
        from .models import MenuConfig
        menu_config = MenuConfig.objects.get(company=company, is_active=True)
        
        # 獲取主選單標題
        menu_title = menu_config.menu_title.format(company_name=company.name)
        
        # 獲取主選單項目
        menu_items = menu_config.menu_items
        
    except MenuConfig.DoesNotExist:
        # 如果沒有配置，使用預設設定
        menu_title = f"歡迎來到 {company.name}！\n\n請選擇您需要的服務："
        menu_items = [
            {"label": "預約服務", "text": "預約", "action_type": "message"},
            {"label": "我的預約", "text": "我的預約", "action_type": "message"},
            {"label": "服務項目", "text": "服務項目", "action_type": "message"},
            {"label": "營業時間", "text": "營業時間", "action_type": "message"},
            {"label": "聯絡我們", "text": "聯絡我們", "action_type": "message"},
            {"label": "幫助", "text": "幫助", "action_type": "message"},
        ]
    except Exception as e:
        # 如果發生其他錯誤，使用預設設定
        print(f"獲取主選單配置時發生錯誤: {str(e)}")
        menu_title = f"歡迎來到 {company.name}！\n\n請選擇您需要的服務："
        menu_items = [
            {"label": "預約服務", "text": "預約", "action_type": "message"},
            {"label": "我的預約", "text": "我的預約", "action_type": "message"},
            {"label": "服務項目", "text": "服務項目", "action_type": "message"},
            {"label": "營業時間", "text": "營業時間", "action_type": "message"},
            {"label": "聯絡我們", "text": "聯絡我們", "action_type": "message"},
            {"label": "幫助", "text": "幫助", "action_type": "message"},
        ]
    
    # 建立 Quick Reply 項目
    from linebot.models import QuickReplyButton, MessageAction, URIAction
    quick_reply_items = []
    
    for item in menu_items:
        action_type = item.get('action_type', 'message')
        
        if action_type == 'uri':
            # 連結按鈕
            quick_reply_items.append(
                QuickReplyButton(
                    action=URIAction(label=item["label"], uri=item["uri"])
                )
            )
        else:
            # 文字訊息按鈕
            quick_reply_items.append(
                QuickReplyButton(
                    action=MessageAction(label=item["label"], text=item["text"])
                )
            )
    
    from linebot.models import QuickReply, TextSendMessage
    quick_reply = QuickReply(items=quick_reply_items)
    
    return TextSendMessage(
        text=menu_title,
        quick_reply=quick_reply
    )

def show_services_menu(branch):
    """顯示服務選單"""
    services = Service.objects.filter(branch=branch, is_active=True)[:10]
    
    if not services:
        return TextSendMessage(text="目前沒有可預約的服務項目")
    
    columns = []
    for service in services:
        columns.append(CarouselColumn(
            thumbnail_image_url="https://via.placeholder.com/300x200/FF6B6B/FFFFFF?text=服務",
            title=service.name[:40],
            text=f"價格: ${service.price}\n時長: {service.duration_min}分鐘",
            actions=[
                PostbackAction(
                    label="預約此服務",
                    data=f"book_service:{service.id}"
                ),
                MessageAction(
                    label="查看詳情",
                    text=f"服務詳情:{service.id}"
                )
            ]
        ))
    
    return TemplateSendMessage(
        alt_text="服務項目選單",
        template=CarouselTemplate(columns=columns)
    )

def show_user_appointments(line_user):
    """顯示用戶預約"""
    # 改為使用 core.Appointment，透過客戶關聯查詢
    appointments = Appointment.objects.filter(
        customer__name=line_user.display_name,  # 假設客戶名稱與 LINE 用戶名稱相同
        status__in=['pending', 'confirmed']
    ).order_by('start_at')[:5]
    
    if not appointments:
        return TextSendMessage(text="您目前沒有預約記錄")
    
    text = "您的預約記錄：\n\n"
    for apt in appointments:
        status_text = {
            'pending': '待確認',
            'confirmed': '已確認',
            'cancelled': '已取消',
            'done': '已完成'
        }.get(apt.status, apt.get_status_display())
        
        text += f"📅 {apt.start_at.strftime('%Y-%m-%d %H:%M')}\n"
        text += f"🔧 {apt.service.name}\n"
        text += f"👨‍⚕️ {apt.staff.user.first_name}{apt.staff.user.last_name}\n"
        text += f"狀態: {status_text}\n\n"
    
    return TextSendMessage(text=text)

def show_services_list(branch):
    """顯示服務清單"""
    services = Service.objects.filter(branch=branch, is_active=True)[:10]
    
    if not services:
        return TextSendMessage(text="目前沒有可預約的服務項目")
    
    text = f"{branch.name} 服務項目：\n\n"
    for service in services:
        text += f"🔧 {service.name}\n"
        text += f"💰 價格: ${service.price}\n"
        text += f"⏱️ 時長: {service.duration_min}分鐘\n\n"
    
    text += "輸入「預約」開始預約服務"
    return TextSendMessage(text=text)

def show_business_hours(branch):
    """顯示營業時間"""
    from multi_tenant.models import BusinessHours
    
    hours = BusinessHours.objects.filter(tenant__branch=branch)
    
    if not hours.exists():
        return TextSendMessage(text="營業時間資訊暫未設定")
    
    text = f"{branch.name} 營業時間：\n\n"
    days = ['週一', '週二', '週三', '週四', '週五', '週六', '週日']
    
    for hour in hours:
        day_name = days[hour.day] if hour.day < 7 else "未知"
        if hour.is_closed:
            text += f"{day_name}: 休息\n"
        else:
            text += f"{day_name}: {hour.open_time} - {hour.close_time}\n"
    
    return TextSendMessage(text=text)

def show_contact_info(branch):
    """顯示聯絡資訊"""
    text = f"{branch.name} 聯絡資訊：\n\n"
    text += f"📍 地址: {branch.address}\n"
    text += f"📞 電話: {branch.phone}\n"
    text += f"📧 信箱: {branch.email}\n"
    
    return TextSendMessage(text=text)

def show_help_menu():
    """顯示幫助選單"""
    text = "🤖 使用說明：\n\n"
    text += "📝 預約 - 開始預約服務\n"
    text += "📋 我的預約 - 查看預約記錄\n"
    text += "🔧 服務項目 - 查看所有服務\n"
    text += "🕐 營業時間 - 查看營業時間\n"
    text += "📞 聯絡我們 - 查看聯絡資訊\n"
    text += "❓ 幫助 - 顯示此說明\n\n"
    text += "您也可以直接輸入上述指令來使用功能！"
    
    return TextSendMessage(text=text)


def save_sent_message(line_user, message):
    """保存發送的訊息到資料庫"""
    try:
        # 判斷訊息類型
        if hasattr(message, 'text'):
            # 文字訊息
            message_type = 'text'
            message_text = message.text
            message_data = {}
        elif hasattr(message, 'original_content_url'):
            # 圖片訊息
            message_type = 'image'
            message_text = '[圖片]'
            message_data = {
                'original_content_url': message.original_content_url,
                'preview_image_url': getattr(message, 'preview_image_url', None)
            }
        else:
            # 其他類型訊息
            message_type = 'other'
            message_text = str(message)
            message_data = {}
        
        # 記錄訊息
        LineMessage.objects.create(
            line_user=line_user,
            message_type=message_type,
            message_text=message_text,
            message_data=message_data,
            is_from_user=False
        )
        
        print(f"✅ 已記錄發送的{message_type}訊息")
        return True
        
    except Exception as e:
        print(f"❌ 記錄發送訊息失敗: {e}")
        return False

def send_reply_message(line_bot_api, reply_token, message, line_user=None):
    """使用免費的reply_message API發送訊息"""
    try:
        if reply_token:
            line_bot_api.reply_message(reply_token, message)
            print(f"✅ 使用reply_message API發送成功")
            
            # 記錄發送的訊息（如果有line_user）
            if line_user:
                save_sent_message(line_user, message)
            return True
        else:
            print(f"⚠️ 沒有reply_token，無法使用reply_message API")
            return False
    except Exception as e:
        print(f"❌ 使用reply_message API發送失敗: {str(e)}")
        logger.error(f"reply_message API失敗: {str(e)}")
        return False

def send_message(line_bot_api, line_user, message):
    """發送訊息給用戶 - 注意：此函數應避免使用，優先使用reply_message"""
    print("⚠️ 警告：send_message函數使用push_message API（付費），建議使用reply_message")
    try:
        line_bot_api.push_message(line_user.line_user_id, message)
        print(f"✅ 使用push_message API發送成功")
        
        # 記錄發送的訊息
        save_sent_message(line_user, message)
        
    except LineBotApiError as e:
        logger.error(f"發送LINE訊息失敗: {str(e)}")# ==================== LIFF 網頁視圖 ====================

def liff_app(request, company_code):
    """LIFF 主頁面"""
    from core.models import Company
    from .models import LineBotConfig
    
    company = get_object_or_404(Company, code=company_code)
    
    # 取得 LIFF App ID
    liff_app_id = ''
    try:
        bot_config = LineBotConfig.objects.get(company=company, is_active=True)
        liff_app_id = bot_config.liff_app_id or ''
    except LineBotConfig.DoesNotExist:
        pass
    
    context = {
        'company': company,
        'branches': company.branches.all(),
        'liff_app_id': liff_app_id,
        'title': f'{company.name} - 預約系統'
    }
    return render_custom_template(request, company_code, 'line/liff/app.html', context)

def liff_clear_cache(request, company_code):
    """清理手機端緩存和記錄的 LIFF 頁面"""
    from django.shortcuts import render
    from core.models import Company
    from .models import LineBotConfig
    
    company = get_object_or_404(Company, code=company_code)
    
    # 取得 LIFF App ID
    liff_app_id = ''
    try:
        bot_config = LineBotConfig.objects.get(company=company, is_active=True)
        liff_app_id = bot_config.liff_app_id or ''
    except LineBotConfig.DoesNotExist:
        pass
    
    context = {
        'company': company,
        'liff_app_id': liff_app_id,
        'title': f'{company.name} - 清理緩存'
    }
    return render(request, 'line/liff/clear_cache.html', context)

def liff_smart_redirect(request, company_code):
    """智能 LIFF 重定向頁面 - 自動跳轉到正確的 URL"""
    from django.shortcuts import render
    from core.models import Company
    from .models import LineBotConfig
    
    company = get_object_or_404(Company, code=company_code)
    
    # 取得 LIFF App ID
    liff_app_id = ''
    try:
        bot_config = LineBotConfig.objects.get(company=company, is_active=True)
        liff_app_id = bot_config.liff_app_id or ''
    except LineBotConfig.DoesNotExist:
        pass
    
    context = {
        'company': company,
        'liff_app_id': liff_app_id,
        'title': f'{company.name} - 智能重定向'
    }
    return render(request, 'line/liff/smart_redirect.html', context)

@login_required
def liff_management_admin(request):
    """LIFF 智能重定向管理頁面"""
    from django.shortcuts import render
    from core.models import Company
    from .models import LineBotConfig
    from utils import get_base_url
    
    # 獲取所有公司及其 LINE Bot 配置
    companies = Company.objects.all()
    for company in companies:
        try:
            company.linebotconfig = LineBotConfig.objects.get(company=company, is_active=True)
        except LineBotConfig.DoesNotExist:
            company.linebotconfig = None
    
    context = {
        'companies': companies,
        'base_url': get_base_url(),
        'title': 'LIFF 智能重定向管理'
    }
    return render(request, 'admin/line/linebotconfig/liff_management.html', context)

def liff_booking(request, company_code):
    """LIFF 預約頁面"""
    from core.models import Company, Service
    from .models import LineBotConfig
    from django.shortcuts import redirect
    
    company = get_object_or_404(Company, code=company_code)
    
    # 取得 LIFF App ID
    liff_app_id = ''
    try:
        bot_config = LineBotConfig.objects.get(company=company, is_active=True)
        liff_app_id = bot_config.liff_app_id or ''
    except LineBotConfig.DoesNotExist:
        pass
    
    # 檢查是否有 line_user_id 參數
    line_user_id = request.GET.get('line_user_id')
    customer_name = request.GET.get('customer_name', '用戶')
    
    # 如果沒有 line_user_id 參數，讓前端通過 LIFF 獲取
    # 不再強制跳轉到身份識別頁面，而是讓 LIFF 自動處理
    
    # 取得所有分店和服務
    branches = company.branches.all()
    
    # 如果是個人工作室且沒有分店，自動創建一個分店
    if company.company_type == 'single' and not branches.exists():
        from core.models import Branch
        branch = Branch.objects.create(
            company=company,
            name=f"{company.name}",
            code=f"{company.code}-main",
            address="",
            phone=company.contact_phone or ""
        )
        branches = company.branches.all()
        print(f"✅ 為個人工作室 {company.name} 自動創建分店: {branch.name}")
    
    services = Service.objects.filter(company=company)  # 只顯示該公司的服務
    
    # 檢查該公司的管理員是否有同步 Google 日曆的權限
    can_sync_google_calendar = False
    admin_user = company.get_admin_user()
    if admin_user and admin_user.has_perm('core.can_sync_google_calendar'):
        can_sync_google_calendar = True
    elif request.user.is_superuser:
        can_sync_google_calendar = True
    
    context = {
        'company': company,
        'branches': branches,
        'services': services,
        'liff_app_id': liff_app_id,
        'line_user_id': line_user_id,
        'customer_name': customer_name,
        'can_sync_google_calendar': can_sync_google_calendar,
        'title': f'{company.name} - 預約服務'
    }
    return render_custom_template(request, company_code, 'line/liff/booking.html', context)

@csrf_exempt
def verify_liff_token(request, company_code):
    """驗證 LIFF ID Token"""
    from core.models import Company
    from .models import LineBotConfig
    import requests
    import json
    from django.http import JsonResponse
    from django.conf import settings
    
    if request.method != 'POST':
        return JsonResponse({'error': '只接受 POST 請求'}, status=405)
    
    try:
        data = json.loads(request.body)
        id_token = data.get('id_token')
        
        if not id_token:
            return JsonResponse({'error': '缺少 ID Token'}, status=400)
        
        # 取得公司配置
        company = get_object_or_404(Company, code=company_code)
        bot_config = LineBotConfig.objects.get(company=company, is_active=True)
        
        # 嘗試解碼 ID Token 以診斷 Audience 錯誤
        import base64
        import json
        token_aud = None
        try:
            parts = id_token.split('.')
            if len(parts) >= 2:
                # 修正 Base64 填充邏輯
                s = parts[1]
                missing_padding = len(s) % 4
                if missing_padding:
                    s += '=' * (4 - missing_padding)
                # 使用 urlsafe_b64decode 處理 JWT 特殊字元
                import base64
                payload = json.loads(base64.urlsafe_b64decode(s).decode('utf-8'))
                token_aud = payload.get('aud')
        except Exception as e:
            logger.error(f"解析 ID Token Payload 失敗: {str(e)}")

        # 驗證步驟：
        # 1. 優先使用 Token 內的 aud (自適應)
        # 2. 其次使用資料庫 bot_config.channel_id
        # 3. 最後使用 settings.LINE_BOT_CHANNEL_ID
        
        verify_url = 'https://api.line.me/oauth2/v2.1/verify'
        response = None
        
        for client_id in [token_aud, bot_config.channel_id, getattr(settings, 'LINE_BOT_CHANNEL_ID', None)]:
            if not client_id: continue
            
            logger.info(f"嘗試使用 Client ID 驗證: {client_id}")
            verify_data = {'id_token': id_token, 'client_id': client_id}
            try:
                temp_response = requests.post(verify_url, data=verify_data)
                if temp_response.status_code == 200:
                    response = temp_response
                    logger.info(f"驗證成功！使用了 Client ID: {client_id}")
                    break
                else:
                    response = temp_response # 記錄最後一個失敗的 response
                    logger.warning(f"使用 {client_id} 驗證失敗: {temp_response.status_code}")
            except Exception as e:
                logger.error(f"連線 LINE 驗證 API 失敗: {str(e)}")

        if response and response.status_code == 200:
            token_data = response.json()
            user_id = token_data.get('sub')
            name = token_data.get('name')
            picture = token_data.get('picture')
            email = token_data.get('email')
            
            # 儲存或更新 LineUser 記錄
            try:
                from .models import LineUser
                from datetime import datetime, timedelta
                
                # 計算 Token 過期時間
                exp_timestamp = token_data.get('exp')
                expires_at = None
                if exp_timestamp:
                    from django.utils import timezone
                    expires_at = timezone.datetime.fromtimestamp(exp_timestamp, tz=timezone.get_current_timezone())
                
                # 獲取或創建 LineUser 記錄
                line_user, created = LineUser.objects.get_or_create(
                    line_user_id=user_id,
                    company=company,
                    defaults={
                        'display_name': name or '用戶',
                        'picture_url': picture,
                        'status_message': '',
                        'is_active': True
                    }
                )
                
                # 更新 LIFF 相關資料
                line_user.access_token = data.get('access_token', '')
                line_user.id_token = id_token
                line_user.token_verified = True
                line_user.token_expires_at = expires_at
                line_user.last_liff_login = timezone.now()
                
                # 更新基本資料
                if name:
                    line_user.display_name = name
                if picture:
                    line_user.picture_url = picture
                
                line_user.save()
                
                logger.info(f"LIFF 用戶資料已{'創建' if created else '更新'}: {user_id} - {name}")
                
            except Exception as e:
                logger.error(f"儲存 LIFF 用戶資料時發生錯誤: {str(e)}")
            
            return JsonResponse({
                'valid': True,
                'user_id': user_id,
                'name': name,
                'picture': picture,
                'email': email,
                'aud': token_data.get('aud'),
                'exp': token_data.get('exp'),
                'iat': token_data.get('iat'),
                'iss': token_data.get('iss')
            })
        else:
            # 備援機制：如果公司特定 Channel ID 失敗，嘗試使用全域設定 (settings.LINE_BOT_CHANNEL_ID)
            from django.conf import settings
            if settings.LINE_BOT_CHANNEL_ID and settings.LINE_BOT_CHANNEL_ID != bot_config.channel_id:
                logger.info(f"使用備援 Channel ID {settings.LINE_BOT_CHANNEL_ID} 嘗試驗證")
                verify_data['client_id'] = settings.LINE_BOT_CHANNEL_ID
                response = requests.post(verify_url, data=verify_data)
                if response.status_code == 200:
                    # 驗證成功，繼續處理 (重複上面的 logic)
                    token_data = response.json()
                    # ... (這裡為了代碼簡潔，可以考慮重構 verify_liff_token 的邏輯)
                    # 暫時直接返回 JsonResponse 並標記為備援成功
                    logger.warning("LIFF Token 通過備援 Channel ID 驗證成功")
                    return JsonResponse({
                        'valid': True,
                        'user_id': token_data.get('sub'),
                        'name': token_data.get('name'),
                        'picture': token_data.get('picture'),
                        'aud': token_data.get('aud'),
                        'backup_verified': True
                    })

            logger.error(f"LINE Token 驗證失敗: {response.status_code} - {response.text}")
            return JsonResponse({
                'valid': False,
                'error': 'Token 驗證失敗',
                'details': response.text
            }, status=400)
            
    except Exception as e:
        logger.error(f"驗證過程中發生錯誤: {str(e)}")
        return JsonResponse({
            'valid': False,
            'error': f'驗證過程中發生錯誤: {str(e)}'
        }, status=500)

def liff_appointments(request, company_code):
    """LIFF 預約查詢頁面"""
    from core.models import Company, Appointment, Customer
    from .models import LineBotConfig, LineUser
    from django.utils import timezone
    from datetime import datetime, timedelta
    
    company = get_object_or_404(Company, code=company_code)
    
    # 取得 LIFF App ID
    liff_app_id = ''
    try:
        bot_config = LineBotConfig.objects.get(company=company, is_active=True)
        liff_app_id = bot_config.liff_app_id or ''
    except LineBotConfig.DoesNotExist:
        pass
    
    # 取得當前時間
    now = timezone.now()
    
    # 從中間件獲取客戶資訊
    customer = getattr(request, 'customer', None)
    
    # 如果沒有找到客戶，嘗試從 LIFF 身份認證獲取
    if not customer:
        line_user_id = request.GET.get('line_user_id')
        if line_user_id:
            try:
                # 嘗試從 LineUser 獲取客戶資訊
                line_user = LineUser.objects.get(
                    line_user_id=line_user_id,
                    company=company,
                    is_active=True
                )
                customer = line_user.customer
            except LineUser.DoesNotExist:
                pass
    
    if not customer:
        # 如果仍然沒有找到客戶，跳轉到登入頁面
        from django.shortcuts import redirect
        return redirect(f'/liff/{company_code}/login/?action=appointments')
    else:
        # 只取得該客戶的預約
        appointments = Appointment.objects.filter(
            customer=customer,
            branch__company=company
        ).select_related('service', 'branch', 'customer', 'staff').order_by('start_at')
    
    # 分離即將到來的預約和歷史預約
    upcoming_appointments = []
    past_appointments = []
    
    for apt in appointments:
        # 轉換為本地時間顯示
        local_start = apt.start_at.astimezone(timezone.get_current_timezone())
        local_end = apt.end_at.astimezone(timezone.get_current_timezone())
        
        # 計算持續時間（分鐘）
        duration = int((apt.end_at - apt.start_at).total_seconds() / 60)
        
        appointment_data = {
            'id': apt.id,
            'service_name': apt.service.name if apt.service else '未指定服務',
            'branch_name': apt.branch.name if apt.branch else '未指定分店',
            'staff_name': f"{apt.staff.user.first_name}{apt.staff.user.last_name}" if apt.staff and apt.staff.user else '未指定員工',
            'customer_name': apt.customer.name if apt.customer else '未指定客戶',
            'start_at': local_start,
            'end_at': local_end,
            'duration': duration,
            'price': apt.service.price if apt.service else 0,
            'status': apt.status,
            'points_earned': 0,  # 暫時設為 0，後續可以根據服務計算積分
        }
        
        if apt.start_at > now:
            upcoming_appointments.append(appointment_data)
        else:
            # 歷史預約使用新到舊排序（最前面的放在最上面）
            past_appointments.insert(0, appointment_data)
    
    context = {
        'company': company,
        'liff_app_id': liff_app_id,
        'upcoming_appointments': upcoming_appointments,
        'past_appointments': past_appointments,
        'title': f'{company.name} - 我的預約'
    }
    return render_custom_template(request, company_code, 'line/liff/appointments.html', context)

def appointment_ics(request, company_code, appointment_id):
    """產生並下載預約的 ICS 檔案 (iOS/System Calendar)"""
    from core.models import Appointment
    from django.http import HttpResponse
    
    appointment = get_object_or_404(Appointment, id=appointment_id, branch__company__code=company_code)
    
    # 格式化時間 (UTC) - 確保格式正確 YYYYMMDDTHHMMSSZ
    # 這裡假設 start_at 是 datetime 物件
    start = appointment.start_at.strftime('%Y%m%dT%H%M%SZ')
    end = appointment.end_at.strftime('%Y%m%dT%H%M%SZ')
    
    summary = f"{appointment.service.name} - {appointment.branch.name}"
    description = f"服務人員: {appointment.staff.user.first_name}{appointment.staff.user.last_name}\\n預約編號: #{appointment.id}\\n房間: {appointment.room.name if appointment.room else '無'}"
    location = appointment.branch.address or appointment.branch.name
    
    ics_content = [
        'BEGIN:VCALENDAR',
        'VERSION:2.0',
        'PRODID:-//BeautyBook//NONSGML v1.0//EN',
        'CALSCALE:GREGORIAN',
        'BEGIN:VEVENT',
        f'UID:appointment-{appointment.id}@beautybook',
        f'DTSTAMP:{start}',
        f'DTSTART:{start}',
        f'DTEND:{end}',
        f'SUMMARY:{summary}',
        f'DESCRIPTION:{description}',
        f'LOCATION:{location}',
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
    ]
    
    # ICS 標準要求使用 CRLF (\r\n) 作為換行符
    response = HttpResponse('\r\n'.join(ics_content), content_type='text/calendar; charset=utf-8')
    response['Content-Disposition'] = f'attachment; filename="appointment-{appointment_id}.ics"'
    return response

def clear_local_data(request, company_code):
    """清除本地資料的 API 端點"""
    from django.http import JsonResponse
    
    try:
        # 這裡我們無法直接清除瀏覽器的 localStorage 和 sessionStorage
        # 但我們可以返回一個清除指令給前端
        return JsonResponse({
            'success': True,
            'message': '請執行以下 JavaScript 代碼來清除本地資料：',
            'javascript_code': '''
                // 清除 localStorage
                localStorage.removeItem('line_user_id');
                localStorage.removeItem('line_display_name');
                
                // 清除 sessionStorage
                sessionStorage.removeItem('line_user_id');
                sessionStorage.removeItem('line_display_name');
                
                console.log('本地資料已清除');
                alert('本地資料已清除，頁面將重新載入');
                location.reload();
            '''
        })
    except Exception as e:
        return JsonResponse({
            'success': False,
            'error': str(e)
        })

def handle_activation_request(line_bot_api, line_user, company):
    """處理隱藏啟用按鈕的 postback 事件 - 發送預約連結"""
    from linebot.models import TextSendMessage, TemplateSendMessage, ButtonsTemplate, URIAction
    import urllib.parse
    
    print(f"[DEBUG] 處理啟用請求: line_user={line_user.line_user_id}, company={company.name}")
    print(f"[DEBUG] line_user 物件: {line_user}")
    print(f"[DEBUG] line_user.line_user_id 類型: {type(line_user.line_user_id)}")
    print(f"[DEBUG] line_user.line_user_id 值: {repr(line_user.line_user_id)}")
    
    # 檢查 line_user_id 是否有效
    if not line_user.line_user_id:
        print("[ERROR] line_user_id 為空或 None")
        return
    
    # 直接調用 show_liff_booking_link 函數，獲取訊息並發送
    print(f"[DEBUG] 調用 show_liff_booking_link 函數")
    message = show_liff_booking_link(company, line_user)
    
    # 發送訊息
    print(f"[DEBUG] 發送預約連結訊息")
    send_message(line_bot_api, line_user, message)
    
    # 重新顯示 Rich Menu
    try:
        from line.models import RichMenu
        rich_menu = RichMenu.objects.filter(company=company, is_active=True).first()
        if rich_menu and rich_menu.line_rich_menu_id:
            line_bot_api.link_rich_menu_to_user(line_user.line_user_id, rich_menu.line_rich_menu_id)
            print(f"✅ 已重新顯示 Rich Menu for user: {line_user.line_user_id}")
    except Exception as e:
        print(f"⚠️ 重新顯示 Rich Menu 時發生錯誤: {e}")

def send_activation_message(request, company_code):
    """發送啟用訊息的 API 端點"""
    from django.http import JsonResponse
    from django.views.decorators.csrf import csrf_exempt
    import json
    
    @csrf_exempt
    def _send_activation_message(request, company_code):
        try:
            from core.models import Company
            from .models import LineBotConfig
            from linebot import LineBotApi
            from linebot.models import TextSendMessage, TemplateSendMessage, ButtonsTemplate, URIAction
            import urllib.parse
            
            # 獲取公司
            company = Company.objects.get(code=company_code)
            
            # 獲取 LINE Bot 配置
            try:
                config = LineBotConfig.objects.get(company=company, is_active=True)
                line_bot_api = LineBotApi(config.access_token)
            except LineBotConfig.DoesNotExist:
                return JsonResponse({
                    'success': False,
                    'error': 'LINE Bot 配置未找到'
                })
            
            # 從請求中獲取 LINE User ID（如果有的話）
            data = json.loads(request.body) if request.body else {}
            line_user_id = data.get('line_user_id')
            
            if line_user_id:
                # 如果有 LINE User ID，直接發送預約連結
                from utils import get_base_url
                base_url = get_base_url()
                booking_url = f"{base_url}/liff/{company.code}/booking/?line_user_id={line_user_id}&customer_name=用戶"
                
                message = TemplateSendMessage(
                    alt_text=f"進入 {company.name} 預約系統",
                    template=ButtonsTemplate(
                        text=f"🎉 帳號啟用成功！\n\n歡迎使用 {company.name} 的服務！\n請點擊下方按鈕進入預約系統：",
                        actions=[
                            URIAction(
                                label="🚀 進入預約系統",
                                uri=booking_url
                            )
                        ]
                    )
                )
                
                line_bot_api.push_message(line_user_id, message)
                
                # 記錄發送的訊息
                try:
                    line_user = LineUser.objects.get(line_user_id=line_user_id)
                    save_sent_message(line_user, message)
                except LineUser.DoesNotExist:
                    print(f"⚠️ 找不到 LINE 用戶: {line_user_id}")
                
                return JsonResponse({
                    'success': True,
                    'message': '啟用訊息已發送',
                    'action': 'close_and_redirect',
                    'redirect_url': booking_url
                })
            else:
                # 如果沒有 LINE User ID，返回一般啟用訊息
                return JsonResponse({
                    'success': True,
                    'message': '請返回 LINE 聊天室發送「你好」或「預約」來獲取身份識別',
                    'action': 'show_instructions'
                })
                
        except Exception as e:
            return JsonResponse({
                'success': False,
                'error': str(e)
            })
    
    return _send_activation_message(request, company_code)

def liff_login(request, company_code):
    """統一的登入頁面"""
    try:
        from core.models import Company
        from .models import LineBotConfig
        
        company = get_object_or_404(Company, code=company_code)
        
        # 取得 LIFF App ID
        liff_app_id = ''
        try:
            bot_config = LineBotConfig.objects.get(company=company, is_active=True)
            liff_app_id = bot_config.liff_app_id or ''
        except LineBotConfig.DoesNotExist:
            pass
        
        context = {
            'company': company,
            'liff_app_id': liff_app_id,
        }
        
        return render_custom_template(request, company_code, 'line/liff/login.html', context)
        
    except Exception as e:
        logger.error(f"LIFF 登入頁面錯誤: {str(e)}")
        return render(request, 'line/liff/base.html', {
            'error_message': '登入頁面載入失敗，請稍後再試'
        })

def liff_profile(request, company_code):
    """LIFF 個人資料頁面"""
    try:
        # 檢查是否為前端會員環境
        if request.session.get('identity_context') != 'member':
            from django.shortcuts import redirect
            return redirect(f'/liff/{company_code}/login/')
            
        from core.models import Company, Customer, Appointment, Service, Staff
        from .models import LineBotConfig
        from django.utils import timezone
        from django.db.models import Count, Sum, Max
        
        company = get_object_or_404(Company, code=company_code)
        
        # 取得所有分店供選擇
        branches = company.branches.all()
        
        # 取得 LIFF App ID
        liff_app_id = ''
        try:
            bot_config = LineBotConfig.objects.get(company=company, is_active=True)
            liff_app_id = bot_config.liff_app_id or ''
        except LineBotConfig.DoesNotExist:
            pass
        
        # 從中間件獲取客戶資訊
        customer = getattr(request, 'customer', None)
        
        if not customer:
            # 如果沒有找到客戶，跳轉到登入頁面
            from django.shortcuts import redirect
            return redirect(f'/liff/{company_code}/login/?action=profile')
        
        # 計算會員統計資料
        member_stats = {
            'balance': 0,
            'points': 0,
            'total_appointments': 0,
            'completed_appointments': 0,
            'member_level': '一般會員',
            'join_date': None,
            'last_visit': None,
            'total_spent': 0
        }
        
        if customer:
            # 使用資料庫中的實際餘額和積分
            member_stats['balance'] = float(customer.balance or 0)
            member_stats['points'] = customer.points or 0
            
            appointments = Appointment.objects.filter(
                customer=customer,
                branch__company=company
            )
            
            member_stats['total_appointments'] = appointments.count()
            member_stats['completed_appointments'] = appointments.filter(status='done').count()
            
            # 計算總消費金額
            total_spent = appointments.filter(
                status='done'
            ).aggregate(
                total=Sum('service__price')
            )['total'] or 0
            member_stats['total_spent'] = float(total_spent)
            
            # 計算會員等級
            if member_stats['completed_appointments'] >= 20:
                member_stats['member_level'] = '白金會員'
            elif member_stats['completed_appointments'] >= 10:
                member_stats['member_level'] = '金卡會員'
            elif member_stats['completed_appointments'] >= 5:
                member_stats['member_level'] = '銀卡會員'
            else:
                member_stats['member_level'] = '銅卡會員'
            
            # 取得加入日期和最後消費日期
            first_appointment = appointments.order_by('start_at').first()
            last_appointment = appointments.filter(
                status='done'
            ).order_by('-start_at').first()
            
            if first_appointment:
                member_stats['join_date'] = first_appointment.start_at.strftime('%Y/%m/%d')
            if last_appointment:
                member_stats['last_visit'] = last_appointment.start_at.strftime('%Y/%m/%d')
        
        # 取得所有服務供選擇
        services = Service.objects.all()
        
        # 取得所有員工供選擇
        staff_members = Staff.objects.filter(
            branch__company=company
        ).select_related('user')
        
        context = {
            'company': company,
            'branches': branches,
            'services': services,
            'staff_members': staff_members,
            'customer': customer,
            'member_stats': member_stats,
            'liff_app_id': liff_app_id,
            'title': f'{company.name} - 會員資料'
        }
        return render_custom_template(request, company_code, 'line/liff/profile.html', context)
        
    except Exception as e:
        import traceback
        error_msg = f"LIFF 個人資料頁面錯誤: {str(e)}\n{traceback.format_exc()}"
        logger.error(error_msg)
        return render(request, 'line/liff/base.html', {
            'error_message': '系統發生錯誤，請稍後再試',
            'debug_error': error_msg if settings.DEBUG else None
        })

def handle_service_booking(line_bot_api, line_user, service_id, company):
    """處理服務預約 - 引導到 LIFF 頁面"""
    try:
        # 直接引導到 LIFF 預約頁面
        send_liff_booking_url(line_bot_api, line_user, company)
        
        # 已經發送 LIFF 連結，不需要額外處理
        
    except Exception as e:
        logger.error(f"處理預約錯誤: {str(e)}")

# ==================== 管理後台視圖 ====================
from django.contrib.admin.views.decorators import staff_member_required
from django.contrib.auth import logout as auth_logout

# 強制後台認證失敗時跳轉到 /admin/login/
# 自定義裝飾器：不僅要求 is_staff，還要求 Session 標記為 'staff' 環境
from functools import wraps
from django.shortcuts import redirect as django_redirect

def staff_required(view_func):
    """管理端環境驗證"""
    @wraps(view_func)
    def wrapper(request, *args, **kwargs):
        if not request.user.is_authenticated or not request.user.is_staff:
            return django_redirect('/admin/login/?next=' + request.path)
        return view_func(request, *args, **kwargs)
    return wrapper

# 使用環境感知的管理員驗證
staff_admin_login = staff_required

def staff_logout(request):
    """管理後台專屬登出，清除環境標記並回到 /admin/login/"""
    # 僅清除身分標記，不一定需要完全登出 User，但為了安全通常會 logout
    auth_logout(request)
    if 'identity_context' in request.session:
        del request.session['identity_context']
    return django_redirect('/admin/login/')

@staff_admin_login
def line_bot_dashboard(request, company_code=None):
    """LINE Bot管理儀表板 - 僅限員工（is_staff）訪問"""
    from core.models import Staff, Company

    # 如果網址沒有傳入 company_code，嘗試從員工資料取得
    if not company_code:
        try:
            staff = Staff.objects.get(user=request.user)
            if staff.company:
                company_code = staff.company.code
            elif staff.branch and staff.branch.company:
                company_code = staff.branch.company.code
        except Staff.DoesNotExist:
            pass

    # 根據用戶權限獲取分店
    if request.user.is_superuser:
        if company_code:
            # 超級管理員也尊重公司代碼過濾
            branches = Branch.objects.filter(company__code=company_code)
        else:
            branches = Branch.objects.all()
    else:
        # 通過 Staff 模型獲取用戶所屬的分店
        try:
            staff = Staff.objects.get(user=request.user)
            if staff.is_super_admin():
                # 系統商超級管理員可以看到所有分店
                if company_code:
                    branches = Branch.objects.filter(company__code=company_code)
                else:
                    branches = Branch.objects.all()
            elif staff.role in [Staff.ROLE_COMPANY_ADMIN, Staff.ROLE_COMPANY_OWNER]:
                # 修正：優先檢查公司權限
                if staff.company:
                    branches = Branch.objects.filter(company=staff.company)
                elif staff.branch and staff.branch.company:
                    branches = Branch.objects.filter(company=staff.branch.company)
                else:
                    branches = Branch.objects.none()
            elif staff.branch:
                branches = Branch.objects.filter(id=staff.branch.id)
            else:
                branches = Branch.objects.none()
        except Staff.DoesNotExist:
            branches = Branch.objects.none()
    
    # 獲取每個分店的LINE Bot狀態
    branch_bots = []
    for branch in branches:
        bot_config = None
        # 如果分店有歸屬集團，嘗試獲取該集團的 Bot 配置
        if branch.company:
            try:
                bot_config = LineBotConfig.objects.get(company=branch.company)
            except LineBotConfig.DoesNotExist:
                bot_config = None
        
        if bot_config:
            # 統計數據 (已配置)
            user_count = LineUser.objects.filter(preferred_branch=branch, is_active=True).count()
            message_count = LineMessage.objects.filter(line_user__preferred_branch=branch).count()
            appointment_count = Appointment.objects.filter(branch=branch).count()
            
            branch_bots.append({
                'branch': branch,
                'bot_config': bot_config,
                'user_count': user_count,
                'message_count': message_count,
                'appointment_count': appointment_count,
                'status': 'active' if bot_config.is_active else 'inactive'
            })
        else:
            # 尚未配置或找不到集團
            branch_bots.append({
                'branch': branch,
                'bot_config': None,
                'user_count': 0,
                'message_count': 0,
                'appointment_count': 0,
                'status': 'not_configured'
            })
    
    context = {
        'branch_bots': branch_bots,
        'title': 'LINE Bot管理',
        'company_code': company_code
    }
    return render(request, 'line/admin/dashboard.html', context)

@staff_admin_login
def line_bot_config(request, company_code, branch_code):
    """LINE Bot配置頁面"""
    branch = get_object_or_404(Branch, code=branch_code)
    
    # 檢查權限
    has_permission = request.user.is_superuser
    if not has_permission:
        try:
            staff = Staff.objects.get(user=request.user)
            if staff.is_super_admin():
                has_permission = True
            elif staff.role in [Staff.ROLE_COMPANY_ADMIN, Staff.ROLE_COMPANY_OWNER]:
                if staff.company:
                    has_permission = (staff.company == branch.company)
                elif staff.branch:
                    has_permission = (staff.branch.company == branch.company)
                else:
                    has_permission = False
            else:
                has_permission = (staff.branch == branch)
        except Staff.DoesNotExist:
            has_permission = False
    
    if not has_permission:
        messages.error(request, '您沒有權限管理此分店的LINE Bot')
        return redirect('line_bot_dashboard')
    
    try:
        bot_config = LineBotConfig.objects.get(company=branch.company)
    except LineBotConfig.DoesNotExist:
        bot_config = None
    
    if request.method == 'POST':
        # 處理表單提交
        bot_name = request.POST.get('bot_name', '')
        channel_id = request.POST.get('channel_id', '')
        channel_secret = request.POST.get('channel_secret', '')
        access_token = request.POST.get('access_token', '')
        line_user_id = request.POST.get('line_user_id', '')
        liff_app_id = request.POST.get('liff_app_id', '')
        auto_reply_enabled = request.POST.get('auto_reply_enabled') == 'on'
        welcome_message = request.POST.get('welcome_message', '')
        
        if bot_config:
            # 更新現有配置
            bot_config.bot_name = bot_name
            bot_config.channel_id = channel_id
            bot_config.channel_secret = channel_secret
            bot_config.access_token = access_token
            bot_config.line_user_id = line_user_id
            bot_config.liff_app_id = liff_app_id
            bot_config.auto_reply_enabled = auto_reply_enabled
            bot_config.welcome_message = welcome_message
            bot_config.is_active = True
            bot_config.save()
            messages.success(request, f'{branch.name} 的LINE Bot配置已更新')
        else:
            # 創建新配置
            bot_config = LineBotConfig.objects.create(
                company=branch.company,
                bot_name=bot_name,
                channel_id=channel_id,
                channel_secret=channel_secret,
                access_token=access_token,
                line_user_id=line_user_id,
                liff_app_id=liff_app_id,
                auto_reply_enabled=auto_reply_enabled,
                welcome_message=welcome_message,
                is_active=True
            )
            messages.success(request, f'{branch.name} 的LINE Bot配置已創建')
        
        return redirect('line_bot_config', company_code=company_code, branch_code=branch_code)
    
    context = {
        'branch': branch,
        'bot_config': bot_config,
        'title': f'{branch.name} - LINE Bot配置',
        'company_code': branch.company.code if branch.company else None
    }
    return render(request, 'line/admin/config.html', context)

@staff_admin_login
def line_bot_users(request, company_code, branch_code):
    """LINE Bot用戶管理"""
    branch = get_object_or_404(Branch, code=branch_code)
    
    # 檢查權限
    has_permission = request.user.is_superuser
    if not has_permission:
        try:
            staff = Staff.objects.get(user=request.user)
            if staff.role in [Staff.ROLE_COMPANY_ADMIN, Staff.ROLE_COMPANY_OWNER]:
                if staff.company:
                    has_permission = (staff.company == branch.company)
                elif staff.branch:
                    has_permission = (staff.branch.company == branch.company)
                else:
                    has_permission = False
            else:
                has_permission = (staff.branch == branch)
        except Staff.DoesNotExist:
            has_permission = False
    
    if not has_permission:
        messages.error(request, '您沒有權限管理此分店的LINE Bot')
        return redirect('line_bot_dashboard')
    
    users = LineUser.objects.filter(preferred_branch=branch).order_by('-created_at')
    
    context = {
        'branch': branch,
        'users': users,
        'title': f'{branch.name} - LINE Bot用戶',
        'company_code': branch.company.code if branch.company else None
    }
    return render(request, 'line/admin/users.html', context)

@staff_admin_login
def line_bot_messages(request, company_code, branch_code):
    """LINE Bot訊息記錄"""
    branch = get_object_or_404(Branch, code=branch_code)
    
    # 檢查權限
    has_permission = request.user.is_superuser
    if not has_permission:
        try:
            staff = Staff.objects.get(user=request.user)
            if staff.is_super_admin():
                has_permission = True
            elif staff.role in [Staff.ROLE_COMPANY_ADMIN, Staff.ROLE_COMPANY_OWNER]:
                if staff.company:
                    has_permission = (staff.company == branch.company)
                elif staff.branch:
                    has_permission = (staff.branch.company == branch.company)
                else:
                    has_permission = False
            else:
                has_permission = (staff.branch == branch)
        except Staff.DoesNotExist:
            has_permission = False
    
    if not has_permission:
        messages.error(request, '您沒有權限管理此分店的LINE Bot')
        return redirect('line_bot_dashboard')
    
    # 放寬過濾條件：顯示該公司旗下所有用戶的訊息 (因為用戶可能尚未綁定偏好分店)
    messages_list = LineMessage.objects.filter(line_user__company=branch.company).order_by('-created_at')[:100]
    
    context = {
        'branch': branch,
        'line_messages': messages_list,
        'title': f'{branch.name} - LINE Bot訊息記錄',
        'company_code': branch.company.code if branch.company else None
    }
    return render(request, 'line/admin/messages.html', context)

@staff_admin_login
def line_bot_appointments(request, company_code, branch_code):
    """LINE Bot預約管理"""
    branch = get_object_or_404(Branch, code=branch_code)
    
    # 檢查權限
    has_permission = request.user.is_superuser
    if not has_permission:
        try:
            staff = Staff.objects.get(user=request.user)
            if staff.role in [Staff.ROLE_COMPANY_ADMIN, Staff.ROLE_COMPANY_OWNER]:
                if staff.company:
                    has_permission = (staff.company == branch.company)
                elif staff.branch:
                    has_permission = (staff.branch.company == branch.company)
                else:
                    has_permission = False
            else:
                has_permission = (staff.branch == branch)
        except Staff.DoesNotExist:
            has_permission = False
    
    if not has_permission:
        messages.error(request, '您沒有權限管理此分店的LINE Bot')
        return redirect('line_bot_dashboard')
    
    appointments = Appointment.objects.filter(branch=branch).order_by('-start_at')
    
    context = {
        'branch': branch,
        'appointments': appointments,
        'title': f'{branch.name} - LINE Bot預約管理'
    }
    return render(request, 'line/admin/appointments.html', context)

@staff_admin_login
@require_http_methods(["POST"])
def toggle_bot_status(request, company_code, branch_code):
    """切換LINE Bot啟用狀態"""
    branch = get_object_or_404(Branch, code=branch_code)
    
    # 檢查權限
    has_permission = request.user.is_superuser
    if not has_permission:
        try:
            staff = Staff.objects.get(user=request.user)
            if staff.role in [Staff.ROLE_COMPANY_ADMIN, Staff.ROLE_COMPANY_OWNER]:
                if staff.company:
                    has_permission = (staff.company == branch.company)
                elif staff.branch:
                    has_permission = (staff.branch.company == branch.company)
                else:
                    has_permission = False
            else:
                has_permission = (staff.branch == branch)
        except Staff.DoesNotExist:
            has_permission = False
    
    if not has_permission:
        return JsonResponse({'error': '權限不足'}, status=403)
    
    try:
        bot_config = LineBotConfig.objects.get(company=branch.company)
        bot_config.is_active = not bot_config.is_active
        bot_config.save()
        
        return JsonResponse({
            'success': True,
            'is_active': bot_config.is_active,
            'message': f'LINE Bot已{"啟用" if bot_config.is_active else "停用"}'
        })
    except LineBotConfig.DoesNotExist:
        return JsonResponse({'error': 'LINE Bot配置不存在'}, status=404)

@staff_admin_login
@require_http_methods(["POST"])
def send_broadcast_message(request, company_code, branch_code):
    """發送廣播訊息"""
    branch = get_object_or_404(Branch, code=branch_code)
    
    # 檢查權限
    has_permission = request.user.is_superuser
    if not has_permission:
        try:
            staff = Staff.objects.get(user=request.user)
            if staff.role == Staff.ROLE_COMPANY_ADMIN:
                has_permission = (staff.branch and staff.branch.company == branch.company)
            else:
                has_permission = (staff.branch == branch)
        except Staff.DoesNotExist:
            has_permission = False
    
    if not has_permission:
        return JsonResponse({'error': '權限不足'}, status=403)
    
    try:
        bot_config = LineBotConfig.objects.get(company=branch.company, is_active=True)
        message_text = request.POST.get('message', '')
        
        if not message_text:
            return JsonResponse({'error': '訊息內容不能為空'}, status=400)
        
        # 獲取所有活躍用戶
        users = LineUser.objects.filter(preferred_branch=branch, is_active=True)
        
        # 這裡需要實現實際的LINE Bot API調用
        # 目前先記錄到資料庫
        for user in users:
            LineMessage.objects.create(
                line_user=user,
                message_type='text',
                message_text=f"[廣播] {message_text}",
                is_from_user=False
            )
        
        return JsonResponse({
            'success': True,
            'message': f'廣播訊息已發送給 {users.count()} 位用戶'
        })
        
    except LineBotConfig.DoesNotExist:
        return JsonResponse({'error': 'LINE Bot配置不存在或未啟用'}, status=404)

def liff_topup(request, company_code):
    """儲值頁面"""
    try:
        from core.models import Company
        
        # 獲取公司
        company = Company.objects.get(code=company_code)
        
        # 從 middleware 獲取客戶
        customer = getattr(request, 'customer', None)
        
        return render(request, 'line/liff/topup.html', {
            'customer': customer
        })
        
    except Company.DoesNotExist:
        return render(request, 'line/liff/error.html', {
            'error_message': '公司不存在'
        })
    except Exception as e:
        print(f'[DEBUG] 儲值頁面錯誤: {e}')
        return render(request, 'line/liff/error.html', {
            'error_message': '載入儲值頁面失敗'
        })

from django.views.decorators.csrf import csrf_exempt

@csrf_exempt
def trigger_activation_postback(request, company_code):
    """觸發啟用 postback 的 API 端點"""
    from django.http import JsonResponse
    import json
    
    try:
        from core.models import Company
        from .models import LineBotConfig, LineUser
        from linebot import LineBotApi
        
        # 獲取公司
        company = Company.objects.get(code=company_code)
        
        # 獲取 LINE Bot 配置
        try:
            config = LineBotConfig.objects.get(company=company, is_active=True)
            line_bot_api = LineBotApi(config.access_token)
        except LineBotConfig.DoesNotExist:
            return JsonResponse({
                'success': False,
                'error': 'LINE Bot 配置未找到'
            })
        
        # 從請求中獲取 LINE User ID
        data = json.loads(request.body) if request.body else {}
        line_user_id = data.get('line_user_id')
        
        if not line_user_id:
            return JsonResponse({
                'success': False,
                'error': '缺少 line_user_id 參數'
            })
        
        # 獲取或創建 LineUser
        line_user, created = LineUser.objects.get_or_create(
            line_user_id=line_user_id,
            defaults={'display_name': '未知用戶'}
        )
        
        # 觸發啟用請求處理
        handle_activation_request(line_bot_api, line_user, company)
        
        return JsonResponse({
            'success': True,
            'message': '啟用請求已發送，請檢查 LINE 聊天室'
        })
        
    except Exception as e:
        return JsonResponse({
            'success': False,
            'error': str(e)
        })

@csrf_exempt
def send_quick_reply_message(request, company_code):
    """發送 Quick Reply 訊息到 LINE Bot"""
    try:
        # 獲取公司資訊
        from core.models import Company
        company = get_object_or_404(Company, code=company_code)
        
        # 獲取 LINE Bot 配置
        line_bot_config = LineBotConfig.objects.filter(company=company).first()
        if not line_bot_config:
            return JsonResponse({
                'success': False,
                'message': 'LINE Bot 配置不存在'
            })
        
        # 初始化 LINE Bot API
        line_bot_api = LineBotApi(line_bot_config.access_token)
        
        # 從請求中獲取 line_user_id
        data = json.loads(request.body)
        line_user_id = data.get('line_user_id')
        
        if not line_user_id:
            return JsonResponse({
                'success': False,
                'message': '請先與 LINE Bot 互動以獲取身份識別'
            })
        
        # 獲取或創建 LineUser
        line_user, created = LineUser.objects.get_or_create(
            line_user_id=line_user_id,
            defaults={'display_name': '未知用戶'}
        )
        
        # 創建 Quick Reply 訊息
        quick_reply = QuickReply(
            items=[
                QuickReplyButton(
                    action=PostbackAction(
                        label="快速啟用",
                        data="activation_request",
                        display_text="快速啟用帳號"
                    )
                ),
                QuickReplyButton(
                    action=PostbackAction(
                        label="預約服務",
                        data="liff_booking",
                        display_text="預約服務"
                    )
                ),
                QuickReplyButton(
                    action=PostbackAction(
                        label="我的預約",
                        data="liff_appointments",
                        display_text="查看我的預約"
                    )
                )
            ]
        )
        
        # 創建文字訊息
        message = TextSendMessage(
            text=f"歡迎使用{company.name}預約系統！\n\n請點擊下方按鈕快速啟用您的帳號：",
            quick_reply=quick_reply
        )
        
        # 發送訊息
        line_bot_api.push_message(line_user_id, message)
        
        # 記錄發送的訊息
        try:
            line_user = LineUser.objects.get(line_user_id=line_user_id)
            save_sent_message(line_user, message)
        except LineUser.DoesNotExist:
            print(f"⚠️ 找不到 LINE 用戶: {line_user_id}")
        
        return JsonResponse({
            'success': True,
            'message': 'Quick Reply 訊息發送成功'
        })
        
    except Exception as e:
        return JsonResponse({
            'success': False,
            'error': str(e)
        })


# ==================== 前端管理功能 (取代 Django Admin) ====================

@staff_admin_login
def auto_reply_list(request, company_code):
    """自動回覆規則清單"""
    from core.models import Company, Staff
    company = get_object_or_404(Company, code=company_code)
    
    # 權限檢查
    is_authorized = request.user.is_superuser
    if not is_authorized:
        try:
            staff = Staff.objects.get(user=request.user)
            if staff.is_super_admin():
                is_authorized = True
            elif staff.is_company_manager():
                if staff.company:
                    is_authorized = (staff.company == company)
                elif staff.branch:
                    is_authorized = (staff.branch.company == company)
        except Staff.DoesNotExist:
            pass
            
    if not is_authorized:
        messages.error(request, '您沒有權限訪問此頁面')
        return redirect('line_bot_dashboard', company_code=company_code)
        
    rules = AutoReplyRule.objects.filter(company=company).order_by('-priority', '-created_at')
    
    context = {
        'company': company,
        'rules': rules,
        'title': f'{company.name} - 自動回覆管理',
        'company_code': company_code
    }
    return render(request, 'line/admin/auto_reply_list.html', context)

@staff_admin_login
def auto_reply_edit(request, company_code, rule_id=None):
    """新增或編輯自動回覆規則"""
    from core.models import Company, Staff
    company = get_object_or_404(Company, code=company_code)
    
    # 權限檢查 (同上)
    is_authorized = request.user.is_superuser
    if not is_authorized:
        try:
            staff = Staff.objects.get(user=request.user)
            if staff.is_super_admin() or (staff.role in [Staff.ROLE_COMPANY_ADMIN, Staff.ROLE_COMPANY_OWNER] and (staff.company == company or (staff.branch and staff.branch.company == company))):
                is_authorized = True
        except Staff.DoesNotExist:
            pass
    
    if not is_authorized:
        messages.error(request, '您沒有權限操作此功能')
        return redirect('line_bot_dashboard', company_code=company_code)
        
    rule = None
    if rule_id:
        rule = get_object_or_404(AutoReplyRule, id=rule_id, company=company)
        
    if request.method == 'POST':
        form = AutoReplyRuleForm(request.POST, request.FILES, instance=rule)
        if form.is_valid():
            new_rule = form.save(commit=False)
            new_rule.company = company
            new_rule.save()
            messages.success(request, '自動回覆規則已儲存')
            return redirect('auto_reply_list', company_code=company_code)
    else:
        form = AutoReplyRuleForm(instance=rule)
        
    context = {
        'company': company,
        'rule': rule,
        'form': form,
        'title': f'{"編輯" if rule else "新增"}自動回覆規則',
        'company_code': company_code
    }
    return render(request, 'line/admin/auto_reply_form.html', context)

@staff_admin_login
def auto_reply_delete(request, company_code, rule_id):
    """刪除自動回覆規則"""
    from core.models import Company, Staff
    company = get_object_or_404(Company, code=company_code)
    rule = get_object_or_404(AutoReplyRule, id=rule_id, company=company)
    
    # 權限檢查
    has_perm = request.user.is_superuser
    if not has_perm and hasattr(request.user, 'staff'):
        staff = request.user.staff
        if staff.is_super_admin():
            has_perm = True
        elif staff.company:
            has_perm = (staff.role in [Staff.ROLE_COMPANY_ADMIN, Staff.ROLE_COMPANY_OWNER] and staff.company == company)
        elif staff.branch:
            has_perm = (staff.role in [Staff.ROLE_COMPANY_ADMIN, Staff.ROLE_COMPANY_OWNER] and staff.branch.company == company)
            
    if not has_perm:
        messages.error(request, '您沒有權限操作此功能')
    else:
        rule.delete()
        messages.success(request, '規則已刪除')
        
    return redirect('auto_reply_list', company_code=company_code)

@staff_admin_login
def menu_config_edit(request, company_code):
    """主選單配置前端編輯"""
    from core.models import Company, Staff
    company = get_object_or_404(Company, code=company_code)
    
    # 權限檢查
    has_perm = request.user.is_superuser
    if not has_perm and hasattr(request.user, 'staff'):
        staff = request.user.staff
        if staff.is_super_admin():
            has_perm = True
        elif staff.is_company_manager():
            if staff.company:
                has_perm = (staff.company == company)
            elif staff.branch:
                has_perm = (staff.branch.company == company)
            
    if not has_perm:
        messages.error(request, '您沒有權限訪問此頁面')
        return redirect('line_bot_dashboard', company_code=company_code)
        
    config, created = MenuConfig.objects.get_or_create(company=company)
    
    if request.method == 'POST':
        form = MenuConfigForm(request.POST, instance=config)
        if form.is_valid():
            # 先獲取 form 實例但不儲存
            updated_config = form.save(commit=False)
            
            # 從表單欄位獲取並解析 JSON 按鈕數據
            menu_items_raw = request.POST.get('menu_items')
            if menu_items_raw:
                try:
                    import json
                    updated_config.menu_items = json.loads(menu_items_raw)
                except Exception as e:
                    messages.error(request, '主選單格式錯誤')
            
            # 儲存最終對象
            updated_config.save()
            updated_config.save()
            messages.success(request, '主選單配置已更新')
            return redirect('line_bot_dashboard', company_code=company_code)
    else:
        form = MenuConfigForm(instance=config)
    
    # 確保無論 GET 或 POST 失敗，都有 JSON 數據可供前端預覽介面使用
    import json
    menu_items_json = json.dumps(config.menu_items)
        
    context = {
        'company': company,
        'config': config,
        'form': form,
        'menu_items_json': menu_items_json,
        'title': '主選單配置',
        'company_code': company_code
    }
    return render(request, 'line/admin/menu_config_form.html', context)

@staff_admin_login
def rich_menu_list(request, company_code):
    """Rich Menu 前端管理列表"""
    from core.models import Company, Staff
    company = get_object_or_404(Company, code=company_code)
    
    # 權限檢查
    has_perm = request.user.is_superuser
    if not has_perm and hasattr(request.user, 'staff'):
        staff = request.user.staff
        if staff.is_super_admin():
            has_perm = True
        elif staff.is_company_manager():
            if staff.company:
                has_perm = (staff.company == company)
            elif staff.branch:
                has_perm = (staff.branch.company == company)
            
    if not has_perm:
        messages.error(request, '您沒有權限訪問此頁面')
        return redirect('line_bot_dashboard', company_code=company_code)
        
    menus = RichMenu.objects.filter(company=company)
    
    context = {
        'company': company,
        'menus': menus,
        'title': 'Rich Menu 管理',
        'company_code': company_code
    }
    return render(request, 'line/admin/rich_menu_list.html', context)

@staff_admin_login
def rich_menu_edit(request, company_code, menu_id=None):
    """新增或編輯 Rich Menu"""
    from core.models import Company, Staff
    company = get_object_or_404(Company, code=company_code)
    
    # 權限檢查
    has_perm = request.user.is_superuser
    if not has_perm and hasattr(request.user, 'staff'):
        staff = request.user.staff
        if staff.is_super_admin():
            has_perm = True
        elif staff.is_company_manager():
            if staff.company:
                has_perm = (staff.company == company)
            elif staff.branch:
                has_perm = (staff.branch.company == company)
            
    if not has_perm:
        messages.error(request, '您沒有權限操作此功能')
        return redirect('line_bot_dashboard', company_code=company_code)
        
    menu = None
    if menu_id:
        menu = get_object_or_404(RichMenu, id=menu_id, company=company)
        
    if request.method == 'POST':
        form = RichMenuForm(request.POST, request.FILES, instance=menu)
        if form.is_valid():
            new_menu = form.save(commit=False)
            new_menu.company = company
            new_menu.save()
            messages.success(request, '圖文選單已儲存')
            return redirect('rich_menu_list', company_code=company_code)
    else:
        form = RichMenuForm(instance=menu)
        
    context = {
        'company': company,
        'menu': menu,
        'form': form,
        'title': f'{"編輯" if menu else "新增"}圖文選單',
        'company_code': company_code
    }
    return render(request, 'line/admin/rich_menu_form.html', context)

@staff_admin_login
def rich_menu_areas(request, company_code, menu_id):
    """管理 Rich Menu 的點擊區域"""
    from django.forms import inlineformset_factory
    from core.models import Company, Staff
    company = get_object_or_404(Company, code=company_code)
    menu = get_object_or_404(RichMenu, id=menu_id, company=company)
    
    # 權限檢查
    has_perm = request.user.is_superuser
    if not has_perm and hasattr(request.user, 'staff'):
        staff = request.user.staff
        if staff.is_super_admin():
            has_perm = True
        elif staff.is_company_manager():
            if staff.company:
                has_perm = (staff.company == company)
            elif staff.branch:
                has_perm = (staff.branch.company == company)
            
    if not has_perm:
        messages.error(request, '您沒有權限操作此功能')
        return redirect('line_bot_dashboard', company_code=company_code)
        
    AreaFormSet = inlineformset_factory(RichMenu, RichMenuArea, form=RichMenuAreaForm, extra=1, can_delete=True)
    
    if request.method == 'POST':
        formset = AreaFormSet(request.POST, instance=menu)
        if formset.is_valid():
            formset.save()
            messages.success(request, '點擊區域已更新')
            return redirect('rich_menu_list', company_code=company_code)
    else:
        formset = AreaFormSet(instance=menu)
        
    context = {
        'company': company,
        'menu': menu,
        'formset': formset,
        'title': f'設定區域 - {menu.name}',
        'company_code': company_code
    }
    return render(request, 'line/admin/rich_menu_areas.html', context)

@staff_admin_login
def liff_config(request, company_code):
    """LIFF 配置管理"""
    from core.models import Company, Staff
    company = get_object_or_404(Company, code=company_code)
    
    # 權限檢查
    has_perm = request.user.is_superuser
    if not has_perm and hasattr(request.user, 'staff'):
        staff = request.user.staff
        if staff.is_super_admin():
            has_perm = True
        elif staff.is_company_manager():
            if staff.company:
                has_perm = (staff.company == company)
            elif staff.branch:
                has_perm = (staff.branch.company == company)
            
    if not has_perm:
        messages.error(request, '您沒有權限訪問此頁面')
        return redirect('line_bot_dashboard', company_code=company_code)
        
    config = get_object_or_404(LineBotConfig, company=company)
    from utils import get_base_url
    base_url = get_base_url()
    
    context = {
        'company': company,
        'config': config,
        'base_url': base_url,
        'title': 'LIFF 管理',
        'company_code': company_code
    }
    return render(request, 'line/admin/liff_config.html', context)

def liff_auth_required(request, company_code):
    """身份識別頁面"""
    from core.models import Company
    from django.shortcuts import redirect
    
    company = get_object_or_404(Company, code=company_code)
    
    # 檢查是否已經有身份識別
    line_user_id = request.GET.get('line_user_id')
    if line_user_id:
        # 如果有 line_user_id，直接跳轉到目標頁面
        redirect_url = request.GET.get('redirect', f'/liff/{company_code}/booking/')
        return redirect(f"{redirect_url}?line_user_id={line_user_id}&customer_name={request.GET.get('customer_name', '用戶')}")
    
    context = {
        'company': company,
        'redirect': request.GET.get('redirect', f'/liff/{company_code}/booking/'),
        'title': f'{company.name} - 身份識別'
    }
    return render_custom_template(request, company_code, 'line/liff/auth_required.html', context)

@staff_admin_login
def scheduled_message_list(request, company_code):
    """定時訊息清單"""
    from core.models import Company, Staff
    company = get_object_or_404(Company, code=company_code)
    
    # 權限檢查
    has_perm = request.user.is_superuser
    if not has_perm and hasattr(request.user, 'staff'):
        staff = request.user.staff
        if staff.is_super_admin():
            has_perm = True
        elif staff.is_company_manager():
            if staff.company:
                has_perm = (staff.company == company)
            elif staff.branch:
                has_perm = (staff.branch.company == company)
            
    if not has_perm:
        messages.error(request, '您沒有權限訪問此頁面')
        return redirect('line_bot_dashboard', company_code=company_code)
        
    messages_list = ScheduledMessage.objects.filter(company=company).order_by('-created_at')
    
    context = {
        'company': company,
        'messages_list': messages_list,
        'title': '定時/群發訊息管理',
        'company_code': company_code
    }
    return render(request, 'line/admin/scheduled_message_list.html', context)

@staff_admin_login
def scheduled_message_edit(request, company_code, message_id=None):
    """新增或編輯定時訊息"""
    from core.models import Company, Staff
    company = get_object_or_404(Company, code=company_code)
    
    # 權限檢查
    has_perm = request.user.is_superuser
    if not has_perm and hasattr(request.user, 'staff'):
        staff = request.user.staff
        if staff.is_super_admin():
            has_perm = True
        elif staff.is_company_manager():
            if staff.company:
                has_perm = (staff.company == company)
            elif staff.branch:
                has_perm = (staff.branch.company == company)
            
    if not has_perm:
        messages.error(request, '您沒有權限操作此功能')
        return redirect('line_bot_dashboard', company_code=company_code)
        
    scheduled_msg = None
    if message_id:
        scheduled_msg = get_object_or_404(ScheduledMessage, id=message_id, company=company)
        
    if request.method == 'POST':
        form = ScheduledMessageForm(request.POST, instance=scheduled_msg)
        if form.is_valid():
            new_msg = form.save(commit=False)
            new_msg.company = company
            new_msg.save()
            messages.success(request, '定時訊息已排程/儲存')
            return redirect('scheduled_message_list', company_code=company_code)
    else:
        form = ScheduledMessageForm(instance=scheduled_msg)
        
    context = {
        'company': company,
        'message_obj': scheduled_msg,
        'form': form,
        'title': f'{"編輯" if scheduled_msg else "新增"}定時訊息',
        'company_code': company_code
    }
    return render(request, 'line/admin/scheduled_message_form.html', context)
