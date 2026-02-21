# -*- coding: utf-8 -*-
"""
多租戶 URL 配置
根據域名提供不同的 URL 路由
"""

from django.urls import path, include
from django.conf import settings
from core import views as core_views
from django.conf.urls.static import static
from django.contrib.staticfiles.urls import staticfiles_urlpatterns

# 租戶特定的 URL 模式
urlpatterns = [
    path("debug-info/", core_views.debug_info_view if hasattr(core_views, 'debug_info_view') else lambda r: __import__('django.http').JsonResponse({'error': 'View not found'})),
    # 登入頁面
    path('', core_views.tenant_login_view, name='tenant_login'),
    path('login/', core_views.tenant_login_view, name='tenant_login'),
    path('logout/', core_views.logout_view, name='logout'),
    
    # 分店管理員頁面
    path('admin-dashboard/', core_views.admin_dashboard, name='admin_dashboard'),
    path('admin-appointments/', core_views.admin_appointments, name='admin_appointments'),
    path('admin-customers/', core_views.admin_customers, name='admin_customers'),
    path('admin-inventory/', core_views.admin_inventory, name='admin_inventory'),
    path('admin-services/', core_views.admin_services, name='admin_services'),
    path('admin-rooms/', core_views.admin_rooms, name='admin_rooms'),
    
    # 一般會員頁面
    path('member-dashboard/', core_views.member_dashboard, name='member_dashboard'),
    path('member-appointments/', core_views.member_appointments, name='member_appointments'),
    path('member-profile/', core_views.member_profile, name='member_profile'),
    path('member-points/', core_views.member_points, name='member_points'),
    
    # API 路由 - 修正為指向主路由定義，移除冗餘前綴
    path('', include('beautybook.urls')),
    path('multi-tenant/', include('multi_tenant.urls')),
]

# 根據域名返回對應的 URL 模式
def get_tenant_urlpatterns(request):
    """根據請求的域名返回對應的 URL 模式"""
    return urlpatterns

# 強制開放媒體檔案與靜態檔案支援（繞過 DEBUG=False 限制）
from django.urls import re_path
from django.views.static import serve

urlpatterns += [
    re_path(r'^static/(?P<path>.*)$', serve, {'document_root': settings.BASE_DIR / 'static'}),
    re_path(r'^media/(?P<path>.*)$', serve, {'document_root': settings.MEDIA_ROOT}),
]
urlpatterns += staticfiles_urlpatterns()
