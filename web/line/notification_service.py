import smtplib
import requests
import json
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from django.conf import settings
from django.utils import timezone
from django.template import Template, Context
from .notification_models import NotificationTemplate, NotificationLog, NotificationSettings
from core.models import Company


class NotificationService:
    """通知服務類"""
    
    def __init__(self, company_code):
        self.company = Company.objects.get(code=company_code)
        self.settings = self._get_notification_settings()
    
    def _get_notification_settings(self):
        """獲取通知設定"""
        try:
            return NotificationSettings.objects.get(company=self.company)
        except NotificationSettings.DoesNotExist:
            # 創建預設設定
            return NotificationSettings.objects.create(company=self.company)
    
    def send_notification(self, notification_type, recipient_data, appointment=None, template_vars=None):
        """發送通知"""
        if template_vars is None:
            template_vars = {}
        
        # 獲取所有啟用的通知模板
        templates = NotificationTemplate.objects.filter(
            notification_type=notification_type,
            is_active=True
        )
        
        results = []
        
        for template in templates:
            # 檢查該管道是否啟用
            if not self._is_channel_enabled(template.channel, notification_type):
                continue
            
            # 渲染模板內容
            rendered_content = self._render_template(template, template_vars)
            
            # 創建通知記錄
            notification_log = NotificationLog.objects.create(
                template=template,
                recipient_type=recipient_data.get('type', 'customer'),
                recipient_id=recipient_data.get('id', ''),
                recipient_email=recipient_data.get('email', ''),
                recipient_phone=recipient_data.get('phone', ''),
                subject=rendered_content['subject'],
                content=rendered_content['content'],
                appointment=appointment,
                company=self.company
            )
            
            # 發送通知
            try:
                if template.channel == 'email':
                    result = self._send_email(notification_log, recipient_data)
                elif template.channel == 'line_bot':
                    result = self._send_line_bot(notification_log, recipient_data)
                elif template.channel == 'sms':
                    result = self._send_sms(notification_log, recipient_data)
                elif template.channel == 'system':
                    result = self._send_system(notification_log, recipient_data)
                else:
                    result = {'success': False, 'error': '不支援的通知管道'}
                
                # 更新通知記錄狀態
                if result['success']:
                    notification_log.status = 'sent'
                    notification_log.sent_at = timezone.now()
                else:
                    notification_log.status = 'failed'
                    notification_log.error_message = result.get('error', '未知錯誤')
                
                notification_log.save()
                results.append(result)
                
            except Exception as e:
                notification_log.status = 'failed'
                notification_log.error_message = str(e)
                notification_log.save()
                results.append({'success': False, 'error': str(e)})
        
        return results
    
    def _is_channel_enabled(self, channel, notification_type):
        """檢查通知管道是否啟用"""
        if channel == 'email' and not self.settings.email_enabled:
            return False
        elif channel == 'line_bot' and not self.settings.line_bot_enabled:
            return False
        elif channel == 'sms' and not self.settings.sms_enabled:
            return False
        
        # 檢查特定通知類型是否啟用
        if notification_type == 'appointment_created' and not self.settings.notify_appointment_created:
            return False
        elif notification_type == 'appointment_modified' and not self.settings.notify_appointment_modified:
            return False
        elif notification_type == 'appointment_cancelled' and not self.settings.notify_appointment_cancelled:
            return False
        elif notification_type == 'appointment_reminder' and not self.settings.notify_appointment_reminder:
            return False
        elif notification_type == 'birthday_wish' and not self.settings.notify_birthday_wish:
            return False
        elif notification_type == 'promotion' and not self.settings.notify_promotion:
            return False
        
        return True
    
    def _render_template(self, template, template_vars):
        """渲染模板內容"""
        # 預設變數
        default_vars = {
            'company_name': self.company.name,
            'company_phone': self.company.contact_phone,
            'company_email': self.company.contact_email,
            'current_time': timezone.now().strftime('%Y-%m-%d %H:%M:%S'),
        }
        
        # 合併變數
        context_vars = {**default_vars, **template_vars}
        
        # 渲染主旨和內容
        subject_template = Template(template.subject)
        content_template = Template(template.content)
        
        context = Context(context_vars)
        
        return {
            'subject': subject_template.render(context),
            'content': content_template.render(context)
        }
    
    def _send_email(self, notification_log, recipient_data):
        """發送 Email 通知"""
        try:
            if not self.settings.email_username or not self.settings.email_password:
                return {'success': False, 'error': 'Email 設定不完整'}
            
            # 建立 SMTP 連線
            server = smtplib.SMTP(self.settings.email_smtp_host, self.settings.email_smtp_port)
            
            if self.settings.email_use_tls:
                server.starttls()
            
            server.login(self.settings.email_username, self.settings.email_password)
            
            # 建立郵件
            msg = MIMEMultipart()
            msg['From'] = self.settings.email_username
            msg['To'] = recipient_data.get('email', '')
            msg['Subject'] = notification_log.subject
            
            msg.attach(MIMEText(notification_log.content, 'html', 'utf-8'))
            
            # 發送郵件
            server.send_message(msg)
            server.quit()
            
            return {'success': True, 'message': 'Email 發送成功'}
            
        except Exception as e:
            return {'success': False, 'error': f'Email 發送失敗: {str(e)}'}
    
    def _send_line_bot(self, notification_log, recipient_data):
        """使用 LINE Bot API 發送通知"""
        try:
            if not self.settings.line_bot_channel_access_token:
                return {'success': False, 'error': 'LINE Bot Channel Access Token 未設定'}
            
            # 檢查是否有 LINE 用戶 ID
            line_user_id = recipient_data.get('line_user_id')
            if not line_user_id:
                return {'success': False, 'error': 'LINE 用戶 ID 未提供'}
            
            # LINE Messaging API
            url = 'https://api.line.me/v2/bot/message/push'
            headers = {
                'Content-Type': 'application/json',
                'Authorization': f'Bearer {self.settings.line_bot_channel_access_token}'
            }
            
            # 建立文字訊息
            message_text = f"{notification_log.subject}\n\n{notification_log.content}"
            
            data = {
                'to': line_user_id,
                'messages': [
                    {
                        'type': 'text',
                        'text': message_text
                    }
                ]
            }
            
            response = requests.post(url, headers=headers, json=data)
            
            if response.status_code == 200:
                return {'success': True, 'message': 'LINE Bot 通知發送成功'}
            else:
                return {'success': False, 'error': f'LINE Bot 通知發送失敗: {response.text}'}
                
        except Exception as e:
            return {'success': False, 'error': f'LINE Bot 通知發送失敗: {str(e)}'}
    
    def _send_sms(self, notification_log, recipient_data):
        """發送簡訊通知"""
        try:
            if not self.settings.sms_api_key or not self.settings.sms_api_url:
                return {'success': False, 'error': '簡訊 API 設定不完整'}
            
            # 簡訊 API 呼叫（這裡需要根據實際的簡訊服務商 API 調整）
            data = {
                'api_key': self.settings.sms_api_key,
                'phone': recipient_data.get('phone', ''),
                'message': f"{notification_log.subject}\n{notification_log.content}"
            }
            
            response = requests.post(self.settings.sms_api_url, json=data)
            
            if response.status_code == 200:
                return {'success': True, 'message': '簡訊發送成功'}
            else:
                return {'success': False, 'error': f'簡訊發送失敗: {response.text}'}
                
        except Exception as e:
            return {'success': False, 'error': f'簡訊發送失敗: {str(e)}'}
    
    def _send_system(self, notification_log, recipient_data):
        """發送系統內通知"""
        # 系統內通知通常只是記錄，不需要實際發送
        return {'success': True, 'message': '系統內通知已記錄'}
    
    def send_appointment_created(self, appointment):
        """發送預約建立通知"""
        # 客戶通知
        customer_data = {
            'type': 'customer',
            'id': str(appointment.customer.id),
            'email': appointment.customer.email,
            'phone': appointment.customer.phone,
        }
        
        template_vars = {
            'customer_name': appointment.customer.name,
            'appointment_date': appointment.start_at.strftime('%Y年%m月%d日'),
            'appointment_time': appointment.start_at.strftime('%H:%M'),
            'service_name': appointment.service.name,
            'staff_name': f"{appointment.staff.user.first_name}{appointment.staff.user.last_name}",
            'branch_name': appointment.branch.name,
            'branch_address': appointment.branch.address,
        }
        
        # 發送給客戶
        self.send_notification('appointment_created', customer_data, appointment, template_vars)
        
        # 發送給員工
        staff_data = {
            'type': 'staff',
            'id': str(appointment.staff.id),
            'email': appointment.staff.user.email,
            'phone': getattr(appointment.staff, 'phone', ''),
        }
        
        self.send_notification('appointment_created', staff_data, appointment, template_vars)
    
    def send_appointment_cancelled(self, appointment):
        """發送預約取消通知"""
        # 客戶通知
        customer_data = {
            'type': 'customer',
            'id': str(appointment.customer.id),
            'email': appointment.customer.email,
            'phone': appointment.customer.phone,
        }
        
        template_vars = {
            'customer_name': appointment.customer.name,
            'appointment_date': appointment.start_at.strftime('%Y年%m月%d日'),
            'appointment_time': appointment.start_at.strftime('%H:%M'),
            'service_name': appointment.service.name,
            'staff_name': f"{appointment.staff.user.first_name}{appointment.staff.user.last_name}",
            'branch_name': appointment.branch.name,
        }
        
        # 發送給客戶
        self.send_notification('appointment_cancelled', customer_data, appointment, template_vars)
        
        # 發送給員工
        staff_data = {
            'type': 'staff',
            'id': str(appointment.staff.id),
            'email': appointment.staff.user.email,
            'phone': getattr(appointment.staff, 'phone', ''),
        }
        
        self.send_notification('appointment_cancelled', staff_data, appointment, template_vars)
    
    def send_appointment_modified(self, appointment, old_appointment_data):
        """發送預約修改通知"""
        # 客戶通知
        customer_data = {
            'type': 'customer',
            'id': str(appointment.customer.id),
            'email': appointment.customer.email,
            'phone': appointment.customer.phone,
        }
        
        template_vars = {
            'customer_name': appointment.customer.name,
            'appointment_date': appointment.start_at.strftime('%Y年%m月%d日'),
            'appointment_time': appointment.start_at.strftime('%H:%M'),
            'old_appointment_date': old_appointment_data.get('date', ''),
            'old_appointment_time': old_appointment_data.get('time', ''),
            'service_name': appointment.service.name,
            'staff_name': f"{appointment.staff.user.first_name}{appointment.staff.user.last_name}",
            'branch_name': appointment.branch.name,
        }
        
        # 發送給客戶
        self.send_notification('appointment_modified', customer_data, appointment, template_vars)
        
        # 發送給員工
        staff_data = {
            'type': 'staff',
            'id': str(appointment.staff.id),
            'email': appointment.staff.user.email,
            'phone': getattr(appointment.staff, 'phone', ''),
        }
        
        self.send_notification('appointment_modified', staff_data, appointment, template_vars)
    
    def send_appointment_completed(self, appointment):
        """發送預約完成通知"""
        # 客戶通知
        customer_data = {
            'type': 'customer',
            'id': str(appointment.customer.id),
            'email': appointment.customer.email,
            'phone': appointment.customer.phone,
        }
        
        # 計算獲得的積分
        points_earned = 0
        if appointment.service and appointment.service.price:
            points_earned = int(appointment.service.price / 100)
        
        template_vars = {
            'customer_name': appointment.customer.name,
            'appointment_date': appointment.start_at.strftime('%Y年%m月%d日'),
            'appointment_time': appointment.start_at.strftime('%H:%M'),
            'service_name': appointment.service.name if appointment.service else '未指定',
            'staff_name': f"{appointment.staff.user.first_name}{appointment.staff.user.last_name}",
            'points_earned': points_earned,
            'total_points': appointment.customer.points,
            'branch_name': appointment.branch.name,
            'company_name': appointment.branch.company.name
        }
        
        self.send_notification('appointment_completed', customer_data, appointment, template_vars)
        
        # 發送給員工
        staff_data = {
            'type': 'staff',
            'id': str(appointment.staff.id),
            'email': appointment.staff.user.email,
            'phone': getattr(appointment.staff, 'phone', ''),
        }
        
        self.send_notification('appointment_completed', staff_data, appointment, template_vars)
