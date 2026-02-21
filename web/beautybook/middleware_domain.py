# -*- coding: utf-8 -*-
"""
域名路由器中間件
根據域名動態設置 URL 配置
"""

from django.utils.deprecation import MiddlewareMixin
from django.urls import get_resolver
from .urls_domain import get_urlpatterns


class DomainRouterMiddleware(MiddlewareMixin):
    """
    域名路由器中間件
    根據請求的域名動態設置 URL 配置
    """
    
    def process_request(self, request):
        """處理請求，設置對應的 URL 配置"""
        host = request.get_host().split(':')[0]
        
        # 排除本地開發域名
        if host in ['127.0.0.1', 'localhost', '0.0.0.0']:
            return
            
        # 排除靜態檔案路徑
        if request.path.startswith('/static/') or request.path.startswith('/media/'):
            return

        # 檢查是否為租戶域名
        try:
            from multi_tenant.models import TenantConfig
            if TenantConfig.objects.filter(domain=host, is_active=True).exists():
                # 設置此請求的 URL 配置為租戶路由
                request.urlconf = 'multi_tenant.urls_tenant'
        except Exception:
            # 發生錯誤時保持預設路由
            pass
