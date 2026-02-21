from celery import shared_task
from django.utils import timezone
from datetime import datetime, timedelta
import requests
import json
import logging

logger = logging.getLogger(__name__)

@shared_task
def send_appointment_reminder(appointment_id: int):
    """發送預約提醒"""
    print(f"[Celery] Reminder sent for appointment {appointment_id}")
    return True

@shared_task
def send_line_broadcast_message(company_code, message_text, target_users=None):
    """發送Line廣播訊息"""
    try:
        from core.models import Company
        from line.models import LineBotConfig, LineUser
        
        # 獲取公司
        company = Company.objects.get(code=company_code)
        
        # 獲取Line Bot配置
        try:
            bot_config = LineBotConfig.objects.get(company=company, is_active=True)
        except LineBotConfig.DoesNotExist:
            logger.error(f"Line Bot配置未找到: {company.name}")
            return {'success': False, 'error': 'Line Bot配置未找到'}
        
        # 獲取目標用戶
        if target_users:
            line_users = LineUser.objects.filter(
                company=company,
                line_user_id__in=target_users,
                is_active=True
            )
        else:
            line_users = LineUser.objects.filter(
                company=company,
                is_active=True
            )
        
        # 發送訊息
        success_count = 0
        failed_count = 0
        
        for line_user in line_users:
            try:
                # 使用Line Messaging API發送訊息
                url = 'https://api.line.me/v2/bot/message/push'
                headers = {
                    'Content-Type': 'application/json',
                    'Authorization': f'Bearer {bot_config.access_token}'
                }
                
                data = {
                    'to': line_user.line_user_id,
                    'messages': [
                        {
                            'type': 'text',
                            'text': message_text
                        }
                    ]
                }
                
                response = requests.post(url, headers=headers, json=data)
                
                if response.status_code == 200:
                    success_count += 1
                    logger.info(f"訊息發送成功: {line_user.line_user_id}")
                else:
                    failed_count += 1
                    logger.error(f"訊息發送失敗: {line_user.line_user_id} - {response.text}")
                    
            except Exception as e:
                failed_count += 1
                logger.error(f"發送訊息時發生錯誤: {line_user.line_user_id} - {str(e)}")
        
        return {
            'success': True,
            'success_count': success_count,
            'failed_count': failed_count,
            'total_count': line_users.count()
        }
        
    except Exception as e:
        logger.error(f"發送廣播訊息時發生錯誤: {str(e)}")
        return {'success': False, 'error': str(e)}

@shared_task
def send_scheduled_line_message(company_code, message_text, send_time, target_users=None):
    """定時發送Line訊息"""
    try:
        from core.models import Company
        from line.models import LineBotConfig, LineUser
        from datetime import datetime
        
        # 解析發送時間
        if isinstance(send_time, str):
            send_datetime = datetime.fromisoformat(send_time.replace('Z', '+00:00'))
        else:
            send_datetime = send_time
        
        # 檢查是否到了發送時間
        now = timezone.now()
        if now < send_datetime:
            # 還沒到發送時間，重新排程
            delay_seconds = (send_datetime - now).total_seconds()
            send_scheduled_line_message.apply_async(
                args=[company_code, message_text, send_time, target_users],
                countdown=delay_seconds
            )
            return {'success': True, 'message': f'訊息已排程在 {send_datetime} 發送'}
        
        # 發送訊息
        result = send_line_broadcast_message(company_code, message_text, target_users)
        return result
        
    except Exception as e:
        logger.error(f"定時發送訊息時發生錯誤: {str(e)}")
        return {'success': False, 'error': str(e)}

@shared_task
def send_daily_reminders():
    """每日發送提醒訊息"""
    try:
        from core.models import Company
        from line.models import LineUser
        
        # 獲取所有公司
        companies = Company.objects.filter(is_active=True)
        
        for company in companies:
            # 獲取該公司的Line用戶
            line_users = LineUser.objects.filter(
                company=company,
                is_active=True
            )
            
            if line_users.exists():
                # 發送每日問候訊息
                message = f"早安！{company.name} 祝您有美好的一天！\n\n今天有預約嗎？需要協助請隨時聯絡我們。"
                send_line_broadcast_message.delay(company.code, message)
        
        return {'success': True, 'message': '每日提醒發送完成'}
        
    except Exception as e:
        logger.error(f"發送每日提醒時發生錯誤: {str(e)}")
        return {'success': False, 'error': str(e)}

