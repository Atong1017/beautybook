# -*- coding: utf-8 -*-
"""
多租戶 API 視圖
確保不同租戶的數據完全隔離
"""

from rest_framework import viewsets, permissions, status
from rest_framework.decorators import action
from rest_framework.response import Response
from django.db.models import Q, F
from django.contrib.auth.models import User
from core.models import Branch, Staff, Customer, Service, Room, InventoryItem, StockLot, Appointment
from core.serializers import (
    BranchSerializer, StaffSerializer, CustomerSerializer, 
    ServiceSerializer, RoomSerializer, InventoryItemSerializer,
    StockLotSerializer, AppointmentSerializer
)

class MultiTenantViewSet:
    """多租戶基礎視圖集"""
    
    def get_queryset(self):
        """根據用戶所屬分支過濾數據"""
        queryset = super().get_queryset()
        
        # 如果是超級用戶，可以查看所有數據
        if self.request.user.is_superuser:
            return queryset
        
        # 獲取用戶所屬的分支
        try:
            staff = Staff.objects.get(user=self.request.user)
            user_branch = staff.branch
        except Staff.DoesNotExist:
            # 如果用戶不是員工，返回空查詢集
            return queryset.none()
        
        # 根據模型類型過濾數據
        if hasattr(self.model, 'branch'):
            # 直接有 branch 字段的模型
            return queryset.filter(branch=user_branch)
        elif hasattr(self.model, 'staff'):
            # 通過 staff 關聯的模型
            return queryset.filter(staff__branch=user_branch)
        elif hasattr(self.model, 'customer'):
            # 通過 customer 關聯的模型
            return queryset.filter(customer__appointments__branch=user_branch)
        else:
            # 其他模型返回空查詢集
            return queryset.none()

class BranchViewSet(MultiTenantViewSet, viewsets.ModelViewSet):
    """分支管理"""
    queryset = Branch.objects.all()
    serializer_class = BranchSerializer
    permission_classes = [permissions.IsAuthenticated]
    
    def get_queryset(self):
        """分支視圖：超級用戶可看所有，普通用戶只能看自己的分支"""
        if self.request.user.is_superuser:
            return Branch.objects.all()
        try:
            staff = Staff.objects.get(user=self.request.user)
            return Branch.objects.filter(id=staff.branch.id)
        except Staff.DoesNotExist:
            return Branch.objects.none()

class StaffViewSet(MultiTenantViewSet, viewsets.ModelViewSet):
    """員工管理"""
    queryset = Staff.objects.all()
    serializer_class = StaffSerializer
    permission_classes = [permissions.IsAuthenticated]

class CustomerViewSet(MultiTenantViewSet, viewsets.ModelViewSet):
    """客戶管理"""
    queryset = Customer.objects.all()
    serializer_class = CustomerSerializer
    permission_classes = [permissions.IsAuthenticated]
    
    def get_queryset(self):
        """客戶數據：只顯示與本分支有預約記錄的客戶"""
        if self.request.user.is_superuser:
            return Customer.objects.all()
        
        try:
            staff = Staff.objects.get(user=self.request.user)
            user_branch = staff.branch
            # 只顯示與本分支有預約記錄的客戶
            return Customer.objects.filter(
                appointments__branch=user_branch
            ).distinct()
        except Staff.DoesNotExist:
            return Customer.objects.none()

class ServiceViewSet(MultiTenantViewSet, viewsets.ModelViewSet):
    """服務管理"""
    queryset = Service.objects.all()
    serializer_class = ServiceSerializer
    permission_classes = [permissions.IsAuthenticated]

class RoomViewSet(MultiTenantViewSet, viewsets.ModelViewSet):
    """房間管理"""
    queryset = Room.objects.all()
    serializer_class = RoomSerializer
    permission_classes = [permissions.IsAuthenticated]

class InventoryItemViewSet(MultiTenantViewSet, viewsets.ModelViewSet):
    """庫存項目管理"""
    queryset = InventoryItem.objects.all()
    serializer_class = InventoryItemSerializer
    permission_classes = [permissions.IsAuthenticated]

class StockLotViewSet(MultiTenantViewSet, viewsets.ModelViewSet):
    """庫存批次管理"""
    queryset = StockLot.objects.all()
    serializer_class = StockLotSerializer
    permission_classes = [permissions.IsAuthenticated]

class AppointmentViewSet(MultiTenantViewSet, viewsets.ModelViewSet):
    """預約管理"""
    queryset = Appointment.objects.all()
    serializer_class = AppointmentSerializer
    permission_classes = [permissions.IsAuthenticated]
    
    @action(detail=False, methods=['get'])
    def branch_stats(self, request):
        """獲取分支統計數據"""
        try:
            staff = Staff.objects.get(user=request.user)
            branch = staff.branch
            
            # 統計數據
            stats = {
                'branch_name': branch.name,
                'total_appointments': Appointment.objects.filter(branch=branch).count(),
                'pending_appointments': Appointment.objects.filter(
                    branch=branch, status='pending'
                ).count(),
                'confirmed_appointments': Appointment.objects.filter(
                    branch=branch, status='confirmed'
                ).count(),
                'total_customers': Customer.objects.filter(
                    appointments__branch=branch
                ).distinct().count(),
                'total_staff': Staff.objects.filter(branch=branch).count(),
                'total_rooms': Room.objects.filter(branch=branch).count(),
                'low_stock_items': StockLot.objects.filter(
                    branch=branch, qty__lte=F('item__threshold')
                ).count()
            }
            
            return Response(stats)
        except Staff.DoesNotExist:
            return Response(
                {'error': '用戶不是員工'}, 
                status=status.HTTP_403_FORBIDDEN
            )
    
    @action(detail=False, methods=['get'])
    def inventory_status(self, request):
        """獲取庫存狀態"""
        try:
            staff = Staff.objects.get(user=request.user)
            branch = staff.branch
            
            # 庫存狀態
            inventory_status = []
            stock_lots = StockLot.objects.filter(branch=branch).select_related('item')
            
            for lot in stock_lots:
                status = 'low' if lot.qty <= lot.item.threshold else 'normal'
                inventory_status.append({
                    'item_name': lot.item.name,
                    'sku': lot.item.sku,
                    'current_qty': lot.qty,
                    'threshold': lot.item.threshold,
                    'status': status,
                    'lot_no': lot.lot_no,
                    'exp_date': lot.exp_date
                })
            
            return Response(inventory_status)
        except Staff.DoesNotExist:
            return Response(
                {'error': '用戶不是員工'}, 
                status=status.HTTP_403_FORBIDDEN
            )
