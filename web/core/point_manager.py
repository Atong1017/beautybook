# -*- coding: utf-8 -*-
"""
點數管理服務
處理預約的點數預扣、扣款和退還
"""

from decimal import Decimal
from django.db import transaction
from .models import Customer, Appointment, TopUpRecord
from django.utils import timezone


class PointManager:
    """點數管理器"""
    
    @staticmethod
    def reserve_points(customer, points):
        """
        預扣點數
        Args:
            customer: 客戶對象
            points: 要預扣的點數
        Returns:
            bool: 是否成功預扣
        """
        try:
            with transaction.atomic():
                # 檢查餘額是否足夠
                if customer.balance < points:
                    return False, "餘額不足"
                
                # 預扣點數
                customer.balance -= points
                customer.save()
                
                return True, "點數預扣成功"
        except Exception as e:
            return False, f"預扣失敗：{str(e)}"
    
    @staticmethod
    def confirm_points_usage(appointment):
        """
        確認點數使用（預約完成時）
        Args:
            appointment: 預約對象
        Returns:
            bool: 是否成功確認
        """
        try:
            with transaction.atomic():
                # 創建點數使用記錄
                TopUpRecord.objects.create(
                    customer=appointment.customer,
                    amount=-appointment.points_used,  # 負數表示使用
                    points_received=-appointment.points_used,  # 負數表示使用
                    payment_method='points',  # 使用點數付款
                    status='completed',
                    notes=f"預約完成扣款 - 預約ID: {appointment.id}"
                )
                
                return True, "點數扣款成功"
        except Exception as e:
            return False, f"扣款失敗：{str(e)}"
    
    @staticmethod
    def refund_points(appointment):
        """
        退還點數（預約取消或未到場時）
        Args:
            appointment: 預約對象
        Returns:
            bool: 是否成功退還
        """
        try:
            with transaction.atomic():
                if appointment.points_used > 0:
                    # 退還點數到客戶餘額
                    appointment.customer.balance += appointment.points_used
                    appointment.customer.save()
                    
                    # 創建退還記錄
                    TopUpRecord.objects.create(
                        customer=appointment.customer,
                        amount=appointment.points_used,
                        points_received=appointment.points_used,
                        payment_method='points',  # 點數退還
                        status='completed',
                        notes=f"預約取消退還 - 預約ID: {appointment.id}"
                    )
                
                return True, "點數退還成功"
        except Exception as e:
            return False, f"退還失敗：{str(e)}"
    
    @staticmethod
    def handle_appointment_status_change(appointment, old_status, new_status):
        """
        處理預約狀態變更時的點數操作
        Args:
            appointment: 預約對象
            old_status: 舊狀態
            new_status: 新狀態
        Returns:
            tuple: (成功與否, 訊息)
        """
        try:
            # 如果從非完成狀態變更為完成狀態
            if old_status != Appointment.DONE and new_status == Appointment.DONE:
                return PointManager.confirm_points_usage(appointment)
            
            # 如果從完成狀態變更為非完成狀態（需要退還）
            elif old_status == Appointment.DONE and new_status != Appointment.DONE:
                return PointManager.refund_points(appointment)
            
            # 如果從非取消狀態變更為取消狀態
            elif old_status not in [Appointment.CANCELED, Appointment.NO_SHOW] and new_status in [Appointment.CANCELED, Appointment.NO_SHOW]:
                return PointManager.refund_points(appointment)
            
            return True, "無需處理點數"
            
        except Exception as e:
            return False, f"處理失敗：{str(e)}"