@shared_task
def send_appointment_reminders():
    """發送預約提醒"""
    try:
        from core.models import Appointment
        from datetime import timedelta
        
        # 獲取明天和2小時後的預約
        now = timezone.now()
        tomorrow = now + timedelta(days=1)
        two_hours_later = now + timedelta(hours=2)
        
        # 1天前提醒
        tomorrow_appointments = Appointment.objects.filter(
            start_at__date=tomorrow.date(),
            status='confirmed',
            reminded_day_before=False
        )
        
        for appointment in tomorrow_appointments:
            if appointment.customer and hasattr(appointment.customer, 'lineuser_set'):
                line_user = appointment.customer.lineuser_set.filter(is_active=True).first()
                if line_user:
                    message = f"提醒：您明天 {appointment.start_at.strftime('%H:%M')} 在 {appointment.branch.name} 有預約服務：{appointment.service.name}"
                    send_line_broadcast_message.delay(
                        appointment.branch.company.code,
                        message,
                        [line_user.line_user_id]
                    )
                    # 標記為已發送
                    appointment.reminded_day_before = True
                    appointment.save(update_fields=['reminded_day_before'])
        
        # 2小時前提醒 (修正：2小時內且尚未發送)
        upcoming_appointments = Appointment.objects.filter(
            start_at__range=[now, two_hours_later],
            status='confirmed',
            reminded_2h_before=False
        )
        
        for appointment in upcoming_appointments:
            if appointment.customer and hasattr(appointment.customer, 'lineuser_set'):
                line_user = appointment.customer.lineuser_set.filter(is_active=True).first()
                if line_user:
                    message = f"提醒：您 {appointment.start_at.strftime('%H:%M')} 在 {appointment.branch.name} 有預約服務：{appointment.service.name}，請準時到達！"
                    send_line_broadcast_message.delay(
                        appointment.branch.company.code,
                        message,
                        [line_user.line_user_id]
                    )
                    # 標記為已發送
                    appointment.reminded_2h_before = True
                    appointment.save(update_fields=['reminded_2h_before'])
        
        return {'success': True, 'message': '預約提醒發送完成'}
        
    except Exception as e:
        logger.error(f"發送預約提醒時發生錯誤: {str(e)}")
        return {'success': False, 'error': str(e)}

@shared_task
def process_scheduled_messages():
    """處理定時訊息 - 修正版本"""
    try:
        from line.scheduled_message_models import ScheduledMessage
        from django.utils import timezone
        
        now = timezone.now()
        
        # 獲取需要發送的定時訊息
        messages = ScheduledMessage.objects.filter(
            status__in=['pending', 'scheduled'],
            send_time__lte=now
        )
        
        processed_count = 0
        for message in messages:
            try:
                # 直接執行發送任務（不使用異步）
                result = send_line_broadcast_message.apply(
                    args=[
                        message.company.code,
                        message.message_content,
                        message.target_user_ids
                    ]
                )
                
                if result.successful():
                    task_result = result.result
                    # 更新訊息狀態
                    message.status = 'sent'
                    message.sent_at = now
                    message.sent_count = task_result.get('success_count', 0)
                    message.failed_count = task_result.get('failed_count', 0)
                    message.celery_task_id = result.id
                    message.save()
                    
                    processed_count += 1
                    logger.info(f"已處理定時訊息: {message.name} - 成功發送: {task_result.get('success_count', 0)}")
                else:
                    # 更新為失敗狀態
                    message.status = 'failed'
                    message.error_message = str(result.traceback)
                    message.save()
                    logger.error(f"處理定時訊息失敗 {message.name}: {result.traceback}")
                
            except Exception as e:
                # 更新為失敗狀態
                message.status = 'failed'
                message.error_message = str(e)
                message.save()
                logger.error(f"處理定時訊息失敗 {message.name}: {str(e)}")
        
        logger.info(f"已處理 {processed_count} 個定時訊息")
        return {'success': True, 'processed_count': processed_count}
        
    except Exception as e:
        logger.error(f"處理定時訊息任務失敗: {str(e)}")
        return {'success': False, 'error': str(e)}