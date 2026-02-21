# -*- coding: utf-8 -*-
"""
多租戶工具函數
"""

import os
import re
from django.conf import settings


def update_django_settings(domains):
    """動態更新 Django 設置中的 ALLOWED_HOSTS"""
    try:
        # 直接更新 Django 設置，不需要修改文件
        from django.conf import settings
        
        # 如果 ALLOWED_HOSTS 已經設定為 ['*']，則不覆蓋
        if settings.ALLOWED_HOSTS == ['*']:
            print(f"✅ ALLOWED_HOSTS 已設定為 ['*']，跳過更新")
            return True
        
        # 獲取基礎域名，並保留現有的 ALLOWED_HOSTS
        base_hosts = list(settings.ALLOWED_HOSTS) if hasattr(settings, 'ALLOWED_HOSTS') and settings.ALLOWED_HOSTS != ['*'] else ['127.0.0.1', 'localhost', '0.0.0.0', 'testserver']
        
        # 添加 ngrok domain（如果存在）
        import os
        ngrok_host = os.getenv('NGROK_HOST')
        if ngrok_host:
            base_hosts.append(ngrok_host)
        
        # 添加當前的 ngrok domain（從 settings 獲取）
        from django.conf import settings
        if hasattr(settings, 'DEFAULT_NGROK_URL') and settings.DEFAULT_NGROK_URL:
            # 從完整 URL 中提取域名
            import urllib.parse
            parsed_url = urllib.parse.urlparse(settings.DEFAULT_NGROK_URL)
            if parsed_url.netloc:
                base_hosts.append(parsed_url.netloc)
        
        # 合併所有域名
        all_hosts = base_hosts + list(domains)
        
        # 更新設置
        settings.ALLOWED_HOSTS = all_hosts
        
        print(f"✅ 已更新 ALLOWED_HOSTS: {all_hosts}")
        return True
        
    except Exception as e:
        print(f"❌ 更新 ALLOWED_HOSTS 失敗: {e}")
        return False


def create_tenant_data(tenant_config):
    """為新租戶創建初始數據"""
    try:
        from core.models import Service, Room, InventoryItem, StockLot, Staff
        
        # 創建默認服務
        default_services = [
            {'name': '基礎保養', 'duration_min': 60, 'price': 1200},
            {'name': '深層清潔', 'duration_min': 90, 'price': 1800},
            {'name': '美白護理', 'duration_min': 75, 'price': 1500},
            {'name': '抗老護理', 'duration_min': 90, 'price': 2000},
        ]
        
        for service_data in default_services:
            Service.objects.get_or_create(
                name=service_data['name'],
                defaults=service_data
            )
        
        # 創建默認房間
        default_rooms = [
            {'name': 'VIP包廂', 'allow_double': True},
            {'name': '單人包廂', 'allow_double': False},
            {'name': '雙人包廂', 'allow_double': True},
        ]
        
        for room_data in default_rooms:
            Room.objects.get_or_create(
                branch=tenant_config.branch,
                name=room_data['name'],
                defaults=room_data
            )
        
        # 創建默認庫存項目
        default_inventory = [
            {
                'name': '基礎保養面膜',
                'sku': f'{tenant_config.tenant_code}_MASK_001',
                'unit': '片',
                'threshold': 50
            },
            {
                'name': '深層清潔精華',
                'sku': f'{tenant_config.tenant_code}_SERUM_001',
                'unit': '瓶',
                'threshold': 20
            },
            {
                'name': '美白精華液',
                'sku': f'{tenant_config.tenant_code}_WHITENING_001',
                'unit': '瓶',
                'threshold': 15
            },
        ]
        
        for item_data in default_inventory:
            InventoryItem.objects.get_or_create(
                sku=item_data['sku'],
                defaults=item_data
            )
        
        # 創建員工記錄
        from django.contrib.auth.models import User
        admin_user = User.objects.get(username=tenant_config.admin_username)
        
        Staff.objects.get_or_create(
            user=admin_user,
            defaults={
                'branch': tenant_config.branch,
                'name': f'{tenant_config.tenant_name}管理員',
                'phone': '0000-000-000',
                'email': tenant_config.admin_email
            }
        )
        
        print(f"✅ 已為 {tenant_config.tenant_name} 創建初始數據")
        return True
        
    except Exception as e:
        print(f"❌ 創建租戶數據失敗: {e}")
        return False
