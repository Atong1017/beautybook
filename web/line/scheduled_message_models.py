from django.db import models
from django.utils import timezone
from datetime import datetime, timedelta


class ScheduledMessage(models.Model):
    """定時發送訊息模型"""
    STATUS_CHOICES = [
        ('pending', '等待發送'),
        ('scheduled', '已排程'),
        ('sent', '已發送'),
        ('failed', '發送失敗'),
        ('cancelled', '已取消'),
    ]
    
    MESSAGE_TYPE_CHOICES = [
        ('text', '文字訊息'),
        ('image', '圖片訊息'),
        ('template', '模板訊息'),
        ('flex', 'Flex訊息'),
    ]
    
    company = models.ForeignKey('core.Company', on_delete=models.CASCADE, verbose_name="所屬公司")
    name = models.CharField(max_length=100, verbose_name="任務名稱")
    message_type = models.CharField(max_length=20, choices=MESSAGE_TYPE_CHOICES, default='text', verbose_name="訊息類型")
    message_content = models.TextField(verbose_name="訊息內容")
    
    # 發送時間設定
    send_time = models.DateTimeField(verbose_name="發送時間")
    is_recurring = models.BooleanField(default=False, verbose_name="是否重複")
    recurring_type = models.CharField(
        max_length=20,
        choices=[
            ('daily', '每日'),
            ('weekly', '每週'),
            ('monthly', '每月'),
        ],
        blank=True,
        null=True,
        verbose_name="重複類型"
    )
    
    # 目標用戶設定
    target_all_users = models.BooleanField(default=True, verbose_name="發送給所有用戶")
    target_user_ids = models.JSONField(default=list, blank=True, verbose_name="目標用戶ID列表")
    target_user_tags = models.JSONField(default=list, blank=True, verbose_name="目標用戶標籤")
    
    # 狀態和結果
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='pending', verbose_name="狀態")
    celery_task_id = models.CharField(max_length=100, blank=True, null=True, verbose_name="Celery任務ID")
    sent_count = models.IntegerField(default=0, verbose_name="發送成功數量")
    failed_count = models.IntegerField(default=0, verbose_name="發送失敗數量")
    error_message = models.TextField(blank=True, null=True, verbose_name="錯誤訊息")
    
    # 時間記錄
    created_at = models.DateTimeField(auto_now_add=True, verbose_name="建立時間")
    updated_at = models.DateTimeField(auto_now=True, verbose_name="更新時間")
    sent_at = models.DateTimeField(blank=True, null=True, verbose_name="發送時間")
    
    class Meta:
        verbose_name = "定時訊息"
        verbose_name_plural = "定時訊息"
        ordering = ['-created_at']
    
    def __str__(self):
        return f"{self.company.name} - {self.name}"
    
    def save(self, *args, **kwargs):
        # 如果是新建且狀態為pending，自動排程
        if self.pk is None and self.status == 'pending':
            self.schedule_message()
        super().save(*args, **kwargs)
    
    def schedule_message(self):
        """排程訊息發送"""
        try:
            from core.tasks import send_scheduled_line_message
            
            # 計算延遲時間
            now = timezone.now()
            delay_seconds = (self.send_time - now).total_seconds()
            
            if delay_seconds > 0:
                # 排程任務
                task = send_scheduled_line_message.apply_async(
                    args=[
                        self.company.code,
                        self.message_content,
                        self.send_time.isoformat(),
                        self.target_user_ids if not self.target_all_users else None
                    ],
                    countdown=delay_seconds
                )
                
                self.celery_task_id = task.id
                self.status = 'scheduled'
                return True
            else:
                # 立即發送
                self.send_now()
                return True
                
        except Exception as e:
            self.status = 'failed'
            self.error_message = str(e)
            return False
    
    def send_now(self):
        """立即發送訊息"""
        try:
            from core.tasks import send_line_broadcast_message
            
            # 發送訊息
            result = send_line_broadcast_message.delay(
                self.company.code,
                self.message_content,
                self.target_user_ids if not self.target_all_users else None
            )
            
            # 更新狀態
            self.celery_task_id = result.id
            self.status = 'sent'
            self.sent_at = timezone.now()
            
            return True
            
        except Exception as e:
            self.status = 'failed'
            self.error_message = str(e)
            return False
    
    def cancel(self):
        """取消排程"""
        if self.celery_task_id and self.status == 'scheduled':
            try:
                from celery import current_app
                current_app.control.revoke(self.celery_task_id, terminate=True)
            except:
                pass
        
        self.status = 'cancelled'
        self.save()
    
    @property
    def is_overdue(self):
        """檢查是否已過期"""
        return self.send_time < timezone.now() and self.status in ['pending', 'scheduled']


