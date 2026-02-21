# -*- coding: utf-8 -*-
"""
多租戶中間件
根據域名自動識別租戶並設置相關上下文
"""

from django.http import Http404
from django.utils.deprecation import MiddlewareMixin
from .models import TenantConfig


class MultiTenantMiddleware(MiddlewareMixin):
    """
    多租戶中間件
    根據請求的域名自動識別租戶並設置相關上下文
    """
    
    def process_request(self, request):
        """處理請求，識別租戶"""
        # 獲取請求的域名
        host = request.get_host().split(':')[0]  # 移除端口號
        
        # 設置默認租戶
        request.tenant = None
        request.branch = None
        
        # 如果是本地開發環境
        if host in ['127.0.0.1', 'localhost', '0.0.0.0']:
            # 檢查是否有租戶參數
            tenant_code = request.GET.get('tenant', 'beauty_a')
            try:
                # 從數據庫查找租戶配置
                tenant_config = TenantConfig.objects.get(
                    tenant_code=tenant_code, 
                    is_active=True
                )
                request.tenant = {
                    'tenant_name': tenant_config.tenant_name,
                    'tenant_code': tenant_config.tenant_code,
                    'domain': tenant_config.domain,
                    'admin_username': tenant_config.admin_username,
                    'admin_email': tenant_config.admin_email,
                    'admin_password': tenant_config.admin_password,
                }
                request.branch = tenant_config.branch
            except TenantConfig.DoesNotExist:
                # 如果數據庫中沒有，使用默認值
                request.tenant = None
                request.branch = None
        else:
            # 根據域名查找租戶
            try:
                # 從數據庫查找租戶配置
                tenant_config = TenantConfig.objects.get(
                    domain=host, 
                    is_active=True
                )
                request.tenant = {
                    'tenant_name': tenant_config.tenant_name,
                    'tenant_code': tenant_config.tenant_code,
                    'domain': tenant_config.domain,
                    'admin_username': tenant_config.admin_username,
                    'admin_email': tenant_config.admin_email,
                    'admin_password': tenant_config.admin_password,
                }
                request.branch = tenant_config.branch
            except TenantConfig.DoesNotExist:
                # 如果數據庫中沒有，使用默認值
                request.tenant = None
                request.branch = None
        
        # 將租戶信息添加到請求中
        if request.tenant:
            request.tenant_code = request.tenant['tenant_code']
            request.tenant_name = request.tenant['tenant_name']
        else:
            request.tenant_code = 'default'
            request.tenant_name = '默認租戶'
    
