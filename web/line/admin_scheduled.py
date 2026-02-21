"""
定時訊息管理 Admin 配置

這個檔案包含定時訊息相關的Django Admin配置
"""

from django.contrib import admin
from django.utils.html import format_html

# 嘗試導入定時訊息模型
try:
    from .scheduled_message_models import ScheduledMessage, MessageTemplate, LineUserTag, MessageCampaign
    SCHEDULED_MODELS_AVAILABLE = True
except ImportError:
    SCHEDULED_MODELS_AVAILABLE = False

if SCHEDULED_MODELS_AVAILABLE:
    
    @admin.register(ScheduledMessage)
    class ScheduledMessageAdmin(admin.ModelAdmin):
        list_display = ['name', 'company', 'message_type', 'send_time', 'status_badge', 'sent_count', 'failed_count', 'created_at']
        list_filter = ['company', 'status', 'message_type', 'is_recurring', 'created_at']
        search_fields = ['name', 'message_content', 'company__name']
        readonly_fields = ['celery_task_id', 'sent_count', 'failed_count', 'sent_at', 'created_at', 'updated_at']
        date_hierarchy = 'send_time'
        
        fieldsets = (
            ('基本資訊', {
                'fields': ('company', 'name', 'message_type', 'message_content')
            }),
            ('發送設定', {
                'fields': ('send_time', 'is_recurring', 'recurring_type')
            }),
            ('目標用戶', {
                'fields': ('target_all_users', 'target_user_ids', 'target_user_tags')
            }),
            ('狀態和結果', {
                'fields': ('status', 'celery_task_id', 'sent_count', 'failed_count', 'error_message', 'sent_at')
            }),
            ('時間記錄', {
                'fields': ('created_at', 'updated_at'),
                'classes': ('collapse',)
            }),
        )
        
        actions = ['cancel_messages', 'send_now']
        
        def status_badge(self, obj):
            """顯示狀態徽章"""
            colors = {
                'pending': 'orange',
                'scheduled': 'blue', 
                'sent': 'green',
                'failed': 'red',
                'cancelled': 'gray'
            }
            color = colors.get(obj.status, 'gray')
            return format_html(
                '<span style="color: {}; font-weight: bold;">{}</span>',
                color,
                obj.get_status_display()
            )
        status_badge.short_description = '狀態'
        
        def cancel_messages(self, request, queryset):
            """取消選中的排程訊息"""
            count = 0
            for message in queryset:
                if message.status in ['pending', 'scheduled']:
                    message.cancel()
                    count += 1
            self.message_user(request, f'已取消 {count} 個排程訊息')
        cancel_messages.short_description = "取消選中的排程訊息"
        
        def send_now(self, request, queryset):
            """立即發送選中的訊息"""
            count = 0
            for message in queryset:
                if message.status in ['pending', 'scheduled']:
                    if message.send_now():
                        count += 1
            self.message_user(request, f'已立即發送 {count} 個訊息')
        send_now.short_description = "立即發送選中的訊息"
    
    @admin.register(MessageTemplate)
    class MessageTemplateAdmin(admin.ModelAdmin):
        list_display = ['name', 'company', 'template_type', 'usage_count', 'is_active', 'created_at']
        list_filter = ['company', 'template_type', 'is_active', 'created_at']
        search_fields = ['name', 'subject', 'content', 'company__name']
        readonly_fields = ['usage_count', 'created_at', 'updated_at']
        
        fieldsets = (
            ('基本資訊', {
                'fields': ('company', 'name', 'template_type', 'is_active')
            }),
            ('模板內容', {
                'fields': ('subject', 'content', 'variables')
            }),
            ('統計資訊', {
                'fields': ('usage_count', 'created_at', 'updated_at'),
                'classes': ('collapse',)
            }),
        )
        
        actions = ['activate_templates', 'deactivate_templates']
        
        def activate_templates(self, request, queryset):
            """啟用選中的模板"""
            count = queryset.update(is_active=True)
            self.message_user(request, f'已啟用 {count} 個模板')
        activate_templates.short_description = "啟用選中的模板"
        
        def deactivate_templates(self, request, queryset):
            """停用選中的模板"""
            count = queryset.update(is_active=False)
            self.message_user(request, f'已停用 {count} 個模板')
        deactivate_templates.short_description = "停用選中的模板"
    
    @admin.register(LineUserTag)
    class LineUserTagAdmin(admin.ModelAdmin):
        list_display = ['name', 'company', 'color_display', 'is_active', 'created_at']
        list_filter = ['company', 'is_active', 'created_at']
        search_fields = ['name', 'description', 'company__name']
        readonly_fields = ['created_at']
        
        fieldsets = (
            ('基本資訊', {
                'fields': ('company', 'name', 'description', 'is_active')
            }),
            ('外觀設定', {
                'fields': ('color',)
            }),
            ('標籤條件', {
                'fields': ('conditions',),
                'classes': ('collapse',)
            }),
            ('時間記錄', {
                'fields': ('created_at',),
                'classes': ('collapse',)
            }),
        )
        
        def color_display(self, obj):
            """顯示顏色"""
            return format_html(
                '<span style="background-color: {}; color: white; padding: 2px 6px; border-radius: 3px;">{}</span>',
                obj.color,
                obj.color
            )
        color_display.short_description = '顏色'
    
    @admin.register(MessageCampaign)
    class MessageCampaignAdmin(admin.ModelAdmin):
        list_display = ['name', 'company', 'status', 'start_time', 'send_frequency', 'total_sent', 'created_at']
        list_filter = ['company', 'status', 'send_frequency', 'created_at']
        search_fields = ['name', 'description', 'company__name']
        readonly_fields = ['total_sent', 'total_delivered', 'total_opened', 'created_at', 'updated_at']
        date_hierarchy = 'start_time'
        
        fieldsets = (
            ('基本資訊', {
                'fields': ('company', 'name', 'description', 'status')
            }),
            ('活動設定', {
                'fields': ('start_time', 'end_time', 'message_template')
            }),
            ('發送設定', {
                'fields': ('send_frequency', 'send_interval')
            }),
            ('目標設定', {
                'fields': ('target_tags', 'target_all_users')
            }),
            ('統計資訊', {
                'fields': ('total_sent', 'total_delivered', 'total_opened'),
                'classes': ('collapse',)
            }),
            ('時間記錄', {
                'fields': ('created_at', 'updated_at'),
                'classes': ('collapse',)
            }),
        )
        
        actions = ['start_campaigns', 'pause_campaigns', 'stop_campaigns']
        
        def start_campaigns(self, request, queryset):
            """開始選中的活動"""
            count = 0
            for campaign in queryset:
                if campaign.status == 'draft':
                    campaign.start_campaign()
                    count += 1
            self.message_user(request, f'已開始 {count} 個活動')
        start_campaigns.short_description = "開始選中的活動"
        
        def pause_campaigns(self, request, queryset):
            """暫停選中的活動"""
            count = queryset.filter(status='running').update(status='paused')
            self.message_user(request, f'已暫停 {count} 個活動')
        pause_campaigns.short_description = "暫停選中的活動"
        
        def stop_campaigns(self, request, queryset):
            """停止選中的活動"""
            count = queryset.filter(status__in=['running', 'paused']).update(status='cancelled')
            self.message_user(request, f'已停止 {count} 個活動')
        stop_campaigns.short_description = "停止選中的活動"


