# -*- coding: utf-8 -*-
"""
多租戶 URL 配置
為不同租戶提供獨立的 API 端點
"""

from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .views import (
    BranchViewSet, StaffViewSet, CustomerViewSet, ServiceViewSet,
    RoomViewSet, InventoryItemViewSet, StockLotViewSet, AppointmentViewSet
)

# 創建路由器
router = DefaultRouter()
router.register(r'branches', BranchViewSet)
router.register(r'staff', StaffViewSet)
router.register(r'customers', CustomerViewSet)
router.register(r'services', ServiceViewSet)
router.register(r'rooms', RoomViewSet)
router.register(r'inventory-items', InventoryItemViewSet)
router.register(r'stock-lots', StockLotViewSet)
router.register(r'appointments', AppointmentViewSet)

urlpatterns = [
    path('api/', include(router.urls)),
    
    # 租戶特定端點
    path('api/tenant/', include([
        path('stats/', AppointmentViewSet.as_view({'get': 'branch_stats'}), name='tenant-stats'),
        path('inventory/', AppointmentViewSet.as_view({'get': 'inventory_status'}), name='tenant-inventory'),
    ])),
]
