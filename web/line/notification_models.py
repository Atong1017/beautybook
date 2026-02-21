from django.db import models
from django.contrib.auth.models import User


class NotificationTemplate(models.Model):
    """通知模板模型"""
    NOTIFICATION_TYPE_CHOICES = [
        ('appointment_created', '預約建立'),
        ('appointment_modified', '預約修改'),
        ('appointment_cancelled', '預約取消'),
        ('appointment_reminder', '預約提醒'),
        ('appointment_completed', '預約完成'),
        ('birthday_wish', '生日祝福'),
        ('promotion', '優惠活動'),
    ]
    
    CHANNEL_CHOICES = [
        ('email', 'Email'),
        ('line_bot', 'LINE Bot'),
        ('sms', '簡訊'),
        ('system', '系統內通知'),
    ]
    
    name = models.CharField(max_length=100, verbose_name="模板名稱")
    notification_type = models.CharField(max_length=30, choices=NOTIFICATION_TYPE_CHOICES, verbose_name="通知類型")
    channel = models.CharField(max_length=10, choices=CHANNEL_CHOICES, verbose_name="通知管道")
    subject = models.CharField(max_length=200, verbose_name="主旨")
    content = models.TextField(verbose_name="內容")
    is_active = models.BooleanField(default=True, verbose_name="是否啟用")
    created_at = models.DateTimeField(auto_now_add=True, verbose_name="建立時間")
    updated_at = models.DateTimeField(auto_now=True, verbose_name="更新時間")
    
    class Meta:
        verbose_name = "通知模板"
        verbose_name_plural = "通知模板"
        unique_together = ['notification_type', 'channel']
    
    def __str__(self):
        return f"{self.get_notification_type_display()} - {self.get_channel_display()}"


class NotificationLog(models.Model):
    """通知記錄模型"""
    STATUS_CHOICES = [
        ('pending', '待發送'),
        ('sent', '已發送'),
        ('failed', '發送失敗'),
        ('delivered', '已送達'),
    ]
    
    template = models.ForeignKey(NotificationTemplate, on_delete=models.CASCADE, verbose_name="通知模板")
    recipient_type = models.CharField(max_length=20, choices=[
        ('customer', '客戶'),
        ('staff', '員工'),
        ('admin', '管理員'),
    ], verbose_name="收件人類型")
    recipient_id = models.CharField(max_length=100, verbose_name="收件人ID")
    recipient_email = models.EmailField(blank=True, null=True, verbose_name="收件人Email")
    recipient_phone = models.CharField(max_length=20, blank=True, null=True, verbose_name="收件人電話")
    subject = models.CharField(max_length=200, verbose_name="主旨")
    content = models.TextField(verbose_name="內容")
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='pending', verbose_name="狀態")
    error_message = models.TextField(blank=True, null=True, verbose_name="錯誤訊息")
    sent_at = models.DateTimeField(blank=True, null=True, verbose_name="發送時間")
    delivered_at = models.DateTimeField(blank=True, null=True, verbose_name="送達時間")
    created_at = models.DateTimeField(auto_now_add=True, verbose_name="建立時間")
    
    # 關聯資料
    appointment = models.ForeignKey('core.Appointment', on_delete=models.SET_NULL, null=True, blank=True, verbose_name="相關預約")
    company = models.ForeignKey('core.Company', on_delete=models.CASCADE, verbose_name="所屬公司")
    
    class Meta:
        verbose_name = "通知記錄"
        verbose_name_plural = "通知記錄"
        ordering = ['-created_at']
    
    def __str__(self):
        return f"{self.template.name} - {self.recipient_type} - {self.status}"


class NotificationSettings(models.Model):
    """通知設定模型"""
    company = models.OneToOneField('core.Company', on_delete=models.CASCADE, verbose_name="所屬公司")
    
    # Email 設定
    email_enabled = models.BooleanField(default=True, verbose_name="啟用Email通知")
    email_smtp_host = models.CharField(max_length=100, blank=True, verbose_name="SMTP主機")
    email_smtp_port = models.IntegerField(default=587, verbose_name="SMTP埠號")
    email_username = models.EmailField(blank=True, verbose_name="Email帳號")
    email_password = models.CharField(max_length=200, blank=True, verbose_name="Email密碼")
    email_use_tls = models.BooleanField(default=True, verbose_name="使用TLS")
    
    # LINE Bot 設定
    line_bot_enabled = models.BooleanField(default=True, verbose_name="啟用LINE Bot通知")
    line_bot_channel_access_token = models.CharField(max_length=200, blank=True, verbose_name="LINE Bot Channel Access Token")
    
    # 簡訊設定
    sms_enabled = models.BooleanField(default=False, verbose_name="啟用簡訊通知")
    sms_api_key = models.CharField(max_length=200, blank=True, verbose_name="簡訊API金鑰")
    sms_api_url = models.URLField(blank=True, verbose_name="簡訊API網址")
    
    # 通知偏好
    notify_appointment_created = models.BooleanField(default=True, verbose_name="預約建立通知")
    notify_appointment_modified = models.BooleanField(default=True, verbose_name="預約修改通知")
    notify_appointment_cancelled = models.BooleanField(default=True, verbose_name="預約取消通知")
    notify_appointment_reminder = models.BooleanField(default=True, verbose_name="預約提醒通知")
    notify_birthday_wish = models.BooleanField(default=True, verbose_name="生日祝福通知")
    notify_promotion = models.BooleanField(default=True, verbose_name="優惠活動通知")
    
    # 提醒時間設定
    reminder_1day = models.BooleanField(default=True, verbose_name="1天前提醒")
    reminder_2hours = models.BooleanField(default=True, verbose_name="2小時前提醒")
    
    created_at = models.DateTimeField(auto_now_add=True, verbose_name="建立時間")
    updated_at = models.DateTimeField(auto_now=True, verbose_name="更新時間")
    
    class Meta:
        verbose_name = "通知設定"
        verbose_name_plural = "通知設定"
    
    def __str__(self):
        return f"{self.company.name} - 通知設定"
