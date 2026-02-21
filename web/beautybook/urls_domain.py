# -*- coding: utf-8 -*-
"""
基於域名的 URL 配置
根據不同的域名提供不同的 URL 路由
"""

from django.urls import path, include
from django.conf import settings

# 默認 URL 模式（用於 127.0.0.1:8000）
default_urlpatterns = [
    path('', include('beautybook.urls')),
]

# 根據域名返回對應的 URL 模式
def get_urlpatterns(request):
    """根據請求的域名返回對應的 URL 模式"""
    host = request.get_host().split(':')[0]
    
    # 如果是本地開發環境
    if host in ['127.0.0.1', 'localhost', '0.0.0.0']:
        return default_urlpatterns
    
    # 檢查是否為租戶域名（從數據庫查詢）
    try:
        from multi_tenant.models import TenantConfig
        tenant_config = TenantConfig.objects.get(domain=host, is_active=True)
        # 返回租戶特定的 URL 模式
        from multi_tenant.urls_tenant import tenant_urlpatterns
        return tenant_urlpatterns
    except:
        # 如果找不到租戶配置，返回默認 URL 模式
        return default_urlpatterns