class MessageTemplate(models.Model):
    """訊息模板模型"""
    TEMPLATE_TYPE_CHOICES = [
        ('greeting', '問候訊息'),
        ('reminder', '提醒訊息'),
        ('promotion', '促銷訊息'),
        ('birthday', '生日祝福'),
        ('custom', '自訂模板'),
    ]
    
    company = models.ForeignKey('core.Company', on_delete=models.CASCADE, verbose_name="所屬公司")
    name = models.CharField(max_length=100, verbose_name="模板名稱")
    template_type = models.CharField(max_length=20, choices=TEMPLATE_TYPE_CHOICES, verbose_name="模板類型")
    subject = models.CharField(max_length=200, verbose_name="主旨")
    content = models.TextField(verbose_name="內容")
    
    # 變數說明
    variables = models.JSONField(default=list, blank=True, verbose_name="可用變數")
    
    # 狀態
    is_active = models.BooleanField(default=True, verbose_name="是否啟用")
    usage_count = models.IntegerField(default=0, verbose_name="使用次數")
    
    created_at = models.DateTimeField(auto_now_add=True, verbose_name="建立時間")
    updated_at = models.DateTimeField(auto_now=True, verbose_name="更新時間")
    
    class Meta:
        verbose_name = "訊息模板"
        verbose_name_plural = "訊息模板"
        ordering = ['-created_at']
    
    def __str__(self):
        return f"{self.company.name} - {self.name}"
    
    def render_content(self, variables=None):
        """渲染模板內容"""
        if variables is None:
            variables = {}
        
        content = self.content
        subject = self.subject
        
        # 替換變數
        for key, value in variables.items():
            content = content.replace(f'{{{key}}}', str(value))
            subject = subject.replace(f'{{{key}}}', str(value))
        
        return {
            'subject': subject,
            'content': content
        }


class LineUserTag(models.Model):
    """Line用戶標籤模型"""
    company = models.ForeignKey('core.Company', on_delete=models.CASCADE, verbose_name="所屬公司")
    name = models.CharField(max_length=50, verbose_name="標籤名稱")
    description = models.TextField(blank=True, verbose_name="標籤描述")
    color = models.CharField(max_length=7, default='#007bff', verbose_name="標籤顏色")
    
    # 條件設定
    conditions = models.JSONField(default=dict, verbose_name="標籤條件")
    
    is_active = models.BooleanField(default=True, verbose_name="是否啟用")
    created_at = models.DateTimeField(auto_now_add=True, verbose_name="建立時間")
    
    class Meta:
        verbose_name = "用戶標籤"
        verbose_name_plural = "用戶標籤"
        unique_together = ['company', 'name']
    
    def __str__(self):
        return f"{self.company.name} - {self.name}"
    
    def get_tagged_users(self):
        """獲取符合標籤條件的用戶"""
        from .models import LineUser
        
        users = LineUser.objects.filter(company=self.company, is_active=True)
        
        # 根據條件篩選用戶
        if self.conditions:
            # 例如：註冊時間、最後活動時間、預約次數等條件
            pass
        
        return users


class MessageCampaign(models.Model):
    """訊息活動模型"""
    STATUS_CHOICES = [
        ('draft', '草稿'),
        ('scheduled', '已排程'),
        ('running', '進行中'),
        ('completed', '已完成'),
        ('paused', '已暫停'),
        ('cancelled', '已取消'),
    ]
    
    company = models.ForeignKey('core.Company', on_delete=models.CASCADE, verbose_name="所屬公司")
    name = models.CharField(max_length=100, verbose_name="活動名稱")
    description = models.TextField(blank=True, verbose_name="活動描述")
    
    # 活動設定
    start_time = models.DateTimeField(verbose_name="開始時間")
    end_time = models.DateTimeField(blank=True, null=True, verbose_name="結束時間")
    message_template = models.ForeignKey(MessageTemplate, on_delete=models.CASCADE, verbose_name="訊息模板")
    
    # 發送設定
    send_frequency = models.CharField(
        max_length=20,
        choices=[
            ('once', '一次性'),
            ('daily', '每日'),
            ('weekly', '每週'),
            ('custom', '自訂'),
        ],
        default='once',
        verbose_name="發送頻率"
    )
    send_interval = models.IntegerField(default=1, verbose_name="發送間隔")
    
    # 目標設定
    target_tags = models.ManyToManyField(LineUserTag, blank=True, verbose_name="目標標籤")
    target_all_users = models.BooleanField(default=False, verbose_name="目標所有用戶")
    
    # 狀態和統計
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='draft', verbose_name="狀態")
    total_sent = models.IntegerField(default=0, verbose_name="總發送數")
    total_delivered = models.IntegerField(default=0, verbose_name="總送達數")
    total_opened = models.IntegerField(default=0, verbose_name="總開啟數")
    
    created_at = models.DateTimeField(auto_now_add=True, verbose_name="建立時間")
    updated_at = models.DateTimeField(auto_now=True, verbose_name="更新時間")
    
    class Meta:
        verbose_name = "訊息活動"
        verbose_name_plural = "訊息活動"
        ordering = ['-created_at']
    
    def __str__(self):
        return f"{self.company.name} - {self.name}"
    
    def start_campaign(self):
        """開始活動"""
        if self.status == 'draft':
            self.status = 'scheduled'
            self.save()
            
            # 排程第一次發送
            self.schedule_next_send()
    
    def schedule_next_send(self):
        """排程下次發送"""
        if self.status not in ['scheduled', 'running']:
            return
        
        # 根據頻率計算下次發送時間
        now = timezone.now()
        if self.send_frequency == 'daily':
            next_send = now + timedelta(days=self.send_interval)
        elif self.send_frequency == 'weekly':
            next_send = now + timedelta(weeks=self.send_interval)
        else:
            next_send = now + timedelta(hours=self.send_interval)
        
        # 檢查是否超過結束時間
        if self.end_time and next_send > self.end_time:
            self.status = 'completed'
            self.save()
            return
        
        # 建立排程任務
        scheduled_message = ScheduledMessage.objects.create(
            company=self.company,
            name=f"{self.name} - {next_send.strftime('%Y-%m-%d %H:%M')}",
            message_content=self.message_template.content,
            send_time=next_send,
            target_all_users=self.target_all_users,
            target_user_tags=','.join([tag.name for tag in self.target_tags.all()])
        )
        
        return scheduled_message

