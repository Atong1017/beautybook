# -*- coding: utf-8 -*-
"""
多租戶管理員界面
"""

from django.contrib import admin
from django.utils.html import format_html
from django.urls import reverse
from django.utils.safestring import mark_safe
from .models import TenantConfig, BusinessHours


class BusinessHoursInline(admin.TabularInline):
    """營業時間內聯編輯"""
    model = BusinessHours
    extra = 7  # 顯示7天
    fields = ['day', 'open_time', 'close_time', 'is_closed']


@admin.register(TenantConfig)
class TenantConfigAdmin(admin.ModelAdmin):
    """租戶配置管理"""
    
    list_display = [
        'tenant_name', 
        'tenant_code', 
        'domain', 
        'admin_username',
        'is_active',
        'created_at',
        'view_website_link'
    ]
    
    list_filter = ['is_active', 'created_at', 'timezone']
    search_fields = ['tenant_name', 'tenant_code', 'domain', 'admin_username']
    readonly_fields = ['created_at', 'updated_at']
    
    fieldsets = (
        ('基本資訊', {
            'fields': ('tenant_name', 'tenant_code', 'domain', 'is_active')
        }),
        ('管理員帳號', {
            'fields': ('admin_username', 'admin_email', 'admin_password')
        }),
        ('系統設置', {
            'fields': ('timezone', 'currency', 'language')
        }),
        ('關聯分店', {
            'fields': ('branch',),
            'classes': ('collapse',)
        }),
        ('時間戳記', {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',)
        }),
    )
    
    inlines = [BusinessHoursInline]
    
    def view_website_link(self, obj):
        """查看網站連結"""
        if obj.is_active:
            return format_html(
                '<a href="http://{}:8000" target="_blank">訪問網站</a>',
                obj.domain
            )
        return "未啟用"
    view_website_link.short_description = "網站連結"
    
    def save_model(self, request, obj, form, change):
        """保存時自動更新 ALLOWED_HOSTS"""
        super().save_model(request, obj, form, change)
        
        # 更新 Django 設置中的 ALLOWED_HOSTS
        self._update_allowed_hosts()
    
    def delete_model(self, request, obj):
        """刪除時清理相關數據"""
        super().delete_model(request, obj)
        self._update_allowed_hosts()
    
    def _update_allowed_hosts(self):
        """更新 ALLOWED_HOSTS 設置"""
        try:
            from django.conf import settings
            from .utils import update_django_settings
            
            # 獲取所有活躍的域名
            active_domains = TenantConfig.objects.filter(is_active=True).values_list('domain', flat=True)
            
            # 更新設置
            update_django_settings(list(active_domains))
            
        except Exception as e:
            print(f"更新 ALLOWED_HOSTS 時發生錯誤: {e}")


@admin.register(BusinessHours)
class BusinessHoursAdmin(admin.ModelAdmin):
    """營業時間管理"""
    
    list_display = ['tenant', 'day', 'open_time', 'close_time', 'is_closed']
    list_filter = ['tenant', 'day', 'is_closed']
    search_fields = ['tenant__tenant_name', 'day']
    
    def get_queryset(self, request):
        return super().get_queryset(request).select_related('tenant')
