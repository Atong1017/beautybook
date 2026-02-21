#!/usr/bin/env python
"""檢查並設定 admin 帳號為超級管理員"""
import os
import django

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'beautybook.settings')
django.setup()

from django.contrib.auth.models import User

# 檢查 admin 帳號
admin_user = User.objects.filter(username='admin').first()

if admin_user:
    print(f"帳號: {admin_user.username}")
    print(f"is_superuser: {admin_user.is_superuser}")
    print(f"is_staff: {admin_user.is_staff}")
    
    if not admin_user.is_superuser:
        admin_user.is_superuser = True
        admin_user.is_staff = True
        admin_user.save()
        print("✅ 已將 admin 設定為超級管理員")
    else:
        print("✅ admin 已經是超級管理員")
else:
    # 如果沒有 admin 帳號，建立一個
    admin_user = User.objects.create_superuser(
        username='admin',
        email='admin@example.com',
        password='admin123'
    )
    print("✅ 已建立超級管理員帳號 admin/admin123")
