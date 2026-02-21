# -*- coding: utf-8 -*-
"""
多租戶應用配置
"""

from django.apps import AppConfig


class MultiTenantConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'multi_tenant'
    verbose_name = '多租戶管理'
    
    def ready(self):
        """應用啟動時自動加載域名配置"""
        try:
            from .utils import update_django_settings
            from .models import TenantConfig
            
            # 獲取所有活躍的域名
            active_domains = TenantConfig.objects.filter(is_active=True).values_list('domain', flat=True)
            
            # 更新 ALLOWED_HOSTS
            update_django_settings(active_domains)
            
        except Exception as e:
            # 在數據庫未初始化時忽略錯誤
            pass